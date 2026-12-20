"""Bounded public-source research. Save allowlisted facts, never raw responses.

This is a research collector, not an application importer or source eligibility
approval. It makes no paid calls and performs no external writes.
"""
from __future__ import annotations

import concurrent.futures as futures
import csv
import datetime as dt
import hashlib
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/research"
TIMEOUT = 15
MAX_BYTES = 6_000_000
CHECKED = dt.datetime.now(dt.timezone.utc).isoformat()
SOURCES: list[dict] = []
FIELDS = ["scheme_code", "direct_scheme_code", "scheme_name", "search_id", "isin",
          "plan_type", "scheme_type", "category", "sub_category", "nav", "nav_date",
          "expense_ratio", "base_expense_ratio", "min_investment_amount",
          "min_sip_investment", "sip_allowed", "lumpsum_allowed", "exit_load", "lock_in"]


class OfficialRedirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, allowed_hosts: set[str]):
        self.allowed_hosts = allowed_hosts
        self.redirects: list[dict] = []

    def redirect_request(self, request, fp, code, msg, headers, newurl):
        require_official(newurl, self.allowed_hosts)
        self.redirects.append({"from": request.full_url, "to": newurl, "status": code})
        return super().redirect_request(request, fp, code, msg, headers, newurl)


def require_official(url: str, allowed_hosts: set[str]) -> None:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in allowed_hosts or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError("source_not_allowlisted")


def fetch(url: str, *, allowed_hosts: set[str] | None = None, max_bytes: int = MAX_BYTES,
          timeout: int = TIMEOUT) -> tuple[dict, bytes]:
    start = time.monotonic()
    row = {"source_id": "src_" + hashlib.sha256(url.encode()).hexdigest()[:12],
           "url": url, "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(), "status": "failed"}
    redirects = OfficialRedirects(allowed_hosts) if allowed_hosts is not None else None
    try:
        if allowed_hosts is not None:
            require_official(url, allowed_hosts)
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        opener = urllib.request.build_opener(redirects) if redirects else None
        with (opener.open(request, timeout=timeout) if opener else urllib.request.urlopen(request, timeout=timeout)) as response:
            row.update(http_status=response.status, resolved_url=response.url,
                       content_type=response.headers.get("content-type", ""),
                       last_modified=response.headers.get("last-modified"))
            chunks, size = [], 0
            while True:
                if time.monotonic() - start > timeout * 2:
                    raise TimeoutError("acquisition_deadline")
                chunk = response.read(min(65536, max_bytes + 1 - size))
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
                if size > max_bytes:
                    raise ValueError("response_size_limit")
            body = b"".join(chunks)
        row.update(status="fetched", bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
    except Exception as exc:
        body = b""
        row.update(error_type=type(exc).__name__, http_status=getattr(exc, "code", None))
    row["elapsed_ms"] = round((time.monotonic() - start) * 1000)
    if redirects:
        row["redirects"] = redirects.redirects
    return row, body


def page(body: bytes) -> tuple[BeautifulSoup, dict]:
    soup = BeautifulSoup(body, "html.parser")
    tag = soup.find("script", id="__NEXT_DATA__")
    data = json.loads(tag.string) if tag and tag.string else {}
    return soup, data.get("props", {}).get("pageProps", {})


def save(name: str, value) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def clean(text: str) -> str:
    text = BeautifulSoup(text or "", "html.parser").get_text(" ", strip=True)
    for pattern in [r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
                    r"(?<!\w)\+?\d[\d ()-]{7,}\d(?!\w)",
                    r"\b[A-Z]{5}\d{4}[A-Z]\b"]:
        text = re.sub(pattern, "[redacted]", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()


def funds() -> list[dict]:
    candidates: dict[str, list[str]] = {}
    for house in ["hdfc", "groww"]:
        url = f"https://groww.in/mutual-funds/amc/{house}-mutual-funds"
        source, body = fetch(url)
        source.update(kind="fund_directory", authority="Groww official platform", role="discovery")
        SOURCES.append(source)
        soup, _ = page(body)
        links = []
        for anchor in soup.select("a[href]"):
            full = urllib.parse.urljoin(url, anchor["href"])
            slug = full.rsplit("/", 1)[-1]
            if slug.startswith(house + "-") and slug.endswith("direct-growth") and "/amc/" not in full:
                if full not in links:
                    links.append(full)
        candidates[house] = links
    save("fund-candidates.json", candidates)
    # Groww AMC adds primary-source identities and diversified fund candidates.
    primary, body = fetch("https://www.growwmf.in/")
    primary.update(kind="amc_directory", authority="Groww AMC", role="discovery")
    SOURCES.append(primary)
    _, props = page(body)
    groww_primary = {}
    for group, rows in props.get("fundCategoryMap", {}).items():
        if group in {"etf", "nfo"}:
            continue
        for item in rows:
            slug = item.get("searchId")
            if slug:
                groww_primary[slug] = {"title": item.get("schemeName"), "isin": item.get("isin"),
                                       "category": item.get("category"), "subcategory": item.get("subCategory"),
                                       "risk": item.get("risk")}
    priorities = ["groww-small-cap-fund-direct-growth", "groww-multicap-fund-direct-growth",
                  "groww-large-cap-fund-direct-growth", "groww-value-discovery-fund-direct-growth",
                  "groww-elss-tax-saver-fund-direct-growth", "groww-aggressive-hybrid-fund-direct-growth",
                  "groww-arbitrage-fund-direct-growth", "groww-liquid-fund-direct-growth",
                  "groww-overnight-fund-direct-growth", "groww-short-duration-fund-direct-growth",
                  "groww-dynamic-bond-fund-direct-growth", "groww-nifty-total-market-index-fund-direct-growth",
                  "groww-nifty-smallcap-250-index-fund-direct-growth", "groww-nifty-50-index-fund-direct-growth",
                  "groww-silver-etf-fof-direct-growth"]
    primary_urls = ["https://groww.in/mutual-funds/" + slug for slug in groww_primary]
    ordered_groww = ["https://groww.in/mutual-funds/" + slug for slug in priorities
                     if slug in groww_primary or "https://groww.in/mutual-funds/" + slug in candidates["groww"]]
    ordered_groww += [url for url in candidates["groww"] + primary_urls if url not in ordered_groww]
    ordered_hdfc = [u for u in candidates["hdfc"] if "mid-cap-opportunities" not in u]

    def extract(url: str) -> tuple[dict, dict | None]:
        source, body = fetch(url)
        source.update(kind="fund_snapshot", authority="Groww official platform", role="facts")
        if not body:
            return source, None
        _, props = page(body)
        f = props.get("mfServerSideData", {})
        if not f or f.get("plan_type") != "Direct" or not f.get("isin"):
            source["extraction_status"] = "missing_or_wrong_scheme"
            return source, None
        facts = {k: f.get(k) for k in FIELDS}
        expense_history = f.get("historic_fund_expense") or []
        facts["expense_effective_date"] = expense_history[0].get("as_on_date") if expense_history else None
        facts["source_id"] = source["source_id"]
        facts["source_url"] = url
        facts["checked_at"] = CHECKED
        facts["house"] = "HDFC" if "/hdfc-" in url else "Groww"
        facts["identity"] = str(f["isin"]) + ":Direct:Growth"
        facts["quarantined_metadata"] = []
        category_info = f.get("category_info") or {}
        if category_info.get("sub_type") and category_info["sub_type"] != f.get("sub_category"):
            facts["quarantined_metadata"].append("category_info disagrees with scheme sub_category")
        facts["quarantined_metadata"].append("nfo_risk is not accepted as the current riskometer")
        source.update(title=f.get("scheme_name"), extraction_status="structured_facts_extracted",
                      source_effective_date=f.get("nav_date"), identity=facts["identity"])
        source["model_excluded_fields"] = ["returns", "peerComparison", "rankings", "tax_impact",
                                           "category_info", "nfo_risk", "manager/contact metadata"]
        return source, facts

    records = []
    for house, urls in [("HDFC", ordered_hdfc[:18]), ("Groww", ordered_groww[:20])]:
        seen = set()
        with futures.ThreadPoolExecutor(max_workers=6) as pool:
            for source, facts in pool.map(extract, urls):
                SOURCES.append(source)
                if facts and facts["identity"] not in seen and len(seen) < 15:
                    facts["selected"] = True
                    seen.add(facts["identity"])
                    records.append(facts)
        print(json.dumps({"stage": "funds", "house": house, "selected": len(seen)}), flush=True)
    # Fetch each selected Groww scheme from its AMC site as corroboration.
    def amc(record: dict) -> tuple[dict, dict]:
        slug = record["source_url"].rsplit("/", 1)[-1]
        url = "https://www.growwmf.in/mutual-funds/" + slug
        source, body = fetch(url)
        source.update(kind="amc_fund_snapshot", authority="Groww AMC", role="facts")
        _, props = page(body)
        f = props.get("mfData", {})
        allowed = ["isin", "schemeCode", "fundName", "plan", "nav", "navDate", "category",
                   "subCategory", "minSipAmount", "minLumpsumAmount", "exitLoadDesc",
                   "expenseRatio", "risk", "lockInPeriod"]
        fields = {k: f.get(k) for k in allowed}
        ok = bool(f) and f.get("isin") == record["isin"]
        source.update(extraction_status="identity_matched" if ok else "missing_or_identity_mismatch",
                      title=f.get("fundName"), source_effective_date=f.get("navDate"))
        result = {"source_id": source["source_id"], "url": url, "identity_matches": ok, "facts": fields}
        return source, result
    with futures.ThreadPoolExecutor(max_workers=6) as pool:
        for record, (source, result) in zip([r for r in records if r["house"] == "Groww"],
                                           pool.map(amc, [r for r in records if r["house"] == "Groww"])):
            SOURCES.append(source)
            record["amc_corroboration"] = result
    source, _ = fetch("https://www.hdfcfund.com/")
    source.update(kind="amc_directory", authority="HDFC AMC", role="discovery")
    SOURCES.append(source)
    save("funds.json", records)
    return records


def amfi(records: list[dict]) -> None:
    url = "https://portal.amfiindia.com/spages/NAVAll.txt"
    source, body = fetch(url)
    source.update(kind="nav_feed", authority="AMFI", role="facts")
    text = body.decode("utf-8-sig", "replace")
    reader = csv.reader(io.StringIO(text), delimiter=";")
    header = next(reader, [])
    rows = []
    for row in reader:
        if row and row[0].strip().isdigit() and len(row) == len(header):
            rows.append(dict(zip(header, row)))
    source.update(extraction_status="parsed" if rows else "empty", header=header, scheme_rows=len(rows))
    SOURCES.append(source)
    code_name = next((k for k in header if "scheme code" in k.lower()), "Scheme Code")
    by_code = {r[code_name]: r for r in rows}
    matches = []
    for f in records:
        row = by_code.get(str(f["direct_scheme_code"]))
        matches.append({"scheme_name": f["scheme_name"], "isin": f["isin"],
                        "source_id": source["source_id"], "matched_by_code": bool(row), "amfi_record": row,
                        "isin_in_record": bool(row) and any(f["isin"] in str(v) for v in row.values()),
                        "groww_nav": f["nav"], "groww_nav_date": f["nav_date"]})
    save("amfi-matches.json", {"header": header, "total_feed_rows": len(rows), "matches": matches})
    print(json.dumps({"stage": "amfi", "matched": sum(x["matched_by_code"] for x in matches),
                      "isin_confirmed": sum(x["isin_in_record"] for x in matches)}), flush=True)


def help_articles() -> list[dict]:
    paths = [("my-account", "ma-kyc"), ("my-account", "ma-bank-accounts"), ("my-account", "ma-others"),
             ("payments", "withdrawal"), ("payments", "payments-charges"), ("payments", "deposit"),
             ("payments", "mandates-autopay"), ("mutual-funds", "mf-sip"),
             ("mutual-funds", "mf-dashboard"), ("mutual-funds", "mf-autopay"), ("mutual-funds", "mf-others")]
    candidates = []

    def category(path):
        super_slug, slug = path
        url = f"https://groww.in/help/{super_slug}/{slug}"
        source, body = fetch(url)
        source.update(kind="help_category", authority="Groww official platform", role="discovery")
        _, props = page(body)
        questions = [q for rows in props.get("questionData", {}).values() for q in rows]
        source.update(extraction_status="question_index", question_count=len(questions))
        return source, [{"url": url + "/" + q["questionId"], "title": q.get("questionTitle", {}).get("EN"),
                         "topic": slug, "active": q.get("active")} for q in questions if q.get("questionId")]

    with futures.ThreadPoolExecutor(max_workers=6) as pool:
        for source, items in pool.map(category, paths):
            SOURCES.append(source)
            candidates.extend(items)
    save("help-candidates.json", candidates)
    # Preserve topical breadth rather than taking the first category's entire list.
    chosen = []
    for _, topic in paths:
        items = [q for q in candidates if q["topic"] == topic and q["active"]]
        items.sort(key=lambda q: (not bool(re.search(r"kyc|charges|cancel|failed|pending|reverify|redeem|statement|time|bank", q["title"] or "", re.I)), q["title"] or ""))
        chosen.extend(items[:6])

    def article(item):
        source, body = fetch(item["url"])
        source.update(kind="help_article", authority="Groww official platform", role="facts", title=item["title"])
        _, props = page(body)
        details = next((x for x in props.get("initialLandingData", []) if isinstance(x, dict) and "answerHtml" in x), {})
        answer = details.get("answerHtml") or details.get("answerText") or ""
        text = clean(answer)
        source.update(extraction_status="answer_extracted" if text else "answer_unavailable",
                      source_effective_date=details.get("createdOn"), text_characters=len(text))
        record = {"source_id": source["source_id"], "url": item["url"], "topic": item["topic"],
                  "title": details.get("questionTitle") or item["title"], "text": text,
                  "last_checked": CHECKED, "publisher_date": details.get("createdOn"),
                  "language": details.get("language"), "active": details.get("active"),
                  "learning_video_url": details.get("videoUrl")}
        return source, record

    results = []
    with futures.ThreadPoolExecutor(max_workers=6) as pool:
        for source, record in pool.map(article, chosen):
            SOURCES.append(source)
            if record["text"]:
                results.append(record)
    save("help-articles.json", results)
    print(json.dumps({"stage": "help", "discovered": len(candidates), "extracted": len(results),
                      "topics": dict(Counter(x["topic"] for x in results))}), flush=True)
    return results


def reference_sources() -> None:
    urls = [
        ("https://www.amfiindia.com/", "AMFI", "education_index"),
        ("https://www.mutualfundssahihai.com/en", "AMFI investor education", "education_index"),
        ("https://investor.sebi.gov.in/", "SEBI", "education_index"),
        ("https://investor.sebi.gov.in/secure_ur_inv_account.html", "SEBI", "security_education"),
        ("https://investor.sebi.gov.in/Investor-support.html", "SEBI", "support_education"),
        ("https://www.kaggle.com/api/v1/datasets/list?search=groww%20reviews&page=1", "Kaggle dataset authors", "research_only"),
        ("https://huggingface.co/api/datasets?search=groww&limit=10", "Hugging Face dataset authors", "research_only"),
        ("https://www.reddit.com/search.json?q=groww&sort=new&limit=10", "Community", "research_only"),
        ("https://api.stackexchange.com/2.3/search?order=desc&sort=relevance&intitle=groww&site=stackoverflow", "Community", "research_only"),
    ]

    def probe(item):
        url, authority, kind = item
        source, body = fetch(url)
        source.update(kind=kind, authority=authority, role="discovery" if "education" in kind else "research_only")
        record = {"source_id": source["source_id"], "url": url}
        if not body:
            return source, record
        if "kaggle.com" in url or "huggingface.co" in url or "stackexchange.com" in url:
            try:
                data = json.loads(body)
                items = data if isinstance(data, list) else data.get("items", [])
                allowed = ["ref", "title", "lastUpdated", "licenseName", "totalBytes", "id", "lastModified", "private", "downloads", "link", "creation_date"]
                record["datasets"] = [{k: x.get(k) for k in allowed if k in x} for x in items[:10]]
                source["extraction_status"] = "metadata_only"
            except (ValueError, AttributeError):
                source["extraction_status"] = "not_json"
        elif "reddit.com" in url:
            # Do not retain community authors, comments, identifiers, or raw bodies.
            source["extraction_status"] = "access_probe_only"
        else:
            soup, _ = page(body)
            source["title"] = soup.title.get_text(" ", strip=True) if soup.title else authority
            main = soup.find("main") or soup.find("article") or soup.find("body")
            if main:
                for unwanted in main.select("script,style,nav,header,footer"):
                    unwanted.decompose()
                text = clean(str(main))
            else:
                text = ""
            record["text"] = text[:30000]
            record["links"] = list(dict.fromkeys(urllib.parse.urljoin(url, a["href"]) for a in soup.select("a[href]")
                                                  if any(w in a["href"].lower() for w in ["kyc", "mutual", "expense", "exit", "faq", ".pdf", "investor"])))[:60]
            source.update(extraction_status="text_extracted", text_characters=len(text))
        return source, record
    records = []
    with futures.ThreadPoolExecutor(max_workers=6) as pool:
        for source, record in pool.map(probe, urls):
            SOURCES.append(source)
            records.append(record)
    save("reference-probes.json", records)


def videos() -> None:
    channel = "UCbWW7i7KnwQfqp6HFg1diFw"
    url = f"https://www.youtube.com/channel/{channel}/videos"
    source, body = fetch(url)
    source.update(kind="learning_channel", authority="Mutual Funds with Groww", role="learning_only")
    text = body.decode("utf-8", "replace")
    data = None
    for marker in ["var ytInitialData = ", 'window["ytInitialData"] = ', "ytInitialData = "]:
        start = text.find(marker)
        if start >= 0:
            try:
                data = json.JSONDecoder().raw_decode(text[start + len(marker):])[0]
                break
            except ValueError:
                pass

    def walk(value):
        if isinstance(value, dict):
            yield value
            for child in value.values():
                yield from walk(child)
        elif isinstance(value, list):
            for child in value:
                yield from walk(child)
    items = {}
    channel_title = None
    for obj in walk(data):
        metadata = obj.get("channelMetadataRenderer")
        if metadata:
            channel_title = metadata.get("title")
        renderer = obj.get("videoRenderer")
        if renderer:
            video_id = renderer.get("videoId")
            title = "".join(x.get("text", "") for x in renderer.get("title", {}).get("runs", []))
        else:
            renderer = obj.get("lockupViewModel")
            if not renderer:
                continue
            video_id = renderer.get("contentId")
            title = renderer.get("metadata", {}).get("lockupMetadataViewModel", {}).get("title", {}).get("content", "")
        if video_id and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            items[video_id] = {"title": title, "url": "https://www.youtube.com/watch?v=" + video_id,
                               "channel_id": channel, "use": "learning_only",
                               "candidate": bool(re.search(r"sip|expense|exit load|kyc|mutual fund.*basics|redemption", title, re.I))
                               and not bool(re.search(r"best|top \d|return|buy|which fund", title, re.I))}
    source.update(extraction_status="channel_metadata", title=channel_title, listed_videos=len(items))
    SOURCES.append(source)
    save("video-candidates.json", {"channel": channel_title, "source_url": url, "items": list(items.values())})
    print(json.dumps({"stage": "videos", "listed": len(items), "learning_candidates": sum(x["candidate"] for x in items.values())}), flush=True)


def main():
    if (OUT / "source-manifest.json").exists():
        raise SystemExit("Research snapshot already exists; preserve it before starting another collection.")
    records = funds()
    amfi(records)
    help_articles()
    reference_sources()
    videos()
    unique = {s["url"]: s for s in SOURCES}
    save("source-manifest.json", {"checked_at": CHECKED, "collector": "research_data.py",
                                 "raw_responses_saved": False, "sources": list(unique.values())})
    print(json.dumps({"stage": "complete", "sources": len(unique), "funds": len(records),
                      "failures": sum(s["status"] != "fetched" for s in unique.values())}), flush=True)


if __name__ == "__main__":
    main()
