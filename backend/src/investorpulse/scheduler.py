"""Durable due-key scheduler: due work is derived from stored keys, never from an in-memory timer.

One worker tick asks each registered job for its current due key, claims that key with a lease and runs it
outside any database transaction. A failed attempt keeps the previous valid state and is retried with a bound.
The scheduler makes no model call and never decides what counts as acceptable evidence; jobs own that.
"""
from dataclasses import dataclass, field
from datetime import datetime
import json
import logging
import time
from typing import Callable, Protocol
from zoneinfo import ZoneInfo

from .domain import DomainError, now as utc_now
from .store import Store

IST = ZoneInfo("Asia/Kolkata")
LEASE_SECONDS = 600
BACKOFF_SECONDS = (300, 900, 3600, 7200)
MAX_RECOVERY_KEYS = 2
log = logging.getLogger("investorpulse")


@dataclass(frozen=True)
class Outcome:
    """`retry` means the job ran but is not finished (for example, the source has not published yet)."""
    state: str
    result: dict = field(default_factory=dict)
    retry_after: int = 0


@dataclass(frozen=True)
class ScheduledClaim:
    kind: str
    key: str
    attempt: int
    at: float
    started: float = field(default_factory=time.monotonic)

    def check(self, db, *, require_enabled: bool = True):
        row = db.execute("SELECT state,attempts,lease_until FROM scheduled_jobs WHERE kind=? AND due_key=?", (self.kind, self.key)).fetchone()
        if not row or row['state'] != 'running' or row['attempts'] != self.attempt or row['lease_until'] <= self.at + time.monotonic() - self.started:
            raise DomainError('LEASE_LOST', 'The scheduled attempt no longer owns this work.', 409)
        setting = db.execute('SELECT enabled FROM scheduler_settings WHERE kind=?', (self.kind,)).fetchone()
        if require_enabled and setting is not None and not setting['enabled']:
            raise DomainError('SCHEDULE_PAUSED', 'Resume this schedule before running it.', 409)


class Job(Protocol):
    kind: str
    max_attempts: int

    def due_key(self, current: datetime) -> str | None: ...
    def next_due(self, current: datetime) -> str: ...
    def run(self, due_key: str, current: datetime, claim: ScheduledClaim) -> Outcome: ...
    def health(self, current: datetime) -> dict: ...


class Scheduler:
    def __init__(self, store: Store, jobs: list[Job], clock: Callable[[], datetime] | None = None):
        self.store, self.jobs = store, {job.kind: job for job in jobs}
        self.clock = clock or (lambda: datetime.now(IST))

    def job(self, kind: str) -> Job:
        if kind not in self.jobs:
            raise DomainError("SCHEDULE_UNAVAILABLE", "This schedule is not enabled on this deployment.", 409)
        return self.jobs[kind]

    def enabled(self, kind: str) -> bool:
        if kind not in self.jobs:
            return False
        with self.store.connection() as db:
            row = db.execute("SELECT enabled FROM scheduler_settings WHERE kind=?", (kind,)).fetchone()
        return True if row is None else bool(row["enabled"])

    def set_enabled(self, kind: str, enabled: bool) -> dict:
        self.job(kind)
        with self.store.connection() as db:
            db.execute("INSERT INTO scheduler_settings VALUES(?,?) ON CONFLICT(kind) DO UPDATE SET enabled=excluded.enabled", (kind, int(enabled)))
            self.store.event(db, "schedule_enabled" if enabled else "schedule_disabled", kind, {})
        return {"kind": kind, "enabled": enabled}

    def tick(self, current: datetime | None = None) -> list[dict]:
        """Run every due, enabled job once. Safe to call repeatedly and after a restart."""
        current = (current or self.clock()).astimezone(IST)
        ran = []
        for kind, job in self.jobs.items():
            if not self.enabled(kind):
                continue
            key = job.due_key(current)
            if key is None:
                continue
            with self.store.connection() as db:
                older = [r[0] for r in db.execute("SELECT due_key FROM scheduled_jobs WHERE kind=? AND due_key<? AND state IN ('retry','running') ORDER BY due_key LIMIT ?", (kind, key, MAX_RECOVERY_KEYS))]
            for due in [*older, key]:
                if record := self._attempt(job, due, current, force=False):
                    ran.append(record)
        return ran

    def run_now(self, kind: str, current: datetime | None = None) -> dict:
        """Reviewer-requested run of the current due key; ignores a finished or backing-off state."""
        current = (current or self.clock()).astimezone(IST)
        job = self.job(kind)
        if not self.enabled(kind):
            raise DomainError('SCHEDULE_PAUSED', 'Resume this schedule before running it.', 409)
        key = job.due_key(current)
        if key is None:
            raise DomainError("NOT_DUE", "Nothing is due for this schedule yet.", 409)
        record = self._attempt(job, key, current, force=True)
        if record is None:
            raise DomainError("ALREADY_RUNNING", "This schedule is already running.", 409)
        return record

    def _claim(self, job: Job, key: str, current: datetime, force: bool) -> int | None:
        at = current.timestamp()
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM scheduled_jobs WHERE kind=? AND due_key=?", (job.kind, key)).fetchone()
            if row is None:
                attempts = 1
                db.execute("INSERT INTO scheduled_jobs(kind,due_key,state,attempts,lease_until,updated_at) VALUES(?,?,?,?,?,?)",
                           (job.kind, key, "running", attempts, at + LEASE_SECONDS, utc_now()))
                return attempts
            if row["state"] == "running" and row["lease_until"] > at:
                return None
            if not force:
                if row["state"] in {"done", "failed"} or (row["state"] == "retry" and row["next_attempt"] > at):
                    return None
                if row['attempts'] >= job.max_attempts:
                    db.execute("UPDATE scheduled_jobs SET state='failed',lease_until=0,last_error='ATTEMPTS_EXHAUSTED',updated_at=? WHERE kind=? AND due_key=?", (utc_now(), job.kind, key))
                    return None
            attempts = row["attempts"] + 1
            db.execute("UPDATE scheduled_jobs SET state='running',attempts=?,lease_until=?,updated_at=? WHERE kind=? AND due_key=?",
                       (attempts, at + LEASE_SECONDS, utc_now(), job.kind, key))
            return attempts

    def _attempt(self, job: Job, key: str, current: datetime, force: bool) -> dict | None:
        attempts = self._claim(job, key, current, force)
        if attempts is None:
            return None
        error = None
        claim = ScheduledClaim(job.kind, key, attempts, current.timestamp())
        try:
            outcome = job.run(key, current, claim)
        except DomainError as exc:
            outcome, error = Outcome("retry"), exc.code
        except Exception:  # noqa: BLE001 - a storage/network failure must not stop the worker loop.
            outcome, error = Outcome("retry"), "UNEXPECTED_ERROR"
        exhausted = attempts >= job.max_attempts
        if error:
            state = "failed" if exhausted else "retry"
            log.error("schedule_attempt_failed kind=%s code=%s", job.kind, error)
        else:
            state = "done" if outcome.state == "done" else "failed" if exhausted else "retry"
            if state == 'failed':
                error = 'ATTEMPTS_EXHAUSTED'
        delay = outcome.retry_after or BACKOFF_SECONDS[min(attempts - 1, len(BACKOFF_SECONDS) - 1)]
        result = dict(outcome.result)
        if exhausted and outcome.state == "retry":
            result["attempts_exhausted"] = True
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                claim.check(db, require_enabled=False)
            except DomainError:
                return None
            db.execute("UPDATE scheduled_jobs SET state=?,next_attempt=?,lease_until=0,result=?,last_error=?,updated_at=? WHERE kind=? AND due_key=? AND state='running' AND attempts=?",
                       (state, current.timestamp() + delay if state == "retry" else 0, json.dumps(result), error, utc_now(), job.kind, key, attempts))
            self.store.event(db, "schedule_" + state, job.kind, {"due_key": key, "attempts": attempts, "error": error})
        return {"kind": job.kind, "due_key": key, "state": state, "attempts": attempts, "result": result, "error": error}

    def status(self, current: datetime | None = None) -> list[dict]:
        current = (current or self.clock()).astimezone(IST)
        out = []
        for kind, job in self.jobs.items():
            with self.store.connection() as db:
                rows = db.execute("SELECT * FROM scheduled_jobs WHERE kind=? ORDER BY due_key DESC LIMIT 5", (kind,)).fetchall()
            out.append({"kind": kind, "enabled": self.enabled(kind), "next_due": job.next_due(current), "health": job.health(current),
                        "recent": [{"due_key": r["due_key"], "state": r["state"], "attempts": r["attempts"], "error": r["last_error"],
                                    "result": json.loads(r["result"]) if r["result"] else None, "updated_at": r["updated_at"]} for r in rows]})
        return out
