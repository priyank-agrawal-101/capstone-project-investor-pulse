"""Coverage decisions from exact research fields; no admission or generation."""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
import re

from p0_assets import Assets, canonical

FIELDS = {"nav": ("INR/unit", "AMFI dated NAV"), "ber": ("percent", "BER"), "ter": ("percent", "TER"),
          "min_investment_amount": ("INR", "lumpsum minimum"), "min_sip_investment": ("INR", "SIP minimum"),
          "sip_allowed": ("boolean", "platform SIP availability"), "lumpsum_allowed": ("boolean", "platform lumpsum availability"),
          "lock_in": ("duration", "scheme lock-in"), "exit_load": ("conditional percentage", "full captured exit-load wording")}

TOPICS = {
    "KYC": ("What documents and steps are needed for KYC?", ("ma-kyc",), "General requirements/reverification; no account diagnosis"),
    "SIP": ("How do I start, change or cancel a SIP?", ("mf-sip",), "Prerequisites, availability and cancellation conditions"),
    "AutoPay": ("How do I set up or change AutoPay for a SIP?", ("mandates-autopay",), "Mandate prerequisites and general failure steps; no bank diagnosis"),
    "payments": ("How can I pay for mutual fund investments?", ("deposit", "ma-bank-accounts"), "Distinguish MF payments from Groww Balance/trading payments"),
    "withdrawals": ("How do I redeem mutual funds and when will proceeds arrive?", ("withdrawal", "mutual-fund-charges"), "Distinguish MF redemption from instant Groww Balance withdrawal"),
    "login": ("What general steps help when I cannot log in?", ("ma-others",), "General login/logout steps; no credential collection"),
    "statements": ("How do I obtain a mutual fund or consolidated statement?", ("ma-others",), "Distinguish MF/CAS from equity Profit/Loss statements"),
}


def iso(value) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%d-%b-%Y").date().isoformat()
    except ValueError:
        try:
            return datetime.fromisoformat(value).date().isoformat()
        except ValueError:
            return None


def same_number(left, right) -> bool:
    try:
        return Decimal(str(left)) == Decimal(str(right))
    except InvalidOperation:
        return False


def identity_ok(fund: dict, matches: list[dict]) -> bool:
    if len(matches) != 1:
        return False
    match = matches[0]
    row = match.get("amfi_record", {})
    return (fund.get("plan_type") == "Direct" and fund.get("scheme_type") == "Growth"
            and match.get("isin_in_record") is True and match.get("matched_by_code") is True
            and row.get("Scheme Code") == fund.get("direct_scheme_code")
            and row.get("ISIN Div Payout/ ISIN Growth") == fund.get("isin")
            and row.get("Plan", "").strip().casefold() == "direct plan"
            and row.get("Option", "").strip().casefold() in {"growth", "growth option"})


def admission(id: str, observed: dict) -> dict:
    item = observed.get(id, {})
    return {"state": item.get("state", "not_imported"), "knowledge_id": id, "stored_hash": item.get("hash")}


def fund_rows(assets: Assets, observed: dict) -> list[dict]:
    funds = assets.read("funds", [])
    expenses = assets.read("fund-expenses", {}).get("records", [])
    matches = assets.read("amfi-matches", {}).get("matches", [])
    aliases = assets.read("scheme-alias-probes", [])
    rows = []
    for index, fund in enumerate(funds):
        id = fund["search_id"]
        nav_matches = [m for m in matches if m.get("isin") == fund["isin"]]
        valid_identity = identity_ok(fund, nav_matches) and sum(f.get("identity") == fund["identity"] for f in funds) == 1
        primary = [s for s in assets.sources.values() if s.get("kind") == "amc_fund_snapshot"
                   and canonical(s["url"]).split("/")[-1] == id]
        primary_refs = [assets.reference(s["source_id"]) for s in primary]
        primary_identity = any(r["extraction_status"] == "identity_matched" for r in primary_refs)
        base = {"scheme_id": id, "scheme": fund["scheme_name"], "amc": fund["house"],
                "scheme_code": fund["direct_scheme_code"], "isin": fund["isin"], "plan": fund["plan_type"], "option": fund["scheme_type"],
                "admission": admission(id, observed), "primary_amc": {"identity": "supported" if primary_identity else "missing",
                    "field_corroboration": "missing", "references": primary_refs,
                    "gap": "AMC identity probe does not preserve comparable per-field values/locations" if primary_identity else "Primary AMC evidence unavailable or identity unresolved"}}
        alias_rows = [{"name": a["fields"].get("scheme_name"), "requested_url": a["source"]["url"],
                       "canonical_url": a["source"].get("resolved_url"), "source_id": a["source"]["source_id"],
                       "snapshot_sha256": a["source"].get("sha256"), "checked_at": a["source"].get("checked_at")} for a in aliases
                      if a.get("fields", {}).get("isin") == fund["isin"] and a["fields"].get("scheme_code") == fund["direct_scheme_code"]]
        rows.append(base | {"id": id + ":identity", "type": "scheme", "aliases": alias_rows,
                    "status": "supported" if valid_identity else "ambiguous", "verification": "exact AMFI code/ISIN/Direct/Growth join" if valid_identity else "identity join failed",
                    "evidence": [assets.reference(fund["source_id"])] + [assets.reference(m["source_id"]) for m in nav_matches],
                    "location": f"data/research/funds.json#/{index}", "effective_date": iso(fund.get("nav_date")), "date_basis": "effective",
                    "gaps": [] if valid_identity else ["Resolve unique scheme/plan identity before admission"]})
        expense_rows = [e for e in expenses if e.get("identity") == fund["identity"]]
        expense = expense_rows[0] if len(expense_rows) == 1 else {}
        for field, (unit, basis) in FIELDS.items():
            value = fund.get(field)
            source_id, effective, date_basis = fund["source_id"], iso(fund.get("checked_at")), "snapshot"
            location = f"data/research/funds.json#/{index}/{field}"
            gaps, verified = [], valid_identity
            missing = value is None or value == ""
            if field == "nav":
                match = nav_matches[0] if len(nav_matches) == 1 else {}
                source_id, effective, date_basis = match.get("source_id"), iso(fund.get("nav_date")), "effective"
                verified = valid_identity and same_number(value, match.get("amfi_record", {}).get("Net Asset Value")) and effective == iso(match.get("amfi_record", {}).get("Date"))
                location = f"data/research/amfi-matches.json#/matches/{matches.index(match)}/amfi_record" if match else location
            elif field in ("ber", "ter"):
                value = expense.get(field + "_percent")
                source_id, effective, date_basis = expense.get("amfi_source_id"), iso(expense.get("expense_date")), "effective"
                verified = (valid_identity and expense.get("expense_basis_verified") is True and len(expense.get("matching_candidate_names", [])) == 1
                            and effective == iso(fund.get("expense_effective_date")) and same_number(value, fund.get("base_expense_ratio" if field == "ber" else "expense_ratio")))
                location = f"data/research/fund-expenses.json#/records/{expenses.index(expense)}/{field}_percent" if expense else location
                gaps.append("Expense export uses a unique NSDL group/name/plan/date join; no direct ISIN key")
            elif field == "lock_in" and (not isinstance(value, dict) or all(v is None for v in value.values())):
                verified = False
                missing = True
                gaps.append("Null duration is unknown; do not interpret it as zero lock-in")
            elif field == "exit_load":
                gaps.append("Review complete ladder, applicability and boundary wording against scheme documents")
                if id == "groww-liquid-fund-direct-growth":
                    verified = False
                    gaps.append("Captured liquid-fund wording leaves the day-seven boundary unresolved")
            if value is None or value == "":
                verified = False
                gaps.append("Value missing; do not substitute zero")
            ref = assets.reference(source_id)
            if not ref["captured"] or not effective:
                verified = False
                gaps.append("Source capture or valid date missing")
            imported = observed.get(id, {}).get("facts", {})
            sources = observed.get(id, {}).get("field_sources", {})
            source_survives = field in sources and sources[field].get("date") == effective and sources[field].get("id", "").startswith(source_id or "NO_SOURCE")
            if field not in imported or not source_survives:
                gaps.append("Backend import lacks the field or its exact source/date")
            rows.append(base | {"id": id + ":" + field, "type": "fund_field", "field": field,
                "admission": admission(id, observed) if field in imported else {"state": "not_imported", "knowledge_id": id},
                "parent_admission": admission(id, observed),
                "value": value, "unit": unit, "basis": basis, "conditions": value if field in ("exit_load", "lock_in") else None,
                "status": "supported" if verified else "missing" if missing or value is None else "ambiguous",
                "verification": "candidate research proof; reviewer acceptance still required", "effective_date": effective,
                "date_basis": date_basis, "location": location, "evidence": [ref],
                "backend_field_present": field in imported, "backend_source_date_preserved": source_survives, "gaps": gaps})
    # Roster is checked independently against the manifest so a deleted fund cannot disappear silently.
    present = {r["evidence"][0]["source_id"] for r in rows if r["type"] == "scheme"}
    for source in assets.sources.values():
        if source.get("candidate_group") == "Fund snapshots" and source["source_id"] not in present:
            rows.append({"id": source["source_id"] + ":missing-scheme", "type": "scheme", "scheme": source.get("selected_title"),
                         "status": "missing", "admission": {"state": "not_imported"}, "evidence": [assets.reference(source["source_id"])],
                         "gaps": ["Selected manifest scheme has no normalized fund record"]})
    return rows


def passage_rows(assets: Assets, observed: dict) -> list[dict]:
    rows, help_ = [], assets.read("help-articles-final", [])
    for topic, (question, tags, exclusions) in TOPICS.items():
        selected = [(i, h) for i, h in enumerate(help_) if h["topic"] in tags and h.get("release1_eligible")]
        if topic == "login":
            selected = [(i, h) for i, h in selected if re.search("login|logged out", h["title"], re.I)]
        elif topic == "statements":
            selected = [(i, h) for i, h in selected if "statement" in h["title"].lower()]
        rows.append({"id": "support:" + topic, "type": "support_family", "topic": topic, "question": question,
                     "status": "ambiguous" if selected else "missing", "admission": {"state": "admitted" if selected and all(admission(h["source_id"], observed)["state"] == "admitted" for _, h in selected) else "pending" if selected else "not_imported"},
                     "evidence": [assets.reference(h["source_id"]) for _, h in selected],
                     "locations": [f"data/research/help-articles-final.json#/{i}/text" for i, _ in selected],
                     "evidence_dates": [{"source_id": h["source_id"], "checked_at": h.get("last_checked"), "publisher_date": h.get("publisher_date")} for _, h in selected],
                     "scope_exclusions": exclusions, "effective_date": None, "date_basis": "snapshot",
                     "gaps": ["Topic candidate count does not prove complete procedure coverage", exclusions,
                              "Review prerequisites/qualifications and add representative retrieval cases"]})
    for i, h in enumerate(help_):
        rows.append({"id": "help:" + h["source_id"], "type": "support_passage", "topic": h["topic"], "question": h["title"],
                     "status": "supported" if h.get("release1_eligible") and h.get("text", "").strip() else "excluded",
                     "scope_eligible": h.get("release1_eligible") is True, "admission": admission(h["source_id"], observed),
                     "effective_date": iso(h.get("publisher_date") or h.get("last_checked")), "date_basis": "effective" if h.get("publisher_date") else "snapshot",
                     "location": f"data/research/help-articles-final.json#/{i}/text", "evidence": [assets.reference(h["source_id"])],
                     "gaps": ["Confirm complete, applicable procedure; broad research flag is not claim-level admission"] if h.get("release1_eligible") else ["Outdated or trading-specific content excluded by research"]})
    for name, key in (("official-education", None), ("claude-review-followup", "records"), ("kyc-pdf-evidence", "records"), ("additional-resources", "records")):
        data = assets.read(name, [] if key is None else {})
        for i, item in enumerate(data if key is None else data.get(key, [])):
            role = "reference_only" if name == "additional-resources" else "education"
            empty_pdf = name == "kyc-pdf-evidence" and not item.get("excerpts")
            locations = [f"data/research/{name}.json#/{key + '/' if key else ''}{i}"]
            pages = [{"page": p.get("pdf_page"), "location": locations[0] + f"/{field}/{j}/text"}
                     for field in ("excerpts", "passages") for j, p in enumerate(item.get(field, []))]
            rows.append({"id": role + ":" + name + ":" + item["source_id"], "type": "optional_resource" if role == "reference_only" else "education_passage",
                         "topic": item.get("title"), "question": item.get("title"), "status": "excluded" if empty_pdf else "supported",
                         "scope_eligible": False if role == "reference_only" or empty_pdf else "pending_passage_review",
                         "scope_exclusions": item.get("scope", "No advice, recommendations, trading claims or account diagnosis"),
                         "admission": {"state": "not_imported"}, "evidence": [assets.reference(item["source_id"])], "locations": locations, "pages": pages,
                         "effective_date": iso(item.get("publisher_date")), "checked_at": item.get("last_checked", item.get("checked_at")),
                         "date_basis": "effective" if item.get("publisher_date") else "snapshot",
                         "rendering_location": "learning/support resource card" if role == "reference_only" else "scoped official evidence",
                         "gaps": ["Image-only/no selected text; excluded pending a reviewed OCR path"] if empty_pdf else
                                 ["Keep outside financial claim index; confirm intended learning/contact scope"] if role == "reference_only" else
                                 ["Review passage scope/currency, retain section/page and validate retrieval; backend lacks education/PDF import"]})
    videos = assets.read("video-candidates", {}).get("items", [])
    for i, item in enumerate(videos):
        if item.get("candidate") and item["title"].startswith("Introducing Daily and Weekly SIPs"):
            rows.append({"id": "resource:learning-sip", "type": "optional_resource", "topic": "SIP tutorial", "question": item["title"],
                         "status": "supported", "admission": admission("learning-sip", observed), "scope_eligible": False,
                         "evidence": [{"source_id": "learning-sip", "citation_url": item["url"], "role": "learning_only"}],
                         "location": f"data/research/video-candidates.json#/items/{i}", "effective_date": None, "date_basis": "snapshot",
                         "rendering_location": "learning resource card", "gaps": ["Channel metadata only; no transcript grounding or verified video publication date"]})
    return rows


def backlog(rows: list[dict]) -> list[dict]:
    result = []
    for row in rows:
        reasons = list(row.get("gaps", []))
        if row["type"] == "scheme" and row["status"] == "supported":
            continue
        if row["type"] == "fund_field":
            reasons.append(row["primary_amc"]["gap"])
        if row.get("admission", {}).get("state") != "admitted" and row["status"] != "excluded":
            reasons.append("Prepare exact-version source review/admission; audit does not activate candidates")
        if not reasons:
            continue
        priority = 1 if row["type"] == "scheme" or row.get("field") in ("nav", "ber", "ter", "exit_load", "lock_in") else 2 if row["type"] in ("fund_field", "support_family", "support_passage") else 3
        value_order = 0 if row["type"] == "scheme" else 1 if row["status"] in ("missing", "ambiguous") else 2 if row.get("backend_field_present") is False else 3
        result.append({"id": "acquire:" + row["id"], "priority": priority, "value_order": value_order, "coverage_row": row["id"], "reasons": reasons,
                       "source_records": [r.get("manifest_pointer") for r in row.get("evidence", []) if r.get("manifest_pointer")],
                       "next_official_source": "Relevant AMC catalog/SID/KIM/addendum; preserve Direct Growth identity and complete terms" if row["type"] in ("scheme", "fund_field") else "Applicable Groww Help or AMFI/SEBI document from the existing manifest",
                       "next_action": "Resolve source/scope ambiguity before admission" if row["status"] in ("ambiguous", "missing") else "Extract complete comparable terms and prepare reviewable candidate" if row["type"] == "fund_field" else "Review scope and add missing official procedure/passages",
                       "package": "P1.1–P1.3" if row["status"] != "excluded" else "P1.2: keep excluded"})
    return sorted(result, key=lambda r: (r["priority"], r["value_order"], r["id"]))


def summary(rows: list[dict]) -> dict:
    return {"rows": len(rows), "types": dict(Counter(r["type"] for r in rows)),
            "evidence_status": dict(Counter(r["status"] for r in rows)),
            "admission": dict(Counter(r.get("admission", {}).get("state", "not_observed") for r in rows))}
