"""Verify the material Claude-review findings; retain the original evidence.

Public reads only. Save selected fund expense rows and safe research metadata.
The deployment seed remains private and unapproved.
"""
from __future__ import annotations

import concurrent.futures as futures
import csv
import datetime as dt
import hashlib
import io
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from decimal import Decimal
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from pypdf import PdfReader

import research_data as rd


def normalise(name):
    name = re.sub(r"\bdirect(?:\s+plan)?\s+growth\b", "", name.lower())
    return " ".join(re.findall(r"[a-z0-9]+", name.replace("&", " and ")))


def xlsx_rows(body):
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        if archive.getinfo("xl/worksheets/sheet1.xml").file_size > 20_000_000:
            raise ValueError("sheet_size_limit")
        root = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    rows = []
    for row in root.findall(".//s:sheetData/s:row", ns):
        values = {}
        for cell in row.findall("s:c", ns):
            column = re.sub(r"\d", "", cell.attrib["r"])
            values[column] = cell.findtext("s:v", default="", namespaces=ns)
            if cell.get("t") == "inlineStr":
                values[column] = "".join(cell.itertext())
        rows.append(values)
    headers = rows[0]
    return [{headers[col]: value for col, value in row.items()} for row in rows[1:]]


def expense_data():
    funds = json.loads((rd.OUT / "funds.json").read_text())
    nav_names = {x["isin"]: x["amfi_record"]["Scheme Name"] for x in json.loads((rd.OUT / "amfi-matches.json").read_text())["matches"]}
    sources = []
    rows = []
    for house, identifier in [("HDFC", "9"), ("Groww", "63")]:
        query = urllib.parse.urlencode({"MF_ID": identifier, "Month": "12-2026", "strCat": "-1", "strType": "-1", "excel": "true"})
        source, body = rd.fetch("https://www.amfiindia.com/api/populate-te-rdata-revised?" + query)
        source.update(kind="expense_disclosure", authority="AMFI", role="facts", citation_url="https://www.amfiindia.com/ter-of-mf-schemes")
        extracted = xlsx_rows(body) if body.startswith(b"PK") else []
        source.update(extraction_status="expense_rows_extracted" if extracted else "unavailable", row_count=len(extracted))
        sources.append(source)
        rows.extend({**row, "house": house, "source_id": source["source_id"]} for row in extracted)
    results = []
    for fund in funds:
        names = {normalise(fund["scheme_name"]), normalise(nav_names[fund["isin"]])}
        amc = fund.get("amc_corroboration", {})
        if amc.get("identity_matches") and amc["facts"].get("fundName"):
            names.add(normalise(amc["facts"]["fundName"]))
        matches = [r for r in rows if r["house"] == fund["house"] and normalise(r.get("Scheme Name", "")) in names]
        codes = {r.get("NSDL Scheme Code") for r in matches}
        target_date = fund["expense_effective_date"][:10]
        exact = []
        for row in matches:
            value = row.get("TER Date", "")
            day = (dt.datetime(1899, 12, 30) + dt.timedelta(days=float(value))).date().isoformat() if value else None
            if day == target_date:
                exact.append(row)
        chosen = exact[0] if len(codes) == 1 and len(exact) == 1 else None
        base_key = "Direct Plan - Base Expense Ratio (BER) (%)"
        total_key = "Direct Plan - Total TER (%)"
        base_matches = bool(chosen) and Decimal(chosen[base_key]) == Decimal(fund["base_expense_ratio"])
        total_matches = bool(chosen) and Decimal(chosen[total_key]) == Decimal(fund["expense_ratio"])
        results.append({"identity": fund["identity"], "scheme_name": fund["scheme_name"], "isin": fund["isin"],
                        "match_method": "AMFI NAV scheme name / captured scheme name plus AMC, unique NSDL group, Direct Plan, same expense date",
                        "direct_isin_key_in_expense_export": False, "expense_date": target_date,
                        "amfi_nsdl_scheme_code": chosen.get("NSDL Scheme Code") if chosen else None,
                        "amfi_source_id": chosen.get("source_id") if chosen else None,
                        "amfi_citation_url": "https://www.amfiindia.com/ter-of-mf-schemes",
                        "captured_platform": {"expense_ratio": fund["expense_ratio"], "base_expense_ratio": fund["base_expense_ratio"]},
                        "ber_percent": chosen.get(base_key) if chosen else None, "ter_percent": chosen.get(total_key) if chosen else None,
                        "ber_matches_platform_base": base_matches, "ter_matches_platform_expense": total_matches,
                        "expense_basis_verified": base_matches and total_matches,
                        "matching_candidate_names": sorted({r.get("Scheme Name") for r in matches})})
    rd.save("fund-expenses.json", {"sources": sources, "records": results})
    print(json.dumps({"expense_records": len(results), "basis_verified": sum(r["expense_basis_verified"] for r in results),
                      "unresolved": [r["scheme_name"] for r in results if not r["expense_basis_verified"]]}), flush=True)
    return sources


def source(item):
    url, kind = item
    result, body = rd.fetch(url)
    result.update(kind=kind, authority="SEBI" if "sebi.gov.in" in url else "AMFI" if "amfiindia.com" in url else "Groww", role="facts")
    record = {"source_id": result["source_id"], "url": url, "checked_at": rd.CHECKED}
    if not body:
        result["role"] = "discovery"
        return result, record
    if body.startswith(b"%PDF"):
        reader = PdfReader(io.BytesIO(body))
        record["pages"] = [{"pdf_page": i + 1, "text": rd.clean(p.extract_text() or "")} for i, p in enumerate(reader.pages[:35])]
        result.update(extraction_status="pdf_text_extracted", page_count=len(reader.pages), title="SEBI scheme categorization circular")
        return result, record
    soup, props = rd.page(body)
    detail = next((x for x in props.get("initialLandingData", []) if isinstance(x, dict) and "answerHtml" in x), {})
    update = props.get("pageData", {})
    if detail:
        record.update(title=detail.get("questionTitle"), text=rd.clean(detail.get("answerHtml") or detail.get("answerText") or ""),
                      publisher_date=detail.get("createdOn"), language=detail.get("language"), active=detail.get("active"), topic="mutual-fund-charges")
    elif update:
        # Exclude illustrative fund comparisons and investment-selection copy.
        content = BeautifulSoup(update.get("content", ""), "html.parser")
        paragraphs = [rd.clean(str(p)) for p in content.find_all("p")]
        selected = [p for p in paragraphs if p.startswith(("If you've checked", "An expense ratio is", "TER =", "You don't pay BER separately", "No separate deduction comes"))]
        record.update(title=update.get("title"), text="\n".join(selected), publisher_date=update.get("publishedAt") or update.get("date"))
    else:
        title = soup.find("h1") or soup.title
        main = soup.find("article") or soup.find("main") or soup.find("body")
        for element in main.select("script,style,nav,header,footer") if main else []:
            element.decompose()
        record.update(title=title.get_text(" ", strip=True) if title else url, text=rd.clean(str(main)) if main else "")
        if "ter-of-mf-schemes" in url:
            record["text"] = "\n".join(p for p in record["text"].split(". ") if "XX%" not in p)
    result.update(title=record.get("title"), extraction_status="text_extracted" if record.get("text") else "empty", source_effective_date=record.get("publisher_date"))
    return result, record


def review_metrics():
    manifest = json.loads((rd.OUT / "review-manifest.json").read_text())
    reviews = [json.loads(line) for line in (rd.OUT / "google_play-reviews.jsonl").read_text().splitlines()]
    week = manifest["reporting_week"]
    selected = [r for r in reviews if week["start"] <= dt.datetime.fromisoformat(r["date"]).astimezone(ZoneInfo("Asia/Kolkata")).date().isoformat() < week["end_exclusive"]]
    word_count = lambda r: len(r["text"].split())
    stats = {"week": week, "reviews": len(selected), "under_four_words": sum(word_count(r) < 4 for r in selected),
             "at_least_four_words": sum(word_count(r) >= 4 for r in selected), "at_least_ten_words": sum(word_count(r) >= 10 for r in selected),
             "low_rating_detailed": sum(r["rating"] <= 3 and word_count(r) >= 10 for r in selected),
             "explicit_ber_or_ter_mentions": sum(bool(re.search(r"\b(?:ber|ter)\b|expense\s+ratio", r["text"], re.I)) for r in selected),
             "charge_keyword_mentions": sum(bool(re.search(r"charg|fee|brokerage", r["text"], re.I)) for r in selected),
             "counts_are_keyword_diagnostics_not_theme_labels": True}
    context_start = (dt.date.fromisoformat(week["start"]) - dt.timedelta(days=21)).isoformat()
    context = [r for r in reviews if context_start <= dt.datetime.fromisoformat(r["date"]).astimezone(ZoneInfo("Asia/Kolkata")).date().isoformat() < week["end_exclusive"]]
    stats["four_week_context"] = {"start": context_start, "end_exclusive": week["end_exclusive"],
                                  "includes_headline_week": True, "reviews": len(context)}
    rd.save("weekly-evidence-audit.json", stats)
    private = rd.ROOT / "data/private/seed-candidate"
    private.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = private / "reviews-2026-12-07.csv"
    fields = ["review_ref", "store", "date", "rating", "text", "redacted", "quarantined", "verbatim_quote_eligible"]
    with target.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(selected)
    rd.save("seed-candidate-manifest.json", {"status": "private candidate; privacy/context and reuse review pending", "week": week,
                                             "records": len(selected), "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                                             "source_url": manifest["sources"]["google_play"]["source_url"], "raw_identity_fields": False,
                                             "delivery_method": "authenticated reviewer import into persistent backend; not public frontend assets"})
    print(json.dumps(stats), flush=True)


def main():
    if (rd.OUT / "claude-review-followup.json").exists():
        raise SystemExit("Preserve the previous review research before starting another collection.")
    sources = expense_data()
    candidates = [
        ("https://www.amfiindia.com/ter-of-mf-schemes", "official_expense_definition"),
        ("https://amfiindia.com/investor-corner/knowledge-center/Expense-Ratio.html", "legacy_definition_probe"),
        ("https://groww.in/updates/groww-now-shows-base-expense-ratio-instead-of-total-expense-ratio", "official_ber_update"),
        ("https://groww.in/help/mutual-funds/order/what-is-exit-load--71", "help_article"),
        ("https://groww.in/help/mutual-funds/order/what-are-the-charges-applicable-for-redeeming--53", "help_article"),
        ("https://groww.in/help/mutual-funds/searchable/what-are-the-charges-for-mutual-fund-investments--93", "help_article"),
        ("https://investor.sebi.gov.in/sebi_scores.html", "official_grievance_education"),
        ("https://scores.sebi.gov.in/", "grievance_portal"),
        ("https://www.sebi.gov.in/legal/circulars/feb-2026/categorization-and-rationalization-of-mutual-fund-schemes_99983.html", "official_category_index"),
        ("https://www.sebi.gov.in/sebi_data/attachdocs/feb-2026/1772079826878.pdf", "official_category_definitions"),
        ("https://amfiindia.com/investor-corner/knowledge-center/SEBI-categorization-of-mutual-fund-schemes.html", "legacy_category_probe"),
    ]
    records = []
    with futures.ThreadPoolExecutor(max_workers=3) as pool:
        for metadata, record in pool.map(source, candidates):
            sources.append(metadata)
            if record.get("text") or record.get("pages"):
                records.append(record)
    rd.save("claude-review-followup.json", {"checked_at": rd.CHECKED, "sources": sources, "records": records})
    review_metrics()


if __name__ == "__main__":
    main()
