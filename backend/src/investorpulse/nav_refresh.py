"""Daily AMFI NAV refresh: deterministic checks, immutable snapshots and a patched corpus build.

Only NAV facts of schemes that already have an admitted, dated NAV are refreshed. A scheme advances only when its
code, ISIN, Direct plan and Growth option match exactly and the record is newer than the admitted one; anything
else keeps the previous fact and is reported as a gap. No model is involved and nothing outside NAV is admitted.

The new build is the active build with only the refreshed NAV candidates swapped in. It therefore cannot activate
unrelated approved-but-unactivated evidence, and `corpus_versions.py` is reused unchanged through its public methods.
"""
from copy import deepcopy
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
from typing import Protocol
import urllib.request

from .corpus_versions import CorpusVersions
from .domain import CandidateDecision, CorpusActivation, DomainError, EvidenceRetirement, now as utc_now
from .scheduler import IST, Outcome, ScheduledClaim
from .store import Store, digest

NAV_URL = "https://portal.amfiindia.com/spages/NAVAll.txt"
HEADER = ["Scheme Code", "ISIN Div Payout/ ISIN Growth", "ISIN Div Reinvestment", "Scheme Name", "Plan", "Option", "Net Asset Value", "Date"]
MAX_FEED_BYTES = 16_000_000
MIN_FEED_ROWS = 1000
MAX_MOVE = Decimal("0.5")
EXTRACTOR = "nav-refresh.v1"
STALE_AFTER_DAYS = 4


class NavFeed(Protocol):
    def fetch(self) -> bytes: ...


class AmfiNavFeed:
    """Bounded, allowlisted download of the official AMFI NAV file."""

    def __init__(self, url: str = NAV_URL, timeout: int = 20):
        self.url, self.timeout = url, timeout

    def fetch(self) -> bytes:
        request = urllib.request.Request(self.url, headers={"User-Agent": "investorpulse-nav-refresh"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:  # noqa: S310 - fixed https allowlisted URL
                if response.geturl() != self.url:
                    raise DomainError("FEED_REDIRECTED", "The NAV source redirected; refusing an unreviewed location.")
                body = response.read(MAX_FEED_BYTES + 1)
        except DomainError:
            raise
        except Exception:  # noqa: BLE001
            raise DomainError("FEED_UNAVAILABLE", "The NAV source could not be read.") from None
        if len(body) > MAX_FEED_BYTES:
            raise DomainError("FEED_TOO_LARGE", "The NAV source exceeded its size limit.")
        return body


def parse_feed(body: bytes, min_rows: int = MIN_FEED_ROWS) -> dict[str, list[tuple[str, dict]]]:
    """Return scheme code → [(verbatim line, row)] after rejecting shells, wrong headers and partial files."""
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise DomainError("FEED_INVALID", "The NAV source is not text.") from None
    if text.lstrip()[:15].lower().startswith(("<!doctype", "<html")):
        raise DomainError("FEED_INVALID", "The NAV source returned a web page, not data.")
    lines = [line.rstrip("\r") for line in text.split("\n")]
    header = next((line for line in lines if line.strip()), "")
    if [part.strip() for part in header.split(";")] != HEADER:
        raise DomainError("FEED_INVALID", "The NAV source header changed; review the format before refreshing.")
    rows: dict[str, list[tuple[str, dict]]] = {}
    count = 0
    for line in lines:
        parts = [part.strip() for part in line.split(";")]
        if len(parts) == len(HEADER) and parts[0].isdigit():
            count += 1
            rows.setdefault(parts[0], []).append((line, dict(zip(HEADER, parts))))
    if count < min_rows:
        raise DomainError("FEED_PARTIAL", "The NAV source has too few rows to trust.")
    return rows


def check_scheme(identity: dict, rows: dict, current: dict, today) -> dict:
    """Decide one scheme: advance, keep (not newer) or report a gap. Never raises."""
    matches = rows.get(identity["scheme_code"], [])
    valid = [(line, row) for line, row in matches if row["ISIN Div Payout/ ISIN Growth"] == identity["isin"]
             and row["Plan"].lower() in {"direct", "direct plan"} and row["Option"].lower() in {"growth", "growth option"}]
    if not matches:
        return {"status": "gap", "reason": "missing_from_feed"}
    if len(matches) != 1 or len(valid) != 1:
        return {"status": "gap", "reason": "identity_mismatch"}
    line, row = valid[0]
    try:
        value = Decimal(row["Net Asset Value"].replace(",", ""))
        if not value.is_finite() or value <= 0:
            raise InvalidOperation()
        date = datetime.strptime(row["Date"], "%d-%b-%Y").date()
    except (InvalidOperation, ValueError):
        return {"status": "gap", "reason": "invalid_value_or_date"}
    if date > today:
        return {"status": "gap", "reason": "future_date"}
    if date.isoformat() <= current["record"]["effective_date"]:
        return {"status": "not_newer", "date": date.isoformat()}
    previous = Decimal(str(current["record"]["value"]))
    if previous > 0 and abs(value - previous) / previous > MAX_MOVE:
        return {"status": "gap", "reason": "suspicious_move"}
    return {"status": "advance", "value": format(value, "f"), "date": date.isoformat(), "line": line}


class NavRefreshJob:
    kind = "nav_refresh"
    max_attempts = 4
    retry_seconds = 3 * 3600

    def __init__(self, store: Store, versions: CorpusVersions, feed: NavFeed, root: Path, min_rows: int = MIN_FEED_ROWS):
        self.store, self.versions, self.feed, self.root, self.min_rows = store, versions, feed, Path(root).resolve(), min_rows

    # -- schedule ---------------------------------------------------------------------------------------------
    def due_key(self, current: datetime) -> str | None:
        return (current - timedelta(hours=8)).date().isoformat()  # due from 08:00 IST for the previous day's NAV

    def next_due(self, current: datetime) -> str:
        due = current.replace(hour=8, minute=0, second=0, microsecond=0)
        return (due if due > current else due + timedelta(days=1)).isoformat()

    def health(self, current: datetime) -> dict:
        bundle = self.versions.bundle()
        if not bundle:
            return {"admitted_nav_date": None, "stale": None, "schemes": 0}
        dates = [c["record"]["effective_date"] for c in bundle["candidates"] if c["role"] == "fact" and c["record"]["field"] == "nav"]
        latest = max(dates, default=None)
        stale_dates = [date for date in dates if (current.date() - datetime.strptime(date, '%Y-%m-%d').date()).days > STALE_AFTER_DAYS]
        return {"admitted_nav_date": latest, "oldest_admitted_nav_date": min(dates, default=None), "schemes": len(dates),
                "stale": bool(stale_dates) if dates else None, 'stale_schemes': len(stale_dates)}

    # -- run --------------------------------------------------------------------------------------------------
    def run(self, due_key: str, current: datetime, claim: ScheduledClaim | None = None) -> Outcome:
        self.reconcile(claim)
        with self.store.connection() as db:
            db.execute('BEGIN')
            base = self.versions.active_id(db)
            bundle = self.versions.bundle(base, db)
        if not bundle:
            return Outcome("done", {"skipped": "no_active_corpus"})
        admitted = {c["id"]: c for c in bundle["candidates"] if c["role"] == "fact" and c["record"]["field"] == "nav"}
        targets = {key[:-4]: admitted[cid] for key, cid in bundle["field_index"].items() if key.endswith(":nav") and cid in admitted}
        if not targets:
            return Outcome("done", {"skipped": "no_admitted_nav"})
        body = self.feed.fetch()  # network I/O stays outside every database transaction
        rows = parse_feed(body, self.min_rows)
        today = current.astimezone(IST).date()
        decisions = {scheme: check_scheme(bundle["identities"][scheme], rows, candidate, today) for scheme, candidate in targets.items()}
        advances = {scheme: d for scheme, d in decisions.items() if d["status"] == "advance"}
        summary = {"schemes": len(targets), "advanced": len(advances),
                   "not_newer": sorted(s for s, d in decisions.items() if d["status"] == "not_newer"),
                   "gaps": {s: d["reason"] for s, d in decisions.items() if d["status"] == "gap"}}
        if not advances:
            return Outcome("retry", {**summary, "build": None}, self.retry_seconds)
        build = self._admit(bundle, base, targets, advances, body, current, claim)
        summary["build"] = build
        pending = summary["not_newer"] or summary['gaps']
        return Outcome("retry" if pending else "done", summary, self.retry_seconds)

    # -- admission --------------------------------------------------------------------------------------------
    def _admit(self, bundle: dict, base: str, targets: dict, advances: dict, body: bytes, current: datetime, claim: ScheduledClaim | None) -> str:
        with self.store.connection() as db:
            if claim:
                claim.check(db)
            if self.versions.active_id(db) != base:
                raise DomainError('VERSION_CONFLICT', 'The active corpus changed during NAV retrieval.', 409)
        checked_at = current.astimezone(IST).isoformat()
        feed_sha = hashlib.sha256(body).hexdigest()
        # Each attempt gets its own immutable directory and fact identities, so a retired leftover is never revived.
        key = digest({"feed": feed_sha, "checked_at": checked_at, "advances": sorted((s, d["value"], d["date"]) for s, d in advances.items())})[:24]
        directory = self.root / "nav-refresh" / key
        if not (directory / "receipt.json").exists():
            self._prepare(directory, bundle, advances, feed_sha, checked_at)
        prepared = self.versions.import_prepared(directory, self.root)
        facts = json.loads((directory / "facts.json").read_text())
        swaps = []
        for fact in facts:
            preview = self.versions.preview(fact["fact_id"])
            self.versions.decide(fact["fact_id"], CandidateDecision(candidate_hash=preview["candidate_hash"], decision="approve", role="fact",
                                                                    currency="dated", reviewed=True, reviewer="scheduled_nav_policy"), guard=claim.check if claim else None)
            swaps.append((targets[fact["scheme_id"]], fact["fact_id"]))
        patched = self._patched_build(bundle, base, swaps, prepared["preparation_hash"], current, claim)
        self.versions.activate(patched["id"], CorpusActivation(build_hash=patched["build_hash"], expected_active=base),
                               guard=claim.check if claim else None,
                               superseded=[(old['id'], EvidenceRetirement(candidate_hash=old['candidate_hash'], reason='superseded')) for old, _ in swaps])
        return patched["id"]

    @staticmethod
    def _prepare(directory: Path, bundle: dict, advances: dict, feed_sha: str, checked_at: str):
        directory.mkdir(parents=True, exist_ok=False)
        header = ";".join(HEADER)
        scoped = (header + "\n" + "\n".join(d["line"] for _, d in sorted(advances.items())) + "\n").encode()
        snapshot_sha = hashlib.sha256(scoped).hexdigest()
        (directory / "snapshot.txt").write_bytes(scoped)
        snapshot_id = "snapshot_nav_" + digest({"sha256": snapshot_sha, "checked_at": checked_at})[:20]  # one immutable identity per attempt
        line_numbers = {line: n for n, line in enumerate(scoped.decode().split("\n"), 1)}
        source = {"snapshot_id": snapshot_id, "source_id": snapshot_id, "url": NAV_URL, "resolved_url": NAV_URL, "citation_url": NAV_URL,
                  "authority": "AMFI", "kind": "nav_feed", "content_type": "text/plain", "checked_at": checked_at,
                  "snapshot_path": str((directory / "snapshot.txt").relative_to(directory.parent.parent)), "sha256": snapshot_sha,
                  "discovered_from": "data/source-manifest.json", "redirects": [], "admission": "pending",
                  "extractor_version": EXTRACTOR, "normalizer_version": EXTRACTOR, "full_feed_sha256": feed_sha,
                  "scope": "header and rows of the refreshed roster schemes copied verbatim from the full official feed",
                  "date_basis": "source dates remain independent of fetch/catalog modification times"}
        facts = []
        for scheme, decision in sorted(advances.items()):
            record = {"schema_version": "p1.fact.v1", "scheme_id": scheme, "plan": "Direct", "option": "Growth", "field": "nav",
                      "value": decision["value"], "unit": "INR", "basis": None, "availability": "available", "conditions": None,
                      "verification": "unique_code_ISIN_Direct_Growth", "source_id": snapshot_id,
                      "location": {"format": "csv", "row": line_numbers[decision["line"]], "header": "Net Asset Value"},
                      "effective_date": decision["date"], "document_date": None, "date_basis": "effective", "checked_at": checked_at,
                      "admission": "pending", "quality_reasons": [], "disposition": "reviewable"}
            record["fact_id"] = "fact_" + digest(record)[:24]
            facts.append(record)
        outputs = {"sources.json": [source], "identities.json": [bundle["identities"][s] for s in sorted(advances)], "facts.json": facts,
                   "passages.json": [], "documents.json": [], "conflicts.json": [], "coverage.json": [], "gaps.json": [], "quarantine.json": []}
        hashes = {}
        for name, value in outputs.items():
            (directory / name).write_text(json.dumps(value))
            hashes[name] = hashlib.sha256((directory / name).read_bytes()).hexdigest()
        (directory / "receipt.json").write_text(json.dumps({"schema_version": "p1.preparation.v1", "output_hashes": hashes,
                                                            "extractor_version": EXTRACTOR, "normalizer_version": EXTRACTOR,
                                                            "created_at": checked_at, "model_calls": 0}))

    def _patched_build(self, bundle: dict, base: str | None, swaps: list, preparation_hash: str, current: datetime, claim: ScheduledClaim | None = None) -> dict:
        if base is None:
            raise DomainError("VERSION_CONFLICT", "The active corpus changed during refresh.", 409)
        patched = deepcopy(bundle)
        with self.store.connection() as db:
            fresh = {new: db.execute("SELECT hash,data,review FROM corpus_candidates WHERE id=?", (new,)).fetchone() for _, new in swaps}
        replaced = {old["id"] for old, _ in swaps}
        added = [json.loads(r["data"]) | {"candidate_hash": r["hash"], "admission": json.loads(r["review"])} for r in fresh.values()]
        patched["candidates"] = sorted([c for c in patched["candidates"] if c["id"] not in replaced] + added, key=lambda c: c["id"])
        for old, new in swaps:
            patched["field_index"][old["record"]["scheme_id"] + ":nav"] = new
        receipt = patched["receipt"]
        receipt.update(created_at=utc_now(), base_version=base,
                       candidate_hashes={c["id"]: c["candidate_hash"] for c in patched["candidates"]},
                       source_hashes={c["snapshot"]["snapshot_id"]: c["snapshot"]["sha256"] for c in patched["candidates"]},
                       preparation_hashes=[*receipt.get("preparation_hashes", []), preparation_hash],
                       refresh={"kind": self.kind, "schemes": len(swaps), "checked_at": current.astimezone(IST).isoformat(), "model_calls": 0})
        build_hash = digest(patched)
        id = "corpus-" + build_hash
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            if claim:
                claim.check(db)
            db.execute("INSERT OR IGNORE INTO corpus_builds VALUES(?,?,?)", (id, build_hash, json.dumps(patched)))
        return {"id": id, "build_hash": build_hash}

    # -- recovery ---------------------------------------------------------------------------------------------
    def reconcile(self, claim: ScheduledClaim | None = None):
        """Retire NAV leftovers of an interrupted refresh so a later ordinary build cannot see competing facts."""
        bundle = self.versions.bundle()
        if not bundle:
            return
        live = {c["id"] for c in bundle["candidates"]}
        current = {c["record"]["scheme_id"]: c["record"]["effective_date"] for c in bundle["candidates"] if c["role"] == "fact" and c["record"]["field"] == "nav"}
        with self.store.connection() as db:
            retired = {r[0] for r in db.execute("SELECT id FROM retired_evidence")}
            rows = db.execute("SELECT id,hash,data,review FROM corpus_candidates WHERE decision='approve'").fetchall()
        for row in rows:
            candidate, id = json.loads(row["data"]), row["id"]
            record = candidate["record"]
            if id in live or id in retired or candidate["role"] != "fact" or record["field"] != "nav" or record["scheme_id"] not in current:
                continue
            ours = json.loads(row["review"]).get("reviewer") == "scheduled_nav_policy"
            if ours:
                self.versions.retire(id, EvidenceRetirement(candidate_hash=row["hash"], reason="uncertain"), guard=claim.check if claim else None)
