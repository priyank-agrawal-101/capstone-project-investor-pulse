"""Reconcile acquired candidates with P0 gaps and extend the source inventory."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re

from research_acquisition import write
from research_manifest import merge_acquisitions
from research_review import normalise

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text())


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def numbered_date(value):
    try:
        return (datetime(1899, 12, 30) + timedelta(days=float(value))).date().isoformat()
    except (TypeError, ValueError):
        return None


def expense_matches(funds, records, old_expenses):
    sources = [r for r in records if r.get("kind") == "expense_disclosure" and r.get("rows")]
    result = []
    for fund in funds:
        id = fund["search_id"]
        platform = next((r for r in records if r.get("kind") == "fund_snapshot" and id in r.get("scheme_ids", [])), None)
        previous = next(e for e in old_expenses if e["isin"] == fund["isin"])
        names = {normalise(fund["scheme_name"]), *(normalise(n) for n in previous["matching_candidate_names"])}
        wanted_mf = "9" if fund["house"] == "HDFC" else "63"
        candidates = [(source, row) for source in sources if f"MF_ID={wanted_mf}&" in source["url"] for row in source["rows"] if normalise(row.get("Scheme Name", "")) in names]
        groups = {row.get("NSDL Scheme Code") for _, row in candidates}
        date = (platform or {}).get("expense_history", [{}])[0].get("as_on_date", previous["expense_date"])[:10] if (platform or {}).get("expense_history") else previous["expense_date"]
        exact = [(s, row) for s, row in candidates if numbered_date(row.get("TER Date")) == date]
        selected = exact[0] if len(groups) == 1 and len(exact) == 1 else None
        verified = False
        values = {}
        if selected and platform:
            s, row = selected
            values = {"ber_percent": row.get("Direct Plan - Base Expense Ratio (BER) (%)"), "ter_percent": row.get("Direct Plan - Total TER (%)")}
            try:
                verified = Decimal(values["ber_percent"]) == Decimal(str(platform["fields"]["base_expense_ratio"])) and Decimal(values["ter_percent"]) == Decimal(str(platform["fields"]["expense_ratio"]))
            except (InvalidOperation, TypeError):
                pass
        result.append({"scheme_id": id, "isin": fund["isin"], "verified_candidate_pair": verified,
                       "expense_date": date, "group_count": len(groups), "same_date_rows": len(exact), **values,
                       "source_id": selected[0]["source_id"] if selected else None,
                       "nsdl_scheme_code": selected[1].get("NSDL Scheme Code") if selected else None,
                       "citation_url": "https://www.amfiindia.com/ter-of-mf-schemes", "join": "unique AMC/name/NSDL group/Direct Plan/date; no direct ISIN key", "admission": "pending"})
    return result


def coverage(funds, records, pairs):
    rows = []
    for fund in funds:
        id = fund["search_id"]
        platform = next((r for r in records if r.get("kind") == "fund_snapshot" and id in r.get("scheme_ids", [])), {})
        primary = next((r for r in records if r.get("kind") == "amc_fund_snapshot" and id in r.get("scheme_ids", [])), {})
        documents = [r for r in records if r.get("kind") == "scheme_document" and id in r.get("scheme_ids", [])]
        terms = {}
        for field, pattern in {"exit_load": r"exit\s*load", "lock_in": r"lock[\s-]*in", "minimums": r"minimum.*(?:investment|amount|application)"}.items():
            terms[field] = [{"source_id": doc["source_id"], "url": doc["url"], "pdf_page": page["pdf_page"], "snapshot_path": doc["snapshot_path"]}
                            for doc in documents for page in doc.get("pages", []) if re.search(pattern, page["text"], re.I)]
        pair = next(p for p in pairs if p["scheme_id"] == id)
        fields = platform.get("fields", {})
        rows.append({"scheme_id": id, "scheme": fund["scheme_name"], "amc": fund["house"], "isin": fund["isin"],
                     "direct_scheme_code": fund["direct_scheme_code"], "platform_identity": platform.get("identity_match", False),
                     "primary_amc_identity": primary.get("identity_match", False), "primary_amc_nav_date": primary.get("source_effective_date"),
                     "platform_nav_date": platform.get("source_effective_date"),
                     "documents": [{"source_id": d["source_id"], "url": d["url"], "title": d.get("title"), "page_count": d.get("page_count"),
                                    "date_candidates": d.get("document_date_candidates"), "identity_currency_review": "pending"} for d in documents],
                     "term_candidate_locations": terms, "expense_pair": pair,
                     "minimums_availability": {k: fields.get(k) for k in ("min_investment_amount", "min_sip_investment", "sip_allowed", "lumpsum_allowed", "lock_in")},
                     "primary_minimums": {k: primary.get("fields", {}).get(k) for k in ("minSipAmount", "minLumpsumAmount", "lockInPeriod")},
                     "date_basis": {"nav": "effective NAV date", "ber_ter": "dated disclosure", "minimums_availability": "captured snapshot; do not borrow NAV date"},
                     "gaps": (["HDFC AMC denial preserved; current AMFI catalogs inspected did not expose selected SID/KIM links"] if fund["house"] == "HDFC" else [])
                             + (["AMC page unavailable/unresolved; preserve document candidates separately"] if not primary else [])
                             + (["No selected SID/KIM acquired"] if not documents else ["Verify exact scheme/Direct Growth applicability, document dates, addenda and full conditions in P1.2"])
                             + ["No automatic admission; differences in plan/date/amount basis remain unresolved"], "admission": "pending"})
    return rows


def backlog(rows, records, sources):
    items = []
    for row in rows:
        id = row["scheme_id"]
        if not row["documents"]:
            items.append({"priority": 1, "scheme_id": id, "status": "missing_primary_documents", "next_source": "HDFC AMC catalog/SID/KIM or eligible AMFI-hosted exact document when ordinarily available",
                          "reason": "Do not retry the denied HDFC host with alternate access mechanisms", "source_records": ["data/source-manifest.json (HDFC AMC directory denial)"]})
        else:
            items.append({"priority": 2, "scheme_id": id, "status": "acquired_pending_extraction_review", "next_source": "Acquired SID/KIM and applicable addenda",
                          "candidate_locations": row["term_candidate_locations"], "package": "P1.2"})
    for source in sources:
        if source["status"] != "fetched" or source.get("extraction_status") in {"identity_unresolved", "empty_shell", "answer_unavailable", "parser_failed", "ocr_required"}:
            if source.get("reprocessed_from"):
                continue
            # Later reprocessing resolves a parser miss while retaining its initial failure.
            resolved = any(s["source_id"] == source["source_id"] and s.get("reprocessed_from") and s.get("extraction_status") in {"expense_rows_extracted", "pdf_selected_pages", "scoped_scheme_csv"} for s in sources)
            if not resolved:
                recovered_documents = [doc for row in rows if row["scheme_id"] in source.get("scheme_ids", []) for doc in row["documents"]]
                items.append({"priority": 2 if recovered_documents else 1, "source_id": source["source_id"],
                              "status": "page_unavailable_documents_acquired" if recovered_documents else source.get("extraction_status"), "url": source["url"],
                              "next_source": "Use acquired SID/KIM; page failure remains preserved" if recovered_documents else "Ordinary published catalog/document alternative; preserve failed attempt",
                              "candidate_documents": recovered_documents})
    items += [{"priority": 2, "family": name, "status": "candidate_procedure_review_pending", "next_source": "Captured Help/official education; validate complete procedure and any missing prerequisite",
               "package": "P1.2"} for name in ("KYC", "SIP/AutoPay", "MF payments", "MF redemption", "login", "statements/CAS")]
    items.append({"priority": 2, "family": "Groww MF statements", "status": "platform_navigation_gap",
                  "next_source": "Official Groww Help entry for MF statements; SEBI CAS supports its own procedure and cannot establish Groww app navigation"})
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-name", required=True)
    parser.add_argument("--batches", nargs="+", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", args.output_name + "") or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", b) for b in args.batches):
        parser.error("Use simple existing batch names and a new output name")
    output = ROOT / "data/acquisition" / args.output_name
    output.mkdir(parents=True, exist_ok=False)
    batches = [ROOT / "data/acquisition" / b for b in args.batches]
    sources, records = [], {}
    for batch in batches:
        for source in read(batch / "sources.json"):
            if source.get("snapshot_path") and hash_file(ROOT / source["snapshot_path"]) != source["sha256"]:
                raise ValueError("Acquisition snapshot hash mismatch")
            sources.append(source)
        for record in read(batch / "records.json"):
            records[record["source_id"]] = record | {"record_file": str((batch / "records.json").relative_to(ROOT))}
    records = list(records.values())
    funds = read(ROOT / "data/research/funds.json")
    pairs = expense_matches(funds, records, read(ROOT / "data/research/fund-expenses.json")["records"])
    rows = coverage(funds, records, pairs)
    remaining = backlog(rows, records, sources)
    manifest = merge_acquisitions(ROOT, batches, output)
    inventory_path = ROOT / "docs/source-manifest/README.md"
    text = inventory_path.read_text()
    (output / "source-manifest-readme-before.md").write_text(text)
    text = re.sub(r"contains \*\*\d+ distinct official citation URLs\*\*", f"contains **{manifest['official_candidate_sources']} distinct official citation URLs**", text)
    entries = []
    for s in {s["source_id"]: s for s in sources}.values():
        url = s.get("citation_url") or s.get("canonical_url") or s.get("resolved_url") or s["url"]
        label = (s.get("title") or s.get("kind") or "Official source").replace("|", "/").replace("\n", " ")
        entries.append(f"| [{label}]({url}) | {s.get('extraction_status', s['status'])}; pending review |")
    section = "\n".join(["## P1.1 acquisition", "", f"[Acquisition receipt](../../data/acquisition/{args.output_name}/README.md) links immutable response hashes, exact export requests, redirects, candidate records, page locations and remaining gaps.",
        "", "The inventory includes new candidates and preserved failures. Capture counts are separate from admission; no acquired source is activated by this step. Different source dates and the HDFC access denial remain explicit.",
        "", "| Official source | Acquisition disposition |", "| --- | --- |", *entries, "", ""])
    if re.search(r"(?m)^## P1\.1 acquisition$", text):
        text = re.sub(r"(?ms)^## P1\.1 acquisition\n.*?(?=^## |\Z)", section, text)
    else:
        text += "\n" + section
    inventory_path.write_text(text)
    write(output / "coverage-delta.json", {"schema_version": "p1.coverage.v1", "meaning": "acquired candidate locations, not admitted support or completed P1.2", "schemes": rows})
    write(output / "acquisition-backlog.json", {"items": remaining})
    write(output / "expense-joins.json", {"pairs": pairs})
    write(output / "candidate-records.json", records)
    current_sources = {s["source_id"]: s for s in sources}
    navs = next((r for r in records if r.get("kind") == "nav_feed"), {}).get("rows", [])
    nav_matches = []
    for row in rows:
        platform = next((r for r in records if r.get("kind") == "fund_snapshot" and row["scheme_id"] in r.get("scheme_ids", [])), {})
        matches = [r for r in navs if r.get("Scheme Code") == row["direct_scheme_code"] and r.get("ISIN Div Payout/ ISIN Growth") == row["isin"]
                   and r.get("Plan", "").strip().casefold() == "direct plan" and r.get("Option", "").strip().casefold() in {"growth", "growth option"}]
        matching = len(matches) == 1 and platform.get("fields", {}).get("nav_date") == matches[0].get("Date")
        if matching:
            matching = Decimal(str(platform["fields"]["nav"])) == Decimal(matches[0]["Net Asset Value"])
        nav_matches.append({"scheme_id": row["scheme_id"], "exact_identity_same_date_nav": matching})
    write(output / "nav-joins.json", {"matches": nav_matches})
    metrics = {"network_attempts": sum(not s.get("reprocessed_from") for s in sources),
               "successful_network_captures": sum(s["status"] == "fetched" and not s.get("reprocessed_from") for s in sources),
               "failed_network_attempts": sum(s["status"] != "fetched" and not s.get("reprocessed_from") for s in sources),
               "snapshot_reprocessing": sum(bool(s.get("reprocessed_from")) for s in sources),
               "distinct_sources": len(current_sources), "unique_snapshot_hashes": len({s["sha256"] for s in sources if s.get("sha256")}),
               "platform_identity_matches": sum(row["platform_identity"] for row in rows), "amc_identity_matches": sum(row["primary_amc_identity"] for row in rows),
               "exact_same_date_nav_matches": sum(r["exact_identity_same_date_nav"] for r in nav_matches),
               "scheme_documents": sum(len(row["documents"]) for row in rows), "schemes_with_documents": sum(bool(row["documents"]) for row in rows),
               "expense_pairs_verified": sum(p["verified_candidate_pair"] for p in pairs),
               "new_help_candidates": sum(r.get("kind") == "help_article" for r in records),
               "official_candidate_urls_in_manifest": manifest["official_candidate_sources"], "admitted": 0, "model_calls": 0, "external_writes": 0}
    baseline = read(ROOT / "data/audits/p0-20261220-verified/corpus-build-receipt.json")
    unchanged = {p: hash_file(ROOT / p) == expected for p, expected in baseline["input_hashes"].items() if p.startswith(("data/research/", "evals/datasets/"))}
    if not all(unchanged.values()):
        raise ValueError("Frozen research/evaluation inputs changed")
    write(output / "receipt.json", {"schema_version": "p1.receipt.v1", "created_at": datetime.now(timezone.utc).isoformat(), "batches": args.batches, "metrics": metrics,
          "preserved_inputs": unchanged, "manifest_sha256": hash_file(ROOT / "data/source-manifest.json"),
          "code_hashes": {p.name: hash_file(p) for p in (ROOT / "scripts").glob("research_*.py")},
          "requirements_sha256": hash_file(ROOT / "requirements-research.txt"),
          "runtime": {"python": __import__("sys").version.split()[0], "packages": {n: importlib.metadata.version(n) for n in ("beautifulsoup4", "pypdf", "fonttools")}},
          "outputs": {p.name: hash_file(p) for p in output.glob("*.json")}, "next_package": "P1.2 — extract/normalize/review candidates; gaps remain explicit"})
    lines = ["# P1.1 acquisition receipt", "", "Official snapshots and candidate evidence; no corpus admission, backend import, model call or external write.", "",
             "| Measure | Observed |", "| --- | ---: |"] + [f"| {key} | {value} |" for key, value in metrics.items()]
    lines += ["", "## Evidence and remaining work", "", "- [Coverage delta](coverage-delta.json): 30 frozen schemes, source identity, dated expense joins, document/page locations and unresolved terms.",
              "- [Acquisition backlog](acquisition-backlog.json): missing HDFC primary documents, unavailable Groww pages and acquired candidate review.",
              "- [Expense joins](expense-joins.json): unique group/Direct Plan/date checks; no inferred ISIN export key.",
              "- [NAV joins](nav-joins.json): exact code/ISIN/Direct Growth and same-date values.",
              "- [Candidate records](candidate-records.json): complete selected PDF pages, general Help procedures and education, all pending review.",
              "- [Receipt and hashes](receipt.json); [prior manifest](source-manifest-before.json) and [extended manifest](source-manifest-after.json).", "",
              "Groww Liquid SID page 6 contains the explicit Day 7 exit-load row. P1.2 must verify document date, applicability/addenda and complete table rendering before answer admission.",
              "HDFC's prior AMC access denial is preserved. The inspected AMFI catalogs did not provide selected HDFC SID/KIM links; no access control was bypassed or URL guessed.",
              "The first XLSX parser misses and PDF font-support limitations remain preserved. Corrected extraction reuses the same hashes without network retries; acquisition and reprocessing counts are separate.",
              "Different NAV dates and minimum/availability bases remain visible. PDFs/education still require currency, identity, scope, extraction and retrieval qualification under P1.2–P2.", ""]
    (output / "README.md").write_text("\n".join(lines))
    print(json.dumps(metrics))


if __name__ == "__main__":
    main()
