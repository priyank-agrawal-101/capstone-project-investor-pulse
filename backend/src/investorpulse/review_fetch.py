"""Weekly review fetch into a private staging area, and exact reviewer approval into the existing import path.

Fetching never imports. A fetched (or manually uploaded) week is filtered with the privacy rules and stored as a
pending staged import identified by its content hash. A reviewer approves the exact hash and count; approval calls
`Weekly.import_reviews`, so period, column, duplicate and privacy validation stay in one place.
"""
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Protocol
import uuid

from pydantic import Field

from .domain import Contract, DomainError, ImportReceipt, ImportReviews, now as utc_now
from .privacy import safe_input, sensitive
from .scheduler import IST, Outcome, ScheduledClaim
from .store import Store
from .weekly import Weekly, period, parse_date

PLAY_APP_ID = "com.nextbillion.groww"
SOURCE_REF = "google-play:" + PLAY_APP_ID
MAX_ROWS = 5000
COLUMNS = ["date", "rating", "text", "review_id", "quote_eligible"]


class ReviewSource(Protocol):
    def fetch_week(self, start: datetime, end: datetime, limit: int) -> dict: ...


class GooglePlayReviews:
    """Public Google Play reviews. Only date, rating, text and review id are read; reviewer names never are."""

    def __init__(self, app_id: str = PLAY_APP_ID, page: int = 200, max_pages: int = 60):
        self.app_id, self.page, self.max_pages = app_id, page, max_pages

    def fetch_week(self, start: datetime, end: datetime, limit: int = MAX_ROWS) -> dict:
        # The scraper changes global TLS defaults and uses unbounded sockets. Keep it
        # in a bounded child with a verified transport and a privacy-safe projection.
        try:
            result = subprocess.run([sys.executable, '-m', 'investorpulse.play_reviews'],
                                    input=json.dumps({'app_id': self.app_id, 'start': start.isoformat(), 'end': end.isoformat(),
                                                      'limit': limit, 'page': self.page, 'max_pages': self.max_pages}),
                                    capture_output=True, text=True, timeout=90,
                                    env={'PYTHONPATH': str(Path(__file__).resolve().parents[1]), 'TZ':'UTC',
                                         **{k: os.environ[k] for k in ('SSL_CERT_FILE', 'SSL_CERT_DIR') if k in os.environ}})
            if result.returncode:
                raise DomainError('SOURCE_UNAVAILABLE', 'The review source could not be read.')
            fetched = json.loads(result.stdout)
            if fetched.get('error'):
                raise DomainError(fetched['error'], 'The review source could not be read.')
            return fetched
        except DomainError:
            raise
        except Exception:  # noqa: BLE001
            raise DomainError("SOURCE_UNAVAILABLE", "The review source could not be read.") from None


class StageUpload(Contract):
    csv: str = Field(max_length=1_000_000)
    week: str
    source_ref: str = Field(default="reviewer-upload", max_length=200)


class ApproveStaged(Contract):
    expected_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    expected_count: int = Field(ge=0, le=MAX_ROWS)
    privacy_reviewed: bool
    reuse_reviewed: bool
    allow_quotes: bool = False


class ReviewStaging:
    def __init__(self, store: Store, weekly: Weekly):
        self.store, self.weekly = store, weekly

    @staticmethod
    def _csv(rows: list[dict]) -> str:
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return out.getvalue()

    def stage(self, week: str, source_ref: str, rows: list[dict], *, claim: ScheduledClaim | None = None, coverage: dict | None = None) -> dict:
        """Keep only privacy-safe, well-formed rows; quotes stay disallowed until a reviewer allows them."""
        start, end = period(week)
        safe_input(source_ref)
        if len(rows) > MAX_ROWS:
            raise DomainError('IMPORT_LIMIT', 'Stage at most 5,000 rows at once.')
        kept, excluded = {}, 0
        for row in rows:
            text = str(row.get("text", "")).strip()
            try:
                rating = int(row["rating"])
                date = parse_date(str(row['date']))
            except (KeyError, TypeError, ValueError):
                excluded += 1
                continue
            review_id = str(row.get('review_id') or '')
            if not text or sensitive(text) or sensitive(review_id) or not 1 <= rating <= 5:
                excluded += 1
                continue
            if not start.astimezone(timezone.utc) <= datetime.fromisoformat(date) < end.astimezone(timezone.utc):
                raise DomainError('PERIOD_MISMATCH', 'Every staged row must belong to the selected IST week.', 409)
            review_id = hashlib.sha256(review_id.encode()).hexdigest() if review_id else ''
            kept[review_id or hashlib.sha256(f"{date}|{text}".encode()).hexdigest()] = {
                "date": date, "rating": rating, "text": text, "review_id": review_id,
                "quote_eligible": 'false'}
        if len(kept) > MAX_ROWS:
            raise DomainError("IMPORT_LIMIT", "Stage at most 5,000 reviewed rows at once.")
        ordered = sorted(kept.values(), key=lambda r: (r["date"], r["review_id"], r["text"]))
        if not ordered:
            raise DomainError('IMPORT_EMPTY', 'No privacy-safe rows remain for this week.')
        content = self._csv(ordered)
        if len(content.encode()) > 1_000_000:
            raise DomainError('IMPORT_LIMIT', 'The staged CSV exceeds the reviewed import size limit.')
        sha = hashlib.sha256(content.encode()).hexdigest()
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if claim:
                claim.check(db)
            existing = db.execute("SELECT id,state FROM staged_imports WHERE week=? AND sha256=?", (week, sha)).fetchone()
            if existing:
                return {"id": existing["id"], "state": existing["state"], "rows": len(ordered), "excluded": excluded, "sha256": sha, "duplicate": True}
            id = str(uuid.uuid4())
            db.execute("INSERT INTO staged_imports VALUES(?,?,?,?,?,?,?,?,?,?)", (id, week, source_ref, sha, len(ordered), excluded, content, "pending", None, utc_now()))
            db.execute('INSERT INTO staged_import_coverage VALUES(?,?)', (id, json.dumps(coverage or {'complete': None, 'stop_reason': 'reviewer-upload', 'source_rows': len(rows)})))
            self.store.event(db, "review_staged", id, {"week": week, "rows": len(ordered), "sha256": sha})
        return {"id": id, "state": "pending", "rows": len(ordered), "excluded": excluded, "sha256": sha, "duplicate": False}

    def stage_upload(self, request: StageUpload) -> dict:
        reader = csv.DictReader(io.StringIO(request.csv))
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames) or not {"date", "rating", "text"}.issubset(reader.fieldnames) or set(reader.fieldnames) - set(COLUMNS):
            raise DomainError("INVALID_IMPORT", "Use date, rating, text, optional review_id and quote_eligible columns only.")
        rows = []
        for row in reader:
            if row.get(None):
                raise DomainError('INVALID_IMPORT', 'Every row must match the reviewed CSV columns.')
            rows.append(row)
            if len(rows) > MAX_ROWS:
                raise DomainError('IMPORT_LIMIT', 'Stage at most 5,000 rows at once.')
        return self.stage(request.week, request.source_ref, rows)

    def listing(self) -> list[dict]:
        with self.store.connection() as db:
            rows = db.execute("SELECT * FROM staged_imports ORDER BY rowid DESC LIMIT 100").fetchall()
        return [self._summary(r) for r in rows]

    def get(self, id: str) -> dict:
        with self.store.connection() as db:
            row = db.execute("SELECT * FROM staged_imports WHERE id=?", (id,)).fetchone()
            coverage = db.execute('SELECT data FROM staged_import_coverage WHERE id=?', (id,)).fetchone()
        if not row:
            raise DomainError("NOT_FOUND", "Staged import not found.", 404)
        sample = list(csv.DictReader(io.StringIO(row["csv"])))[:10]
        return self._summary(row) | {'coverage': json.loads(coverage[0]) if coverage else None, "sample": [{"date": s["date"], "rating": int(s["rating"]), "text": s["text"][:200]} for s in sample]}

    def file(self, id: str) -> dict:
        with self.store.connection() as db:
            row = db.execute('SELECT csv,sha256,row_count FROM staged_imports WHERE id=?', (id,)).fetchone()
        if not row:
            raise DomainError('NOT_FOUND', 'Staged import not found.', 404)
        return {'csv': row['csv'], 'sha256': row['sha256'], 'rows': row['row_count']}

    @staticmethod
    def _summary(row) -> dict:
        return {"id": row["id"], "week": row["week"], "source_ref": row["source_ref"], "sha256": row["sha256"], "rows": row["row_count"],
                "excluded": row["excluded"], "state": row["state"], "import_id": row["import_id"], "created_at": row["created_at"]}

    def approve(self, id: str, request: ApproveStaged) -> ImportReceipt:
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute("SELECT * FROM staged_imports WHERE id=?", (id,)).fetchone()
            if not row:
                raise DomainError("NOT_FOUND", "Staged import not found.", 404)
            if row["state"] != "pending":
                raise DomainError("NOT_PENDING", "This staged import was already decided.", 409)
            if request.expected_sha256 != row["sha256"] or request.expected_count != row["row_count"]:
                raise DomainError("HASH_MISMATCH", "The approval does not match the staged content.", 409)
            rows = list(csv.DictReader(io.StringIO(row["csv"])))
            for item in rows:
                item['quote_eligible'] = 'true' if request.allow_quotes else 'false'
            final = self._csv(rows)
            coverage = db.execute('SELECT data FROM staged_import_coverage WHERE id=?', (id,)).fetchone()
            receipt = self.weekly.import_reviews(ImportReviews(
                csv=final, privacy_reviewed=request.privacy_reviewed, reuse_reviewed=request.reuse_reviewed,
                expected_sha256=hashlib.sha256(final.encode()).hexdigest(), expected_count=row["row_count"],
                source_ref=row["source_ref"], source_sha256=row["sha256"], source_count=row["row_count"], week=row["week"],
                source_complete=json.loads(coverage[0]).get('complete') if coverage else None), db=db)
            db.execute("UPDATE staged_imports SET state='approved',import_id=? WHERE id=? AND state='pending'", (receipt.id, id))
            self.store.event(db, "review_staged_approved", id, {"import_id": receipt.id, "allow_quotes": request.allow_quotes})
        return receipt

    def reject(self, id: str) -> dict:
        with self.store.connection() as db:
            changed = db.execute("UPDATE staged_imports SET state='rejected' WHERE id=? AND state='pending'", (id,)).rowcount
            if changed:
                self.store.event(db, "review_staged_rejected", id, {})
        if not changed:
            raise DomainError("NOT_PENDING", "Only a pending staged import can be rejected.", 409)
        return self.get(id)

    def pending(self) -> int:
        with self.store.connection() as db:
            return db.execute("SELECT COUNT(*) FROM staged_imports WHERE state='pending'").fetchone()[0]


class ReviewFetchJob:
    kind = "review_fetch"
    max_attempts = 6

    def __init__(self, staging: ReviewStaging, source: ReviewSource):
        self.staging, self.source = staging, source

    def due_key(self, current: datetime) -> str | None:
        """The most recent completed IST week, available from Monday 06:00 IST."""
        monday = (current - timedelta(days=current.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        week = monday - timedelta(days=7) if current >= monday + timedelta(hours=6) else monday - timedelta(days=14)
        return week.date().isoformat()

    def next_due(self, current: datetime) -> str:
        monday = (current - timedelta(days=current.weekday())).replace(hour=6, minute=0, second=0, microsecond=0)
        return (monday if monday > current else monday + timedelta(days=7)).isoformat()

    def health(self, current: datetime) -> dict:
        return {"pending_staged": self.staging.pending()}

    def run(self, due_key: str, current: datetime, claim: ScheduledClaim | None = None) -> Outcome:
        start, end = period(due_key)
        fetched = self.source.fetch_week(start, end, MAX_ROWS)  # network I/O outside any transaction
        rows = fetched if isinstance(fetched, list) else fetched['rows']
        coverage = {'complete': None, 'stop_reason': 'fixture'} if isinstance(fetched, list) else fetched['coverage']
        if not rows:
            return Outcome("retry", {"rows": 0}, 6 * 3600)
        staged = self.staging.stage(due_key, SOURCE_REF, rows, claim=claim, coverage=coverage)
        return Outcome("done", {"staged_id": staged["id"], "rows": staged["rows"], "excluded": staged["excluded"], "duplicate": staged["duplicate"], 'coverage': coverage})
