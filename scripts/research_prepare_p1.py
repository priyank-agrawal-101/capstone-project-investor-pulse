"""Prepare immutable P1.2 candidates from P1.1 snapshots, without network or admission."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import re
import sys

from candidate_extraction import MAX_PASSAGE_CHARS, TERM, VERSION as EXTRACTOR, html_blocks, pdf_blocks
from candidate_normalization import (VERSION as NORMALIZER, conflicts, decimal_value, document_dates, document_schemes,
                                     expense_facts, fact, identities, iso_date, liquid_ladder, platform_facts, quality_reasons, stable_id)
from research_acquisition import HOSTS, write
from research_data import require_official

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")


def read(path: Path):
    return json.loads(path.read_text())


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scoped_path(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("input_path_outside_project")
    return path


def load_inputs(root: Path, batch_name: str) -> tuple[list[dict], list[dict], dict]:
    batch = root / "data/acquisition" / batch_name
    receipt = read(batch / "receipt.json")
    expected = receipt["outputs"]["candidate-records.json"]
    if sha(batch / "candidate-records.json") != expected:
        raise ValueError("candidate_record_hash_mismatch")
    records = read(batch / "candidate-records.json")
    sources = []
    for name in receipt["batches"]:
        if not NAME.fullmatch(name):
            raise ValueError("invalid_input_batch_name")
        sources.extend(read(root / "data/acquisition" / name / "sources.json"))
    selected = {}
    for source in sources:
        if source.get("snapshot_path"):
            path = scoped_path(root, source["snapshot_path"])
            if path.stat().st_size > 12_000_000 or sha(path) != source["sha256"]:
                raise ValueError("snapshot_hash_or_size_mismatch")
        prior = selected.get(source["source_id"])
        if not prior or source.get("snapshot_path") or not prior.get("snapshot_path"):
            selected[source["source_id"]] = source
    for record in records:
        source = selected[record["source_id"]]
        if record.get("snapshot_path") and record["snapshot_path"] != source.get("snapshot_path"):
            raise ValueError("record_snapshot_mismatch")
    return list(selected.values()), records, receipt


def snapshot(source: dict) -> dict:
    result = {k: source.get(k) for k in ("source_id", "url", "resolved_url", "canonical_url", "authority", "kind", "content_type",
                                       "checked_at", "snapshot_path", "sha256", "discovered_from", "redirects", "last_modified", "attempt_id")}
    result.update(snapshot_id=stable_id("snapshot", [source["source_id"], source.get("sha256")]),
                  admission="pending", extractor_version=EXTRACTOR, normalizer_version=NORMALIZER,
                  date_basis="source dates remain independent of fetch/catalog modification times")
    result["citation_url"] = source.get("citation_url") or source.get("canonical_url") or source.get("resolved_url") or source["url"]
    return result


def passage(block: dict, source: dict, role: str, schemes: list[str], dates: dict, extra: list[str]) -> dict:
    reasons = quality_reasons(block["text"], role) + extra
    if len(block["text"]) > MAX_PASSAGE_CHARS:
        reasons.append("oversized_complete_block_requires_structural_review")
    result = {"schema_version": "p1.passage.v1", "source_id": source["snapshot_id"], "canonical_url": source.get("canonical_url") or source.get("resolved_url") or source["url"],
              "role": role, "scheme_ids": schemes, "topic_tags": topics(block["text"] + " " + " ".join(block["heading_ancestry"])),
              "document_date": dates.get("document_date"), "effective_dates": dates.get("effective_dates", []),
              "checked_at": source.get("checked_at"), "admission": "pending", **block,
              "quality_reasons": reasons, "disposition": "quarantined" if reasons else "reviewable"}
    result["passage_id"] = stable_id("passage", result)
    return result


def topics(text: str) -> list[str]:
    patterns = {"KYC": r"\bKYC\b|PAN|Aadhaar", "SIP/AutoPay": r"\bSIP\b|AutoPay|mandate", "MF payments": r"payment|invest.*amount",
                "MF redemption": r"redempt|redeem|exit load", "login/security": r"login|password|security|log in", "statements/CAS": r"statement|\bCAS\b",
                "expenses": r"\bBER\b|\bTER\b|expense", "lock-in": r"lock.?in", "grievance": r"SCORES|grievance"}
    return [topic for topic, pattern in patterns.items() if re.search(pattern, text, re.I)]


def prepare(root: Path, batch_name: str) -> dict:
    originals, records, receipt = load_inputs(root, batch_name)
    funds = read(root / "data/research/funds.json")
    identity_rows, gaps = identities(funds, records)
    ids = {i["scheme_id"]: i for i in identity_rows}
    sources = {s["source_id"]: snapshot(s) for s in originals if s.get("snapshot_path")}
    facts, passages, quarantine, documents = [], [], [], []
    by_record = {r["source_id"]: r for r in records}
    for original in originals:
        sid = original["source_id"]
        if sid not in sources:
            gaps.append({"source_id": sid, "reason": original.get("extraction_status") or original["status"]})
            continue
        source, record = sources[sid], by_record.get(sid, {})
        kind = original["kind"]
        body = scoped_path(root, source["snapshot_path"]).read_bytes()
        try:
            require_official(source["url"], HOSTS)
            require_official(source.get("resolved_url") or source["url"], HOSTS)
            if kind in {"fund_snapshot", "amc_fund_snapshot"}:
                if not record.get("identity_match"):
                    gaps.append({"source_id": sid, "reason": "identity_unresolved"})
                    continue
                identity = ids[record["scheme_ids"][0]]
                if sid not in identity["proof_source_ids"]:
                    gaps.append({"source_id": sid, "reason": "identity_or_plan_mismatch"})
                    continue
                facts.extend(platform_facts(identity, record, source))
                for excluded in record.get("exclusions", []):
                    quarantine.append({"source_id": source["snapshot_id"], "metadata": excluded, "reason": "excluded_research_metadata", "eligible_evidence": False})
            elif kind == "nav_feed":
                reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig")), delimiter=";")
                rows = [(number, row) for number, row in enumerate(reader, 2) if row.get("Scheme Code", "").strip().isdigit()]
                for identity in identity_rows:
                    matches = [(n, row) for n, row in rows if row["Scheme Code"] == identity["scheme_code"]]
                    valid = [(n, row) for n, row in matches if row.get("ISIN Div Payout/ ISIN Growth") == identity["isin"] and row.get("Plan", "").strip().lower() in {"direct", "direct plan"} and row.get("Option", "").strip().lower() in {"growth", "growth option"}]
                    selected = valid[0] if len(matches) == len(valid) == 1 else None
                    facts.append(fact(identity, source, "nav", decimal_value(selected[1].get("Net Asset Value")) if selected else None, "INR",
                                      {"format": "csv", "row": selected[0] if selected else None, "header": "Net Asset Value"},
                                      effective_date=iso_date(selected[1].get("Date")) if selected else None, verification="unique_code_ISIN_Direct_Growth" if selected else "unverified",
                                      reasons=[] if selected and iso_date(selected[1].get("Date")) else ["missing_unique_dated_nav_identity"]))
            elif kind == "expense_disclosure":
                continue  # Joined once by fund below, using reviewed NAV-name/group/date rules.
            elif kind == "official_scheme_catalog":
                reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig")))
                rows = list(enumerate(reader, 2))
                for identity in identity_rows:
                    selected = [(n, row) for n, row in rows if row.get("Code") == identity["scheme_code"]]
                    if len(selected) != 1:
                        gaps.append({"scheme_id": identity["scheme_id"], "reason": "ambiguous_catalog_code"})
                        continue
                    n, row = selected[0]
                    name = row.get("Scheme NAV Name", "")
                    valid = identity["isin"] in row.get("ISIN Div Payout/ ISIN GrowthISIN Div Reinvestment", "") and "Direct" in name and "Growth" in name
                    facts.append(fact(identity, source, "minimum_application", row.get("Scheme Minimum Amount") or None, "conditional_INR_term",
                                      {"format": "csv", "row": n, "header": "Scheme Minimum Amount"}, basis="AMFI catalog application minimum; new/existing investor conditions retained",
                                      conditions={"complete_source_text": row.get("Scheme Minimum Amount"), "availability": "not established by catalog"},
                                      reasons=[] if valid else ["catalog_plan_isin_mismatch"]))
            elif kind in {"scheme_document", "scheme_addendum", "official_pdf"}:
                extracted = pdf_blocks(body, original, [p["pdf_page"] for p in record.get("pages", [])])
                if extracted["reason"]:
                    quarantine.append({"source_id": source["snapshot_id"], "reason": extracted["reason"], "eligible_evidence": False})
                    continue
                text = extracted["all_text"]
                dates = document_dates(text)
                schemes = document_schemes(extracted["front_text"] if kind == "scheme_document" else text, identity_rows)
                extra = []
                if kind == "scheme_document" and schemes != (record.get("scheme_ids") or []):
                    extra.append("document_scheme_identity_unresolved")
                if kind == "scheme_addendum" and not schemes:
                    # Global facilities remain separate, never assigned to every roster scheme by default.
                    extra.append("addendum_scheme_applicability_unresolved")
                if not dates["document_date"]:
                    extra.append("document_date_unresolved")
                if not extracted["complete_scan"]:
                    extra.append("document_scan_incomplete")
                source["document_dates"] = dates
                documents.append({"source_id": source["snapshot_id"], "kind": kind, "scheme_ids": schemes, **dates,
                                  "page_count": extracted["page_count"], "quality_reasons": extra, "currency_review": "pending"})
                for block in extracted["blocks"]:
                    if kind == "scheme_document" and not TERM.search(block["text"]):
                        continue
                    item = passage(block, source, "scheme_terms" if kind != "official_pdf" else "education", schemes, dates, extra)
                    passages.append(item)
                    ladder = liquid_ladder(block["raw_pages"][0]["text"])
                    if ladder and len(schemes) == 1:
                        identity = ids[schemes[0]]
                        has_plan = bool(re.search(r"Direct\s*Plan", text, re.I) and re.search(r"Growth", text, re.I))
                        facts.append(fact(identity, source, "exit_load", ladder, "percent", block["location"], effective_date=dates["document_date"],
                                          basis="document load structure", verification="complete_seven_day_table",
                                          conditions={"complete_source_text": block["text"], "passage_id": item["passage_id"], "applies_to_direct_growth": has_plan, "addenda_review": "pending"},
                                          reasons=extra + ([] if has_plan else ["document_plan_applicability_unresolved"])))
            elif kind in {"help_article", "official_education", "official_support"}:
                extracted = html_blocks(body, original)
                if extracted.get("reason"):
                    quarantine.append({"source_id": source["snapshot_id"], "reason": extracted["reason"], "eligible_evidence": False})
                    continue
                require_official(extracted["canonical_url"], HOSTS | {"growwmf.in"})
                source["canonical_url"] = extracted["canonical_url"]
                source["publisher_date"] = iso_date(extracted.get("publisher_date"))
                role = "support" if kind in {"help_article", "official_support"} else "education"
                extra = ["inactive_help_answer"] if extracted.get("active") is False else []
                for block in extracted["blocks"]:
                    passages.append(passage(block, source, role, [], {"document_date": source["publisher_date"]}, extra))
            else:
                quarantine.append({"source_id": source["snapshot_id"], "reason": "discovery_or_reference_only", "eligible_evidence": False})
        except Exception as error:
            # Preserve a safe failure code, never parser exception text or partial evidence.
            quarantine.append({"source_id": source["snapshot_id"], "reason": "extraction_failed", "error_type": type(error).__name__, "eligible_evidence": False})
    old = read(root / "data/research/fund-expenses.json")["records"]
    for fund in funds:
        names = next((e.get("matching_candidate_names", []) for e in old if e["isin"] == fund["isin"]), [])
        facts.extend(expense_facts(ids[fund["search_id"]], fund, records, sources, names))
    conflicts_ = conflicts(facts)
    for document in documents:
        if document["kind"] == "scheme_document":
            document["applicable_addenda"] = [d["source_id"] for d in documents if d["kind"] == "scheme_addendum" and set(d["scheme_ids"]) & set(document["scheme_ids"])]
            document["supersession_review"] = "pending: compare document, effective dates and applicable terms"
    infographic = read(root / "data/research/kyc-pdf-evidence.json")
    for s in infographic.get("sources", []):
        if "infographic" in s["url"].lower():
            quarantine.append({"publisher_source_id": s["source_id"], "url": s["url"], "sha256": s.get("sha256"), "reason": "ocr_required_unreviewed_infographic", "eligible_evidence": False})
    for item in facts:
        if item["disposition"] != "reviewable":
            gaps.append({"scheme_id": item["scheme_id"], "field": item["field"], "fact_id": item["fact_id"], "reason": item["quality_reasons"] or ["missing_value"]})
    for family in ("KYC", "SIP/AutoPay", "MF payments", "MF redemption", "login/security", "statements/CAS"):
        if not any(family in p["topic_tags"] and p["disposition"] == "reviewable" for p in passages):
            gaps.append({"family": family, "reason": "no_reviewable_captured_procedure"})
    coverage = [{"scheme_id": i["scheme_id"], "identity": i["verification"], "fields": {field: dict(Counter(f["disposition"] for f in facts if f["scheme_id"] == i["scheme_id"] and f["field"] == field))
                 for field in sorted({f["field"] for f in facts})}, "primary_document_sources": [d["source_id"] for d in documents if i["scheme_id"] in d["scheme_ids"]],
                 "primary_corroboration_gap": "HDFC primary documents unavailable; prior access denial preserved" if i["amc"] == "HDFC" else None, "admission": "pending"} for i in identity_rows]
    result = {"sources": list(sources.values()), "identities": identity_rows, "facts": facts,
              "passages": list({p["passage_id"]: p for p in passages}.values()), "documents": documents,
              "quarantine": quarantine, "conflicts": conflicts_, "gaps": gaps, "coverage": coverage}
    validate(result)
    return result


def validate(result: dict) -> None:
    sources = {s["snapshot_id"] for s in result["sources"]}
    schemes = {i["scheme_id"] for i in result["identities"]}
    for collection, key in (("facts", "fact_id"), ("passages", "passage_id")):
        if len({r[key] for r in result[collection]}) != len(result[collection]):
            raise ValueError("duplicate_candidate_id")
        for row in result[collection]:
            if row["source_id"] not in sources or not row["location"] or row["admission"] != "pending":
                raise ValueError("invalid_candidate_provenance")
            if (set(row.get("scheme_ids", [])) | ({row["scheme_id"]} if "scheme_id" in row else set())) - schemes:
                raise ValueError("candidate_outside_roster")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-batch", default="p1-20261220-verified")
    parser.add_argument("--output-name", required=True)
    args = parser.parse_args()
    if not all(NAME.fullmatch(n) for n in (args.source_batch, args.output_name)):
        parser.error("Use simple batch names")
    output = ROOT / "data/preparation" / args.output_name
    if output.exists():
        parser.error("Output already exists; choose a new name to preserve previous evidence")
    start = datetime.now(timezone.utc)
    result = prepare(ROOT, args.source_batch)
    output.mkdir(parents=True, exist_ok=False)
    for name, records in result.items():
        write(output / (name + ".json"), records)
    code = [ROOT / "scripts" / n for n in ("research_prepare_p1.py", "candidate_extraction.py", "candidate_normalization.py")]
    (output / "extractors").mkdir()
    for path in code:
        (output / "extractors" / path.name).write_bytes(path.read_bytes())
    batch = ROOT / "data/acquisition" / args.source_batch
    inputs = [batch / "receipt.json", batch / "candidate-records.json", ROOT / "data/research/funds.json", ROOT / "data/research/fund-expenses.json", ROOT / "data/research/kyc-pdf-evidence.json"]
    receipt = {"schema_version": "p1.preparation.v1", "created_at": start.isoformat(), "source_batch": args.source_batch,
               "extractor_version": EXTRACTOR, "normalizer_version": NORMALIZER, "max_passage_characters": MAX_PASSAGE_CHARS,
               "runtime": {"python": sys.version.split()[0], "packages": {n: importlib.metadata.version(n) for n in ("beautifulsoup4", "pypdf", "fonttools")}},
               "metrics": {**{k: len(v) for k, v in result.items()}, "fact_dispositions": dict(Counter(f["disposition"] for f in result["facts"])),
                           "passage_dispositions": dict(Counter(p["disposition"] for p in result["passages"])), "admitted": 0, "network_requests": 0, "model_calls": 0, "external_writes": 0},
               "input_hashes": {str(p.relative_to(ROOT)): sha(p) for p in inputs}, "code_hashes": {p.name: sha(p) for p in code},
               "output_hashes": {p.name: sha(p) for p in output.glob("*.json")}, "next_package": "P1.3 human admission and versioned corpus activation"}
    write(output / "receipt.json", receipt)
    lines = ["# P1.2 preparation receipt", "", "Immutable local candidates for review. No source admission, application import, network request or model call.", "",
             "- [Facts](facts.json): decimal strings, availability, complete conditions and field-level source/date/location.",
             "- [Passages](passages.json): complete heading/procedure/page blocks, raw PDF pages and table layout.",
             "- [Identities](identities.json) and [sources](sources.json): unique frozen roster and immutable snapshot references.",
             "- [Documents](documents.json): document dates, scoped addenda and pending currency/supersession decisions.",
             "- [Quarantine](quarantine.json), [conflicts](conflicts.json), [gaps](gaps.json) and [coverage](coverage.json): excluded/ambiguous evidence remains visible.",
             "- [Receipt](receipt.json): hashes, runtime, configuration and actual counts.", "",
             "A reviewable candidate still requires P1.3 human source-use, applicability, currency and content admission. Addenda are linked, never silently merged into older terms. An oversized complete block remains quarantined rather than truncated.", ""]
    (output / "README.md").write_text("\n".join(lines))
    print(json.dumps(receipt["metrics"], sort_keys=True))


if __name__ == "__main__":
    main()
