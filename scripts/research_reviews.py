"""Collect a fresh bounded review sample, with privacy filtering before saving.

Uses the M3 acquisition lessons with a new corpus and key. No raw responses,
reviewer names, original review IDs, or contact fields are written to disk.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import hmac
import importlib
import json
import os
import re
import secrets
import ssl
import time
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/research"
UTC = dt.timezone.utc
IST = ZoneInfo("Asia/Kolkata")
NOW = dt.datetime.now(IST)
CURRENT_MONDAY = NOW.date() - dt.timedelta(days=NOW.weekday())
REPORT_START = CURRENT_MONDAY - dt.timedelta(days=7)
HISTORY_START = REPORT_START - dt.timedelta(weeks=11)
SINCE = dt.datetime.combine(HISTORY_START, dt.time.min, IST).astimezone(UTC)
MAX_SECONDS = 180
MAX_PAGES = 30
MAX_BYTES = 4_000_000
PATTERNS = [r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", r"https?://[^\s<>]+",
            r"(?<!\w)\+?\d[\d ()-]{7,}\d(?!\w)", r"\b[A-Z]{5}\d{4}[A-Z]\b",
            r"\b[\w.-]+@(?:ok\w+|ybl|ibl|axl|paytm|upi|apl)\b",
            r"(?i)\b(?:account|customer|client|device|order|ticket|pan|aadhaar|aadhar)\s*(?:number|no\.?|id)\s*[:#=-]?\s*[A-Za-z0-9_-]{4,}\b",
            r"(?i)\b(?:account|customer|client|device|order|ticket|pan|aadhaar|aadhar)\s*(?:number|no\.?|id)?\s*[:#=-]\s*[A-Za-z0-9_-]{4,}\b",
            r"(?i)\b(?:otp|one[ -]time[ -]password|verification[ -]code)\s*(?:is|was|:|=)?\s*\d{4,8}\b"]


def request(url, body=None, headers=None):
    from urllib.parse import urlparse
    if urlparse(url).hostname not in {"play.google.com", "itunes.apple.com"}:
        raise ValueError("unexpected_source_host")
    req = urllib.request.Request(url, data=body, headers={"User-Agent": "Mozilla/5.0", **(headers or {})})
    with urllib.request.urlopen(req, timeout=15, context=ssl.create_default_context()) as response:
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("response_size_limit")
    return data


def privacy(text: str, author: str) -> tuple[str, bool, bool]:
    original = text
    text = unicodedata.normalize("NFKC", text)
    text = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in text)
    if len(author.strip()) >= 3:
        text = re.sub(r"(?<!\w)" + re.escape(author.strip()) + r"(?!\w)", "[redacted]", text, flags=re.I)
    for pattern in PATTERNS:
        text = re.sub(pattern, "[redacted]", text, flags=re.I)
    # Conservative loss of text is preferable to retaining uncertain identifiers.
    uncertain = bool(re.search(r"(?i)\b(?:my name is|मेरा नाम|regards[, :]|account number|pan number|aadhaar number)\b", text))
    uncertain |= bool(re.search(r"(?i)\b(?:otp|verification code)\b[^.!?]{0,30}\b(?:one|two|three|four|five|six|seven|eight|nine|zero)\b", text))
    return "" if uncertain else text.strip(), text != original or uncertain, uncertain


def record(store, source_id, date, rating, text, author, key):
    if date < SINCE or date > NOW.astimezone(UTC) + dt.timedelta(days=1) or not 1 <= rating <= 5:
        return None
    text, changed, uncertain = privacy(text, author)
    ref = hmac.new(key, (store + "|" + source_id).encode(), hashlib.sha256).hexdigest()[:32]
    return {"review_ref": ref, "store": store, "date": date.astimezone(UTC).isoformat(),
            "rating": rating, "text": text, "redacted": changed, "quarantined": uncertain,
            "verbatim_quote_eligible": bool(text) and not changed}


def google(key):
    verified = ssl._create_default_https_context
    try:
        module = importlib.import_module("google_play_scraper.features.reviews")
        specs = importlib.import_module("google_play_scraper.constants.element")
        scraper = importlib.import_module("google_play_scraper")
    finally:
        ssl._create_default_https_context = verified
    calls = 0

    def post(url, data, headers):
        nonlocal calls
        if calls >= MAX_PAGES:
            raise ValueError("request_limit")
        calls += 1
        return request(url, data.encode() if isinstance(data, str) else data, headers).decode("utf-8")

    module.post = post
    url = module.Formats.Reviews.build(lang="en", country="in")
    rows = {}
    dates = []
    errors = []
    token = None
    stop = "request_limit"
    start = time.monotonic()
    observed = 0
    for page in range(1, MAX_PAGES + 1):
        if time.monotonic() - start > MAX_SECONDS:
            stop = "duration_limit"
            break
        try:
            raw, next_token = module._fetch_review_items(url, "com.nextbillion.groww", scraper.Sort.NEWEST.value, 500, None, None, token)
            if not raw:
                stop = "empty_page"
                break
            page_dates = []
            for item in raw:
                observed += 1
                try:
                    date = dt.datetime.fromtimestamp(item[5][0], UTC)
                    dates.append(date)
                    page_dates.append(date)
                    fields = {name: spec.extract_content(item) for name, spec in specs.ElementSpecs.Review.items()}
                    row = record("google_play", fields.get("reviewId", ""), date, int(fields.get("score", 0)),
                                 fields.get("content", ""), fields.get("userName", ""), key)
                    if row:
                        rows[row["review_ref"]] = row
                except (ValueError, TypeError, KeyError, IndexError):
                    errors.append({"page": page, "category": "invalid_record"})
            print(json.dumps({"stage": "reviews", "store": "google_play", "page": page, "saved": len(rows),
                              "earliest_observed": min(page_dates).isoformat() if page_dates else None}), flush=True)
            if page_dates and min(page_dates) < SINCE:
                stop = "historical_boundary_reached"
                break
            if not next_token or isinstance(next_token, list):
                stop = "no_continuation"
                break
            if next_token == token:
                stop = "repeated_continuation"
                break
            token = next_token
            time.sleep(0.25)
        except Exception as exc:
            errors.append({"page": page, "error_type": type(exc).__name__, "http_status": getattr(exc, "code", None)})
            stop = "source_error"
            break
    return list(rows.values()), {"source_url": "https://play.google.com/store/apps/details?id=com.nextbillion.groww&hl=en_IN",
                                "requests": calls, "observed": observed, "stop_reason": stop, "errors": errors,
                                "earliest_observed": min(dates).isoformat() if dates else None,
                                "latest_observed": max(dates).isoformat() if dates else None,
                                "completeness": "not_guaranteed", "locale": "en_IN"}


def apple(key):
    rows = {}
    observed = []
    errors = []
    stop = "feed_page_limit"
    pages = 0
    for page in range(1, 11):
        try:
            feed = json.loads(request(f"https://itunes.apple.com/in/rss/customerreviews/page={page}/id=1404871703/sortby=mostrecent/json")).get("feed", {})
            entries = feed.get("entry", [])
            if isinstance(entries, dict):
                entries = [entries]
            items = [x for x in entries if "im:rating" in x]
            if not items:
                stop = "empty_page"
                break
            pages += 1
            dates = []
            for item in items:
                date = dt.datetime.fromisoformat(item["updated"]["label"]).astimezone(UTC)
                observed.append(date)
                dates.append(date)
                row = record("app_store", item.get("id", {}).get("label", ""), date, int(item["im:rating"]["label"]),
                             item.get("content", {}).get("label", ""), item.get("author", {}).get("name", {}).get("label", ""), key)
                if row:
                    rows[row["review_ref"]] = row
            if min(dates) < SINCE:
                stop = "historical_boundary_reached"
                break
            time.sleep(0.25)
        except Exception as exc:
            errors.append({"page": page, "error_type": type(exc).__name__, "http_status": getattr(exc, "code", None)})
            stop = "source_error"
            break
    return list(rows.values()), {"source_url": "https://itunes.apple.com/in/rss/customerreviews/page=1/id=1404871703/sortby=mostrecent/json",
                                "pages": pages, "stop_reason": stop, "errors": errors,
                                "earliest_observed": min(observed).isoformat() if observed else None,
                                "latest_observed": max(observed).isoformat() if observed else None,
                                "completeness": "feed_limited_not_guaranteed", "date_semantics": "entry_updated_not_proven_creation_date"}


def main():
    if (OUT / "review-manifest.json").exists():
        raise SystemExit("Preserve the existing review snapshot before another collection.")
    private = ROOT / "data/private"
    private.mkdir(parents=True, exist_ok=True, mode=0o700)
    key_path = private / "review-reference.key"
    if not key_path.exists():
        descriptor = os.open(key_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(secrets.token_bytes(32))
    key = key_path.read_bytes()
    manifest = {"checked_at": NOW.isoformat(), "requested_history_start": SINCE.isoformat(),
                "reporting_week": {"start": str(REPORT_START), "end_exclusive": str(CURRENT_MONDAY), "timezone": "Asia/Kolkata"},
                "privacy": "automated pattern filtering; uncertain text withheld; publication still requires quote review",
                "raw_responses_or_author_fields_saved": False, "sources": {}}
    OUT.mkdir(parents=True, exist_ok=True)
    for store, collector in [("google_play", google), ("app_store", apple)]:
        rows, details = collector(key)
        rows.sort(key=lambda x: x["date"], reverse=True)
        with (OUT / f"{store}-reviews.jsonl").open("w") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        with (OUT / f"{store}-reviews.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["review_ref", "store", "date", "rating", "text", "redacted", "quarantined", "verbatim_quote_eligible"])
            writer.writeheader()
            writer.writerows(rows)
        weeks = Counter()
        selected = 0
        eligible = 0
        for row in rows:
            day = dt.datetime.fromisoformat(row["date"]).astimezone(IST).date()
            weeks[str(day - dt.timedelta(days=day.weekday()))] += 1
            if REPORT_START <= day < CURRENT_MONDAY:
                selected += 1
                eligible += row["verbatim_quote_eligible"]
        details.update(saved=len(rows), redacted=sum(x["redacted"] for x in rows),
                       quarantined=sum(x["quarantined"] for x in rows),
                       selected_week_reviews=selected, selected_week_verbatim_candidates=eligible,
                       weekly_counts=dict(sorted(weeks.items())))
        manifest["sources"][store] = details
        (OUT / "review-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        print(json.dumps({"stage": "reviews_complete", "store": store, "saved": len(rows),
                          "selected_week": selected, "stop": details["stop_reason"]}), flush=True)


if __name__ == "__main__":
    main()
