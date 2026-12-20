import csv
import hashlib
import io
import json
import re
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from .domain import DomainError, ImportReceipt, ImportReviews, Pulse, PublicPulse, PublishPulse, Quote, Recurrence, Review, Theme, now
from .privacy import OUT_OF_SCOPE, sensitive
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

    def import_reviews(self, request: ImportReviews) -> ImportReceipt:
        if not request.privacy_reviewed or not request.reuse_reviewed:
            raise DomainError("REVIEW_REQUIRED", "Confirm privacy/context and source-use review before import.")
        fingerprint = hashlib.sha256(request.csv.encode()).hexdigest()
        if request.expected_sha256 is not None and request.expected_sha256 != fingerprint:
            raise DomainError("HASH_MISMATCH", "The uploaded file differs from the reviewed manifest.", 409)
        reader = csv.DictReader(io.StringIO(request.csv))
        if not reader.fieldnames or not {"date", "rating", "text"}.issubset(reader.fieldnames):
            raise DomainError("INVALID_IMPORT", "Use only date, rating, text, and optional review_id columns.")
        if set(reader.fieldnames) - {"date", "rating", "text", "review_id"}:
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
            ref = digest({"source_ref": row.get("review_id"), "date": date, "rating": rating, "text": text})
            canonical = digest({"source_ref": row["review_id"]}) if row.get("review_id") else ref
            records.append(Review(id=ref, canonical_ref=canonical, date=date, rating=rating, text=text, theme=classify(text)))
        if request.expected_count is not None and request.expected_count != row_count:
            raise DomainError("COUNT_MISMATCH", "The uploaded row count differs from the reviewed manifest.", 409)
        receipt = ImportReceipt(id=str(uuid.uuid4()), accepted=0, excluded=excluded, sha256=fingerprint)
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT data FROM imports WHERE hash=?", (fingerprint,)).fetchone()
            if existing:
                return ImportReceipt.model_validate_json(existing["data"])
            for item in records:
                receipt.accepted += db.execute("INSERT OR IGNORE INTO reviews VALUES(?,?,?)",
                                             (item.id, item.model_dump_json(), item.date)).rowcount
            db.execute("INSERT INTO imports VALUES(?,?,?)", (receipt.id, fingerprint, receipt.model_dump_json()))
            for item in records:
                db.execute("INSERT OR IGNORE INTO import_reviews VALUES(?,?)", (receipt.id, item.id))
        return receipt

    def generate(self, week: str) -> Pulse:
        try:
            start = datetime.strptime(week, "%Y-%m-%d").replace(tzinfo=IST)
        except ValueError:
            raise DomainError("INVALID_WEEK", "Choose a Monday in YYYY-MM-DD format.") from None
        if start.weekday() != 0 or start + timedelta(days=7) > datetime.now(IST):
            raise DomainError("INVALID_WEEK", "Choose a completed week beginning on Monday.")
        end = start + timedelta(days=7)
        with self.store.connection() as db:
            rows = db.execute("""WITH latest AS (
                SELECT data,date,ROW_NUMBER() OVER (
                  PARTITION BY COALESCE(NULLIF(json_extract(data,'$.canonical_ref'),''),id)
                  ORDER BY rowid DESC) AS position FROM reviews)
                SELECT data FROM latest WHERE position=1 AND date>=? AND date<? ORDER BY json_extract(data,'$.id')""",
                              (start.astimezone(timezone.utc).isoformat(), end.astimezone(timezone.utc).isoformat())).fetchall()
            question_rows = db.execute("SELECT s.signal_key FROM question_signals s JOIN questions q ON q.id=s.question_id WHERE q.created_at>=? AND q.created_at<?",
                                      (start.astimezone(timezone.utc).isoformat(), end.astimezone(timezone.utc).isoformat())).fetchall()
        reviews = [Review.model_validate_json(row["data"]) for row in rows]
        counts = Counter(r.theme for r in reviews)
        actions = {name: action for name, _, action in THEMES}
        themes = [Theme(name=name, count=count, action=actions[name])
                  for name, count in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])) if name in actions][:3]
        quotes = []
        for review in sorted(reviews, key=lambda r: (r.rating, r.id)):
            words = list(re.finditer(r"\S+", review.text))
            if len(words) < 10 or review.theme not in actions or OUT_OF_SCOPE.search(review.text): continue
            text = review.text[:words[min(29, len(words)-1)].end()]
            quotes.append(Quote(review_id=review.id, text=text))
            if len(quotes) == 3: break
        signal_counts = Counter(r["signal_key"] for r in question_rows)
        signals = [Recurrence(title=key.replace("-", " ").replace(":", " · "), count=count)
                   for key, count in sorted(signal_counts.items(), key=lambda pair: (-pair[1], str(pair[0])))
                   if key and count >= 5]
        partial = len(quotes) < 3 or not themes
        parts = [f"App feedback for {week} to {end.date().isoformat()} (end exclusive): {len(reviews)} reviewed submissions."]
        for item in themes: parts.append(f"{item.name}: {item.count} reviews. {item.action}")
        parts.extend(f'“{quote.text}”' for quote in quotes)
        if partial: parts.append("Coverage is partial: suitable theme or quote evidence is limited.")
        if signals: parts.append("Recurring support questions are listed separately from app-review counts.")
        body = "\n\n".join(parts)
        if len(body.split()) > 250: raise DomainError("OUTPUT_LIMIT", "The pulse needs a shorter reviewed draft.")
        identity = digest({"week": week, "reviews": [r.id for r in reviews], "signals": [s.model_dump() for s in signals], "taxonomy": "baseline-v1"})
        with self.store.connection() as db:
            existing = db.execute("SELECT data FROM pulses WHERE id=?", (identity,)).fetchone()
            if existing: return Pulse.model_validate_json(existing["data"])
            pulse = Pulse(id=identity, week=week, end=end.date().isoformat(), total=len(reviews), themes=themes,
                          quotes=quotes, signals=signals, partial=partial, body=body,
                          review_ids=[review.id for review in reviews],
                          payload_hash=digest({"body": body, "week": week, "end": end.date().isoformat(), "total": len(reviews),
                                               "themes": [t.model_dump() for t in themes], "quotes": [q.model_dump() for q in quotes],
                                               "signals": [s.model_dump() for s in signals], "partial": partial, "version": 1}))
            db.execute("INSERT INTO pulses VALUES(?,?)", (identity, pulse.model_dump_json()))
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
            if pulse.version != request.version or pulse.payload_hash != request.payload_hash:
                raise DomainError("VERSION_CONFLICT", "Inspect the current exact public preview.", 409)
            if not request.public_reuse_reviewed or not request.quotes_reviewed:
                raise DomainError("REVIEW_REQUIRED", "Review the exact public output, quote context, and public reuse permission.")
            if pulse.status == "published": return pulse
            for quote in pulse.quotes:
                review_row = db.execute("SELECT data FROM reviews WHERE id=?", (quote.review_id,)).fetchone()
                if not review_row or quote.text not in Review.model_validate_json(review_row["data"]).text or sensitive(quote.text):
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
                           partial=pulse.partial, body=pulse.body, published_at=pulse.published_at or "")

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
        return [Review.model_validate_json(row["data"]) for row in rows]
