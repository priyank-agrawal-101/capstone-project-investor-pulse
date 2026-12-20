"""P1.1 official acquisition in value order; never imports or admits evidence."""
from __future__ import annotations

import argparse
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
from pypdf import PdfReader

import research_data as rd
from research_acquisition import Acquisition, catalog, write
from research_review import xlsx_rows

ROOT = rd.ROOT


def read(path):
    return json.loads(Path(path).read_text())


def base(source):
    return {k: source.get(k) for k in ("source_id", "url", "kind", "authority", "role", "snapshot_path", "checked_at", "scheme_ids", "discovered_from")}


def inspect(source, body):
    if not body:
        source["extraction_status"] = "unavailable"
        return source, None
    record = base(source)
    try:
        if source["kind"] == "nav_feed":
            reader = csv.reader(io.StringIO(body.decode("utf-8-sig")), delimiter=";")
            headers = next(reader)
            rows = [dict(zip(headers, row)) for row in reader if row and row[0].strip().isdigit() and len(row) == len(headers)]
            wanted = {f["direct_scheme_code"]: f for f in read(ROOT / "data/research/funds.json")}
            selected = [r for r in rows if r.get("Scheme Code") in wanted]
            record.update(headers=headers, rows=selected, full_feed_rows=len(rows), source_effective_date="per record")
            source["extraction_status"] = "scoped_nav_rows" if len(selected) == 30 else "partial_nav_rows"
            return source, record
        if source["kind"] == "expense_disclosure":
            rows = xlsx_rows(body) if body.startswith(b"PK") else []
            has_basis = rows and any("Base Expense Ratio (BER)" in k for k in rows[0]) and any("Total TER" in k for k in rows[0])
            record.update(rows=rows, citation_url="https://www.amfiindia.com/ter-of-mf-schemes",
                          matching_contract="unique NSDL/name/Direct Plan/date group; no invented ISIN key", scope_review="pending per-fund/date join")
            source.update(extraction_status="expense_rows_extracted" if rows and has_basis else "unverified_expense_format",
                          citation_url=record["citation_url"])
            return source, record if rows and has_basis else None
        if source["kind"] in {"scheme_document", "official_pdf", "scheme_addendum"}:
            if not body.startswith(b"%PDF"):
                source["extraction_status"] = "not_pdf"
                return source, None
            pdf = PdfReader(io.BytesIO(body))
            pages = []
            pattern = r"exit\s*load|lock.?in|minimum.*(?:investment|application|amount)|\bBER\b|\bTER\b|expense ratio|\bISIN\b|\bKYC\b|consolidated account|security|SCORES"
            for index, page in enumerate(pdf.pages[:180]):
                text = page.extract_text() or ""
                if index < 2 or re.search(pattern, text, re.I):
                    # Whole selected page retained; no arbitrary cut across conditions/footnotes.
                    pages.append({"pdf_page": index + 1, "text": text})
            date_candidates = []
            for page in pages[:4]:
                for match in re.finditer(r"(?:dated|as\s+(?:on|of)|date\s*:)\s*[^\n]{0,80}", page["text"], re.I):
                    date_candidates.append({"pdf_page": page["pdf_page"], "context": match.group()})
            record.update(title=source.get("title"), pages=pages, page_count=len(pdf.pages), publisher_date=None,
                          document_date_candidates=date_candidates, scan_limit=180,
                          complete_scan=len(pdf.pages) <= 180, scope_review="pending scheme/plan/conditions/document-currency review")
            source["extraction_status"] = "pdf_selected_pages" if any(p["text"].strip() for p in pages) else "ocr_required"
            return source, record
        soup, props = rd.page(body)
        canonical = soup.find("link", rel="canonical")
        record["canonical_url"] = canonical.get("href") if canonical else source.get("resolved_url", source["url"])
        source["canonical_url"] = record["canonical_url"]
        title = soup.title.get_text(" ", strip=True) if soup.title else ""
        if re.search(r"access denied|request rejected|captcha|just a moment|verify you are human|\b(?:404|500)\b|not found|server error", title, re.I):
            source["extraction_status"] = "blocked_shell"
            return source, None
        if source["kind"] in ("fund_snapshot", "amc_fund_snapshot"):
            primary = source["kind"] == "amc_fund_snapshot"
            fields = props.get("mfData" if primary else "mfServerSideData", {})
            scheme = next(f for f in read(ROOT / "data/research/funds.json") if f["search_id"] == source["scheme_ids"][0])
            code = fields.get("schemeCode" if primary else "direct_scheme_code")
            matched = bool(fields) and fields.get("isin") == scheme["isin"] and str(code) == scheme["direct_scheme_code"]
            if not primary:
                matched = matched and fields.get("plan_type") == "Direct" and fields.get("scheme_type") == "Growth"
            record.update(title=fields.get("fundName" if primary else "scheme_name"), identity_match=matched,
                          expected_isin=scheme["isin"], expected_scheme_code=scheme["direct_scheme_code"],
                          plan_identity="AMFI-linked code/ISIN; AMC plan label retained" if primary else "explicit Direct Growth",
                          fields={k: fields.get(k) for k in (["isin", "schemeCode", "fundName", "plan", "nav", "navDate", "minSipAmount", "minLumpsumAmount", "exitLoadDesc", "expenseRatio", "lockInPeriod"] if primary else rd.FIELDS)},
                          source_effective_date=fields.get("navDate" if primary else "nav_date"),
                          expense_history=fields.get("historic_fund_expense", []) if not primary else [],
                          exclusions=["returns/rankings/peer comparisons", "category_info/tax helper", "historical nfo_risk", "manager/contact metadata"])
            source.update(title=record["title"], source_effective_date=record["source_effective_date"],
                          extraction_status="identity_matched_fields" if matched else "identity_unresolved")
            return source, record if matched else None
        details = next((x for x in props.get("initialLandingData", []) if isinstance(x, dict) and ("answerHtml" in x or "answerText" in x)), {})
        if source["kind"] == "help_article":
            text = rd.clean(details.get("answerHtml") or details.get("answerText") or "")
            record.update(title=details.get("questionTitle") or source.get("title"), text=text,
                          publisher_date=details.get("createdOn"), active=details.get("active"),
                          scope_review="general procedure candidate; no diagnosis, trading/transaction execution or credential collection")
            source.update(title=record["title"], source_effective_date=record["publisher_date"],
                          extraction_status="answer_extracted" if text else "answer_unavailable")
            return source, record if text else None
        main = soup.find("article") or soup.find("main") or soup.find("body")
        if main:
            for element in main.select("script,style,nav,header,footer"):
                element.decompose()
        text = rd.clean(str(main)) if main else ""
        if props.get("pageData", {}).get("content"):
            content = BeautifulSoup(props["pageData"]["content"], "html.parser")
            text = "\n".join(rd.clean(str(p)) for p in content.find_all("p") if rd.clean(str(p)).startswith(("If you've checked", "An expense ratio is", "TER =", "You don't pay BER separately", "No separate deduction comes")))
        record.update(title=title, text=text, publisher_date=None, scope_review="pending passage applicability and currency")
        source.update(title=title, extraction_status="text_candidate" if text else "empty_shell")
        return source, record if text else None
    except Exception as error:
        source.update(extraction_status="parser_failed", error_type=type(error).__name__)
        return source, None


def document_files(node, path=""):
    for item in node.get("files", []):
        yield path, item
    for folder in node.get("folders", []):
        yield from document_files(folder, path + "/" + folder["name"])


def normalized_name(text):
    text = text.lower().replace("aggressive", "aggresive").replace("smallcap", "small cap").replace("largecap", "large cap").replace("smallcap250", "small cap 250")
    text = re.sub(r"([a-z])([0-9])", r"\1 \2", text)
    return " ".join(w for w in re.findall(r"[a-z0-9]+", text) if w not in {"kim", "sid", "pdf", "direct", "growth", "plan", "fund", "fundx"})


def core_items(catalog_path=None):
    funds = read(ROOT / "data/research/funds.json")
    records = read(catalog_path or ROOT / "data/acquisition/p1-20261220-catalogs/records.json")
    primary = next(r for r in records if r["url"] == "https://www.growwmf.in/")
    allfunds = [item for rows in primary["props"]["fundCategoryMap"].values() for item in rows]
    result = [{"url": f["source_url"], "kind": "fund_snapshot", "authority": "Groww official platform", "role": "facts", "scheme_ids": [f["search_id"]], "discovered_from": "data/research/funds.json"} for f in funds]
    for fund in funds:
        if fund["house"] != "Groww":
            continue
        matched = [p for p in allfunds if p.get("isin") == fund["isin"]]
        if len(matched) == 1:
            result.append({"url": "https://www.growwmf.in/mutual-funds/" + matched[0]["searchId"], "kind": "amc_fund_snapshot", "authority": "Groww AMC", "role": "facts", "scheme_ids": [fund["search_id"]], "discovered_from": primary["snapshot_path"] if "snapshot_path" in primary else "data/acquisition/p1-20261220-catalogs/records.json"})
    result.append({"url": "https://portal.amfiindia.com/spages/NAVAll.txt", "kind": "nav_feed", "authority": "AMFI", "role": "facts", "discovered_from": "data/source-manifest.json"})
    for source in read(ROOT / "data/research/fund-expenses.json")["sources"]:
        result.append({"url": source["url"], "kind": "expense_disclosure", "authority": "AMFI", "role": "facts", "discovered_from": "data/research/fund-expenses.json"})
    return result


def document_items(catalog_path=None):
    funds = [f for f in read(ROOT / "data/research/funds.json") if f["house"] == "Groww"]
    records = read(catalog_path or ROOT / "data/acquisition/p1-20261220-document-catalogs/records.json")
    download = next(r for r in records if r["url"] == "https://www.growwmf.in/downloads")
    files = list(document_files(download["props"]["filesData"]))
    result, missing = [], []
    for fund in funds:
        name = normalized_name(fund["scheme_name"])
        for kind, prefix in (("KIM", "/KIM/"), ("SID", "/SID/")):
            matches = [(path, item) for path, item in files if path.startswith(prefix) and normalized_name(item["name"]) == name]
            if len(matches) == 1:
                path, item = matches[0]
                result.append({"url": item["publicUrl"], "kind": "scheme_document", "authority": "Groww AMC", "role": "facts", "document_type": kind,
                    "title": item["name"], "scheme_ids": [fund["search_id"]], "catalog_path": path, "discovered_from": download["url"], "catalog_metadata": item.get("metadata")})
            else:
                missing.append({"scheme_id": fund["search_id"], "document_type": kind, "matches": len(matches), "gap": "No unique exact normalized catalog name; do not guess document URL"})
    for path, item in files:
        if path == "/Addendum/2026 - 2027" and re.search(r"exit load|voluntary lock|regulatory changes.*arbitrage|change in BER|suspension.*Liquid", item["name"], re.I):
            result.append({"url": item["publicUrl"], "kind": "scheme_addendum", "authority": "Groww AMC", "role": "facts", "title": item["name"],
                           "scheme_ids": [f["search_id"] for f in funds], "scope_review": "applicable scheme subset must be resolved from document", "catalog_path": path, "discovered_from": download["url"]})
    return result, missing


def support_items():
    prior = {r["url"].rsplit("/", 1)[-1] for r in read(ROOT / "data/research/help-articles-final.json") if r["release1_eligible"]}
    candidates = read(ROOT / "data/research/help-candidates.json")
    selected = []
    pattern = r"\bKYC\b|documents|PAN card|\bSIP\b|AutoPay|mandate|mutual fund|consolidated|statement|\blogin\b|password|redeem"
    excluded = r"disabilities|intraday|stock|demat|trading|profit.loss|Paytm|depositor|IPFT"
    for item in candidates:
        if item.get("active") and item["url"].rsplit("/", 1)[-1] not in prior and re.search(pattern, item.get("title") or "", re.I) and not re.search(excluded, item.get("title") or "", re.I):
            selected.append({"url": item["url"], "kind": "help_article", "authority": "Groww official platform", "role": "facts", "title": item["title"], "topic": item["topic"], "discovered_from": "data/research/help-candidates.json"})
    chosen = {}
    for topic in ("ma-kyc", "ma-bank-accounts", "mf-sip", "mf-dashboard", "mf-autopay", "mf-others", "ma-others"):
        for item in [x for x in selected if x["topic"] == topic][:5]:
            chosen.setdefault(item["url"].rsplit("/", 1)[-1], item)
    return list(chosen.values())


def education_items():
    sources = read(ROOT / "data/source-manifest.json")["source_records"]
    kinds = {"official_ber_update", "official_expense_definition", "security_education", "official_grievance_education", "official_category_definitions"}
    result = [{"url": s["url"], "kind": "official_pdf" if s["url"].endswith(".pdf") else "official_education", "authority": s["authority"], "role": "facts", "title": s.get("title"), "discovered_from": "data/source-manifest.json"} for s in sources if s["kind"] in kinds]
    for r in read(ROOT / "data/research/official-education.json"):
        if "consolidated_account" in r["url"]:
            result.append({"url": r["url"], "kind": "official_education", "authority": "SEBI", "role": "facts", "discovered_from": "data/research/official-education.json"})
    for r in read(ROOT / "data/research/kyc-pdf-evidence.json")["records"]:
        if "SEBI-FAQs" in r["url"]:
            result.append({"url": r["url"], "kind": "official_pdf", "authority": "AMFI-hosted SEBI FAQ", "role": "facts", "discovered_from": "data/research/kyc-pdf-evidence.json"})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-name", required=True)
    parser.add_argument("--stage", choices=("catalogs", "document-catalogs", "core", "documents", "support", "education", "validate"), required=True)
    parser.add_argument("--catalog-batch", help="Existing immutable catalog batch for core/documents")
    parser.add_argument("--source-batch", help="Existing batch to reprocess locally for validate")
    args = parser.parse_args()
    for name in (args.catalog_batch, args.source_batch):
        if name and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", name):
            parser.error("Use a simple existing batch name")
    catalog_path = ROOT / "data/acquisition" / args.catalog_batch / "records.json" if args.catalog_batch else None
    if args.stage == "validate" and not args.source_batch:
        parser.error("validate requires --source-batch; it makes no network request")
    run = Acquisition(ROOT, args.output_name)
    if args.stage == "validate":
        for source in read(ROOT / "data/acquisition" / args.source_batch / "sources.json"):
            if source.get("snapshot_path") and source["kind"] in {"scheme_document", "scheme_addendum", "official_pdf", "expense_disclosure", "official_scheme_catalog", "official_support"}:
                run.reprocess(source, catalog if source.get("content_type", "").startswith("text/csv") else inspect)
        run.finish()
        return
    if args.stage == "core":
        items = core_items(catalog_path)
    elif args.stage == "documents":
        items, missing = document_items(catalog_path)
        write(run.path / "catalog-gaps.json", missing)
    elif args.stage == "support":
        items = support_items()
    elif args.stage == "catalogs":
        items = [{"url": url, "kind": "official_catalog", "authority": authority, "role": "discovery", "discovered_from": "data/source-manifest.json"}
                 for url, authority in (("https://www.amfiindia.com/", "AMFI"), ("https://www.growwmf.in/", "Groww AMC"),
                                        ("https://groww.in/help/mutual-funds", "Groww"), ("https://groww.in/help/my-account/ma-kyc", "Groww"))]
    elif args.stage == "document-catalogs":
        items = [{"url": url, "kind": "official_scheme_catalog" if "DownloadSchemeData" in url else "official_document_catalog", "authority": authority, "role": "discovery", "discovered_from": "data/source-manifest.json"}
                 for url, authority in (("https://www.growwmf.in/downloads", "Groww AMC"), ("https://www.amfiindia.com/distributor-quick-access/downloads", "AMFI"),
                                        ("https://portal.amfiindia.com/DownloadSchemeData_Po.aspx?mf=0", "AMFI"))]
    else:
        items = education_items()
    write(run.path / "request-plan.json", items)
    run.batch(items, catalog if args.stage in {"catalogs", "document-catalogs"} else inspect)
    run.finish()


if __name__ == "__main__":
    main()
