import csv
import hashlib
import io
import json
import re
import uuid
from contextlib import nullcontext
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from .domain import DomainError, ImportReceipt, ImportReviews, Pulse, PublicPulse, PublishPulse, Quote, Recurrence, Review, Theme, now
from .privacy import OUT_OF_SCOPE, sensitive, safe_input
from .store import Store, digest

IST = ZoneInfo("Asia/Kolkata")
THEMES = (
    ("KYC & onboarding", r"\b(kyc|onboard|verification|sign.?up)\b", "Check where users need clearer onboarding guidance."),
    ("Payments & SIPs", r"\b(payment|autopay|sip|mandate|debit)\b", "Review payment status and SIP guidance for recurring confusion."),
    ("Withdrawals", r"\b(withdraw|withdrawal|redeem|redemption)\b", "Inspect withdrawal status messages and explain the supported steps."),
    ("Statements & records", r"\b(statement|report|history|transaction record)\b", "Check whether statement and record access is easy to find."),
    ("App experience", r"\b(crash|slow|login|loading|bug|error)\b", "Inspect the reported app journey and clarify recovery options."),
)


def classify(text: str) -> str:
    return next((name for name, pattern, _ in THEMES if re.search(pattern, text, re.I)), "Generic / unclassified")


def parse_date(value: str) -> str:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None: parsed = parsed.replace(tzinfo=IST)
    return parsed.astimezone(timezone.utc).isoformat()


class Weekly:
    def __init__(self, store: Store):
        self.store = store

    def import_reviews(self, request: ImportReviews, *, db=None) -> ImportReceipt:
        if not request.privacy_reviewed or not request.reuse_reviewed:
            raise DomainError("REVIEW_REQUIRED", "Confirm privacy/context and source-use review before import.")
        safe_input(request.source_ref)
        start, end = period(request.week) if request.week else (None, None)
        fingerprint = hashlib.sha256(request.csv.encode()).hexdigest()
        if request.expected_sha256 is not None and request.expected_sha256 != fingerprint:
            raise DomainError("HASH_MISMATCH", "The uploaded file differs from the reviewed manifest.", 409)
        reader = csv.DictReader(io.StringIO(request.csv))
        if not reader.fieldnames or not {"date", "rating", "text"}.issubset(reader.fieldnames):
            raise DomainError("INVALID_IMPORT", "Use date, rating, text, optional review_id and quote_eligible columns.")
        if set(reader.fieldnames) - {"date", "rating", "text", "review_id", "quote_eligible"}:
            raise DomainError("INVALID_IMPORT", "Remove reviewer identity and other unapproved columns before uploading.")
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise DomainError("INVALID_IMPORT", "Use unique reviewed CSV column names.")
        records, excluded, row_count = [], 0, 0
        for index, row in enumerate(reader):
            row_count += 1
            if index >= 5000: raise DomainError("IMPORT_LIMIT", "Import at most 5,000 reviewed rows at once.")
            if row.get(None):
                raise DomainError("INVALID_IMPORT", "Each row must match the reviewed CSV columns.")
            text = row.get("text", "").strip()
            if not text or sensitive(text): excluded += 1; continue
            try:
                date, rating = parse_date(row["date"]), int(row["rating"])
                if not 1 <= rating <= 5: raise ValueError()
            except (ValueError, TypeError):
                excluded += 1; continue
            if start and not start.astimezone(timezone.utc) <= datetime.fromisoformat(date) < end.astimezone(timezone.utc):
                raise DomainError("PERIOD_MISMATCH", "Every selected row must belong to the reviewed IST week.", 409)
            eligibility = row.get('quote_eligible', 'true').lower()
            if eligibility not in {'true', 'false'}: raise DomainError('INVALID_IMPORT', 'Quote eligibility must be true or false.')
            ref = digest({"quote_eligible": eligibility, "source": request.source_ref, "source_ref": row.get("review_id"), "date": date, "rating": rating, "text": text})
            canonical = digest({"source": request.source_ref, "source_ref": row["review_id"]}) if row.get("review_id") else ref
            records.append(Review(id=ref, canonical_ref=canonical, date=date, rating=rating, text=text, theme=classify(text), verbatim_quote_eligible=eligibility == 'true', evidence_suitable=len(text.split()) >= 10 and not OUT_OF_SCOPE.search(text)))
        if request.expected_count is not None and request.expected_count != row_count:
            raise DomainError("COUNT_MISMATCH", "The uploaded row count differs from the reviewed manifest.", 409)
        receipt = ImportReceipt(id=str(uuid.uuid4()), accepted=0, excluded=excluded, sha256=fingerprint, source_ref=request.source_ref, source_sha256=request.source_sha256, source_count=request.source_count, week=request.week, rows=row_count, source_complete=request.source_complete)
        with self.store.connection() if db is None else nullcontext(db) as connection:
            if db is None:
                connection.execute("BEGIN IMMEDIATE")
            db = connection
            existing = db.execute("SELECT data FROM imports WHERE hash=?", (fingerprint,)).fetchone()
            if existing:
                saved = ImportReceipt.model_validate_json(existing["data"])
                if saved.source_ref != request.source_ref or saved.week != request.week or saved.source_sha256 != request.source_sha256 or saved.source_count != request.source_count or saved.source_complete != request.source_complete:
                    raise DomainError("MANIFEST_CONFLICT", "This file already has a different reviewed source or period.", 409)
                return saved
            for item in records:
                receipt.accepted += db.execute("INSERT OR IGNORE INTO reviews VALUES(?,?,?)",
                                             (item.id, item.model_dump_json(), item.date)).rowcount
            db.execute("INSERT INTO imports VALUES(?,?,?)", (receipt.id, fingerprint, receipt.model_dump_json()))
            for item in records:
                db.execute("INSERT OR IGNORE INTO import_reviews VALUES(?,?)", (receipt.id, item.id))
        return receipt

    def build(self, run_id, week, reviews, signals, assignments, failed_batches, actions=None, *, source_partial=False):
        _, end = period(week)
        counts = Counter(assignments.get(r.id, "Classification incomplete") for r in reviews)
        default_actions = {name: action for name, _, action in THEMES}
        if actions is not None:
            default_actions.update(actions)
        themes = [Theme(name=name, count=count, action=default_actions[name])
                  for name, count in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
                  if name in default_actions][:3]
        quotes = []
        for review in sorted(reviews, key=lambda r: (r.rating, r.id)):
            words = list(re.finditer(r"\S+", review.text))
            theme = assignments.get(review.id)
            if not review.verbatim_quote_eligible or not review.evidence_suitable or len(words) < 10 or theme not in default_actions or OUT_OF_SCOPE.search(review.text): continue
            offset = words[min(29, len(words)-1)].end()
            text = review.text[:offset]
            if sensitive(text): continue
            quotes.append(Quote(review_id=review.id, text=text, start=0, end=offset))
            if len(quotes) == 3: break
        partial = source_partial or bool(failed_batches) or len(quotes) < 3 or len(themes) < 3
        parts = [f"App feedback for {week} to {end.date().isoformat()} (end exclusive): {len(reviews)} reviewed submissions."]
        for item in themes: parts.append(f"{item.name}: {item.count} reviews. {item.action}")
        parts.extend(f'“{quote.text}”' for quote in quotes)
        if counts.get("Generic / unclassified"):
            parts.append(f"Generic / unclassified: {counts['Generic / unclassified']} reviews.")
        if failed_batches:
            parts.append(f"Classification incomplete: {counts.get('Classification incomplete', 0)} reviews; all remain in the denominator.")
        if partial: parts.append("Coverage is partial: suitable theme or quote evidence is limited.")
        if source_partial: parts.append('The review source fetch was incomplete; counts cover only the approved selected rows.')
        if signals: parts.append("Recurring support questions are listed separately from app-review counts for IST week " + (signals[0].week or week) + ".")
        if any(s.origin == "reviewer_validation" for s in signals): parts.append("Validation submissions are labelled separately from investor questions.")
        body = "\n\n".join(parts)
        if len(body.split()) > 250: raise DomainError("OUTPUT_LIMIT", "The pulse needs a shorter reviewed draft.")
        pulse = Pulse(id=run_id, week=week, end=end.date().isoformat(), total=len(reviews), themes=themes,
                      quotes=quotes, signals=signals, partial=partial, body=body,
                      review_ids=[r.id for r in reviews], counts=dict(counts), classified=len(assignments),
                      failed_batches=failed_batches, payload_hash="")
        pulse.payload_hash = projection_hash(pulse)
        return pulse

    def get(self, id: str) -> Pulse:
        with self.store.connection() as db:
            row = db.execute("SELECT data FROM pulses WHERE id=?", (id,)).fetchone()
        if not row: raise DomainError("NOT_FOUND", "Pulse not found.", 404)
        return Pulse.model_validate_json(row["data"])

    def publish(self, id: str, request: PublishPulse) -> Pulse:
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT data FROM pulses WHERE id=?", (id,)).fetchone()
            if not row: raise DomainError("NOT_FOUND", "Pulse not found.", 404)
            pulse = Pulse.model_validate_json(row["data"])
            if pulse.version != request.version or pulse.payload_hash != request.payload_hash or projection_hash(pulse) != pulse.payload_hash:
                raise DomainError("VERSION_CONFLICT", "Inspect the current exact public preview.", 409)
            if not request.public_reuse_reviewed or not request.quotes_reviewed:
                raise DomainError("REVIEW_REQUIRED", "Review the exact public output, quote context, and public reuse permission.")
            if pulse.status == "published": return pulse
            if sensitive(pulse.body) or len(pulse.body.split()) > 250:
                raise DomainError("PUBLICATION_BLOCKED", "The public output failed its content checks.")
            if sum(pulse.counts.values()) != pulse.total or len(pulse.quotes) > 3 or len(pulse.themes) > 3:
                raise DomainError("PUBLICATION_BLOCKED", "Counts or quote limits changed.")
            for quote in pulse.quotes:
                review_row = db.execute("SELECT data FROM reviews WHERE id=?", (quote.review_id,)).fetchone()
                review = Review.model_validate_json(review_row["data"]) if review_row else None
                if not review or quote.review_id not in pulse.review_ids or quote.text != review.text[quote.start:quote.end] or not 4 <= len(quote.text.split()) <= 30 or OUT_OF_SCOPE.search(quote.text) or sensitive(quote.text):
                    raise DomainError("QUOTE_BLOCKED", "Quote evidence changed or failed privacy checks.")
            pulse.status, pulse.published_at = "published", now()
            db.execute("UPDATE pulses SET data=? WHERE id=?", (pulse.model_dump_json(), id))
            self.store.event(db, "pulse_published", id, {"version": pulse.version, "payload_hash": pulse.payload_hash, "reviewer": "shared"})
        return pulse

    def public(self, id: str) -> PublicPulse:
        pulse = self.get(id)
        if pulse.status != "published": raise DomainError("NOT_FOUND", "Published pulse not found.", 404)
        return PublicPulse(id=pulse.id, week=pulse.week, end=pulse.end, version=pulse.version, total=pulse.total,
                           themes=pulse.themes, quotes=[q.text for q in pulse.quotes], signals=pulse.signals,
                           partial=pulse.partial, body=pulse.body, published_at=pulse.published_at or "", counts=pulse.counts, classified=pulse.classified)

    def published(self) -> list[PublicPulse]:
        candidates = [self.public(row["id"]) for row in self.store.items("pulses", 100)
                      if json.loads(row["data"])["status"] == "published"]
        latest: dict[str, PublicPulse] = {}
        for pulse in sorted(candidates, key=lambda p: p.published_at, reverse=True):
            latest.setdefault(pulse.week, pulse)
        return sorted(latest.values(), key=lambda p: p.week, reverse=True)

    def evidence(self, id: str) -> list[Review]:
        pulse = self.get(id)
        with self.store.connection() as db:
            rows = [db.execute("SELECT data FROM reviews WHERE id=?", (ref,)).fetchone() for ref in pulse.review_ids]
            batches = db.execute("SELECT data FROM weekly_batches WHERE run_id=?", (pulse.id,)).fetchall()
        assignments = {id:theme for row in batches for id,theme in json.loads(row["data"])['assignments'].items()}
        reviews = [Review.model_validate_json(row["data"]) for row in rows]
        return [r.model_copy(update={'theme': assignments.get(r.id, 'Classification incomplete')}) if batches else r for r in reviews]


def period(week):
    try:
        start = datetime.strptime(week, "%Y-%m-%d").replace(tzinfo=IST)
    except (ValueError, TypeError):
        raise DomainError("INVALID_WEEK", "Choose a Monday in YYYY-MM-DD format.") from None
    end = start + timedelta(days=7)
    if start.weekday() != 0 or end > datetime.now(IST):
        raise DomainError("INVALID_WEEK", "Choose a completed week beginning on Monday.")
    return start, end


def projection_hash(pulse):
    return digest({key: value for key, value in pulse.model_dump().items()
                   if key not in {"status", "published_at", "payload_hash", "analysis_method", "review_ids", "failed_batches"}})
