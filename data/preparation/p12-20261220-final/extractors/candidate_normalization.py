"""Pure candidate identity, fact, condition and quality rules for P1.2."""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
import hashlib
import json
import re
from urllib.parse import parse_qs, urlsplit

VERSION = "p1.normalize.v1"
EXPENSE_HEADERS = {"ber": "Direct Plan - Base Expense Ratio (BER) (%)", "ter": "Direct Plan - Total TER (%)"}


def stable_id(kind: str, value: object) -> str:
    return kind + "_" + hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()[:24]


def decimal_value(value: object) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = Decimal(str(value).replace(",", "").strip())
        return format(number, "f") if number.is_finite() and number >= 0 else None
    except InvalidOperation:
        return None


def iso_date(value: object) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d-%b-%Y", "%B %d, %Y", "%d %B %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(text[:10] if fmt == "%Y-%m-%d" else text, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def excel_date(value: object) -> str | None:
    number = decimal_value(value)
    if number is None or Decimal(number) != Decimal(number).to_integral_value():
        return None
    try:
        return (datetime(1899, 12, 30) + timedelta(days=int(number))).date().isoformat()
    except (OverflowError, ValueError):
        return None


def name_key(value: str) -> str:
    text = value.lower().replace("&", " and ").replace("smallcap", "small cap").replace("largecap", "large cap").replace("multicap", "multi cap").replace("aggresive", "aggressive")
    text = re.sub(r"([a-z])([0-9])", r"\1 \2", text)
    return " ".join(w for w in re.findall(r"[a-z0-9]+", text) if w not in {"direct", "growth", "plan", "option", "kim", "sid", "pdf"})


def identities(funds: list[dict], records: list[dict]) -> tuple[list[dict], list[dict]]:
    result, gaps = [], []
    for fund in funds:
        key = fund["search_id"]
        duplicates = [f for f in funds if f["isin"] == fund["isin"] or f["direct_scheme_code"] == fund["direct_scheme_code"]]
        aliases = {fund["scheme_name"]}
        urls, proofs = set(), []
        for record in records:
            if key not in (record.get("scheme_ids") or []) or record.get("kind") not in {"fund_snapshot", "amc_fund_snapshot"}:
                continue
            fields = record["fields"]
            primary = record["kind"] == "amc_fund_snapshot"
            valid = fields.get("isin") == fund["isin"] and str(fields.get("schemeCode" if primary else "direct_scheme_code")) == str(fund["direct_scheme_code"])
            valid = valid and (primary or (fields.get("plan_type") == "Direct" and fields.get("scheme_type") == "Growth"))
            if valid:
                aliases.add(record.get("title") or fund["scheme_name"])
                urls.update(u for u in (record["url"], record.get("canonical_url")) if u)
                proofs.append(record["source_id"])
            else:
                gaps.append({"scheme_id": key, "source_id": record["source_id"], "reason": "identity_or_plan_mismatch"})
        result.append({"scheme_id": key, "amc": fund["house"], "scheme_code": fund["direct_scheme_code"], "isin": fund["isin"],
                       "plan": "Direct", "option": "Growth", "name": fund["scheme_name"], "aliases": sorted(aliases),
                       "urls": sorted(urls), "proof_source_ids": proofs,
                       "verification": "unique_code_isin_plan" if len(duplicates) == 1 and proofs else "ambiguous_or_missing", "admission": "pending"})
    owners: dict[str, set[str]] = {}
    for identity in result:
        for alias in identity["aliases"]:
            owners.setdefault(name_key(alias), set()).add(identity["scheme_id"])
    for alias, ids in owners.items():
        if len(ids) > 1:
            gaps.append({"alias": alias, "scheme_ids": sorted(ids), "reason": "ambiguous_alias"})
            for identity in result:
                if identity["scheme_id"] in ids:
                    identity["ambiguous_aliases"] = sorted(set(identity.get("ambiguous_aliases", [])) | {alias})
    return result, gaps


def fact(identity: dict, source: dict, field: str, value: object, unit: str, location: dict, *,
         effective_date: str | None = None, basis: str | None = None, availability: str = "available",
         verification: str = "captured", conditions: object = None, reasons: list[str] | None = None) -> dict:
    reasons = list(reasons or [])
    if identity["verification"] != "unique_code_isin_plan":
        reasons.append("unresolved_identity")
    result = {"schema_version": "p1.fact.v1", "scheme_id": identity["scheme_id"], "plan": "Direct", "option": "Growth",
              "field": field, "value": value, "unit": unit, "basis": basis, "availability": availability,
              "conditions": conditions, "verification": verification, "source_id": source["snapshot_id"],
              "location": location, "effective_date": None if basis == "document load structure" else effective_date,
              "document_date": effective_date if basis == "document load structure" else None,
              "date_basis": "document_issue" if basis == "document load structure" else "effective" if effective_date else "snapshot",
              "checked_at": source.get("checked_at"), "admission": "pending", "quality_reasons": reasons}
    result["disposition"] = "gap" if value is None else "quarantined" if reasons else "reviewable"
    result["fact_id"] = stable_id("fact", result)
    return result


def platform_facts(identity: dict, record: dict, source: dict) -> list[dict]:
    fields = record["fields"]
    primary = record["kind"] == "amc_fund_snapshot"
    result = []
    for field, key in (("minimum_lumpsum", "minLumpsumAmount" if primary else "min_investment_amount"),
                       ("minimum_sip", "minSipAmount" if primary else "min_sip_investment")):
        mode = "lumpsum" if field.endswith("lumpsum") else "sip"
        allowed = None if primary else fields.get(mode + "_allowed")
        availability = "unavailable" if allowed is False else "available" if allowed is True else "unknown"
        raw = fields.get(key)
        value = decimal_value(raw) if allowed is not False else None
        result.append(fact(identity, source, field, value, "INR", {"format": "structured_html", "path": "fields." + key},
                           availability=availability, basis="AMC application minimum" if primary else "platform investment minimum",
                           conditions={"mode": mode, "allowed": allowed, "captured_amount": raw},
                           reasons=["unavailable_mode"] if allowed is False else []))
    for mode in ("sip", "lumpsum"):
        allowed = None if primary else fields.get(mode + "_allowed")
        result.append(fact(identity, source, mode + "_allowed", allowed if isinstance(allowed, bool) else None, "boolean",
                           {"format": "structured_html", "path": "fields." + mode + "_allowed"}, availability="known" if isinstance(allowed, bool) else "unknown"))
    raw = fields.get("exitLoadDesc" if primary else "exit_load")
    reasons = ["incomplete_day_seven_boundary"] if "liquid" in identity["scheme_id"] and raw and not re.search(r"(?:day\s*7|7\s*days?|nil|zero|no exit)", raw, re.I) else []
    # Liquid platform ladders with Day 1–6 and no Day 7 remain incomplete even if other prose mentions seven days.
    if "liquid" in identity["scheme_id"] and raw and re.search(r"day\s*6", raw, re.I) and not re.search(r"day\s*7", raw, re.I):
        reasons = ["incomplete_day_seven_boundary"]
    result.append(fact(identity, source, "exit_load", raw or None, "conditional_term",
                       {"format": "structured_html", "path": "fields." + ("exitLoadDesc" if primary else "exit_load")},
                       conditions={"complete_source_text": raw, "boundary_interpretation": "review required; within/after boundaries are not inferred",
                                   "holding_periods": re.findall(r"(?:within|after|up to)\s+\d+\s*(?:days?|months?|years?)", raw or "", re.I),
                                   "unresolved_scope": "Any unstated holding period and exact boundary inclusion remain unsupported"}, reasons=reasons))
    lock = fields.get("lockInPeriod" if primary else "lock_in")
    known = lock if primary else {unit: decimal_value(value) for unit, value in (lock or {}).items() if value is not None}
    result.append(fact(identity, source, "lock_in", known or None, "duration", {"format": "structured_html", "path": "fields.lockInPeriod" if primary else "fields.lock_in"},
                       conditions={"captured": lock, "missing_is_not_zero": True}))
    return result


def expense_facts(identity: dict, fund: dict, records: list[dict], sources: dict[str, dict], names: list[str]) -> list[dict]:
    platform = next((r for r in records if r.get("kind") == "fund_snapshot" and identity["scheme_id"] in (r.get("scheme_ids") or [])), {})
    history = platform.get("expense_history") or []
    target = iso_date(history[0].get("as_on_date")) if history else iso_date(fund.get("expense_effective_date"))
    keys = {name_key(n) for n in [identity["name"], *identity["aliases"], *names]}
    amc = "9" if identity["amc"] == "HDFC" else "63"
    matches = [(r, index + 2, row) for r in records if r.get("kind") == "expense_disclosure" and parse_qs(urlsplit(r["url"]).query).get("MF_ID") == [amc]
               for index, row in enumerate(r.get("rows", [])) if name_key(row.get("Scheme Name", "")) in keys]
    groups = {row.get("NSDL Scheme Code") for _, _, row in matches}
    exact = [(r, index, row) for r, index, row in matches if excel_date(row.get("TER Date")) == target and target]
    selected = exact[0] if len(groups) == 1 and None not in groups and "" not in groups and len(exact) == 1 else None
    source = sources[(selected or matches[0])[0]["source_id"]] if selected or matches else next(s for s in sources.values() if s["kind"] == "expense_disclosure")
    reasons = [] if selected else ["ambiguous_expense_group" if len(groups) > 1 else "missing_unique_same_date_expense_row"]
    fields = platform.get("fields", {})
    if fields.get("plan_type") != "Direct" or fields.get("scheme_type") != "Growth" or fields.get("isin") != identity["isin"] or str(fields.get("direct_scheme_code")) != str(identity["scheme_code"]):
        reasons.append("expense_platform_identity_or_plan_unverified")
    if identity.get("ambiguous_aliases"):
        reasons.append("ambiguous_expense_name_alias")
    result = []
    for field, header in EXPENSE_HEADERS.items():
        value = decimal_value(selected[2].get(header)) if selected else None
        expected = decimal_value(platform.get("fields", {}).get("base_expense_ratio" if field == "ber" else "expense_ratio"))
        issues = reasons + (["unverified_expense_label_or_value"] if selected and (value is None or expected is None or Decimal(value) != Decimal(expected)) else [])
        result.append(fact(identity, source, field, value, "percent", {"format": "xlsx", "sheet": 1, "row": selected[1] if selected else None, "header": header},
                           effective_date=target, basis=field.upper() if selected and not issues else "unverified", verification="unique_AMC_NAV_name_NSDL_Direct_Plan_date" if selected and not issues else "unverified",
                           conditions={"nsdl_group": selected[2].get("NSDL Scheme Code") if selected else None, "group_count": len(groups), "same_date_rows": len(exact), "direct_isin_key": False}, reasons=issues))
    return result


def document_dates(text: str) -> dict:
    pattern = r"(?:[A-Za-z]+\s+\d{1,2},\s*\d{4}|\d{1,2}\s+[A-Za-z]+\s+\d{4})"
    dated = re.findall(r"This\s+(?:Key Information Memorandum(?:\s*\(KIM\))?|Scheme Information Document(?:\s*\([^)]*\))?)\s+is\s+dated\s*(" + pattern + r")", text, re.I)
    if not dated:
        dated = re.findall(r"Date\s*:\s*(" + pattern + r")", text, re.I)
    publication = sorted({d for value in dated if (d := iso_date(re.sub(r",\s*", ", ", value)))})
    # Circulars print their own issue date beside the reference number, before historical citations.
    if not publication and "CIRCULAR" in text[:500]:
        first = re.search(pattern, text[:650])
        publication = [iso_date(first.group())] if first and iso_date(first.group()) else []
    effective = re.findall(r"(?:with effect from|effective from|take effect from)\s*(?:\w+,\s*)?(" + pattern + r")", text, re.I)
    mentioned = sorted({d for value in effective if (d := iso_date(re.sub(r",\s*", ", ", value)))})
    return {"document_date": publication[0] if len(publication) == 1 else None,
            "document_date_candidates": publication, "effective_dates": [] if re.search(r"This\s+(?:Key Information Memorandum|Scheme Information Document)\s+is\s+dated", text, re.I) else mentioned,
            "historical_effective_date_mentions": mentioned}


def document_schemes(text: str, identities_: list[dict]) -> list[str]:
    key = " " + name_key(text) + " "
    return [i["scheme_id"] for i in identities_ if " " + name_key(i["name"]) + " " in key]


def liquid_ladder(text: str) -> list[dict] | None:
    # The saved PDF may break each numeric cell over multiple lines; parse only a complete seven-column table.
    compact = re.sub(r"\s+", "", text)
    match = re.search(r"Day1Day2Day3Day4Day5Day6Day7", compact, re.I)
    if not match:
        return None
    tail = compact[match.end():]
    rates = re.findall(r"(\d+\.\d+)%", tail[:400])
    if len(rates) < 7:
        return None
    return [{"holding_day": day, "rate": decimal_value(rate), "unit": "percent", "basis": "redemption amount"} for day, rate in enumerate(rates[:7], 1)]


def quality_reasons(text: str, role: str) -> list[str]:
    reasons = []
    if re.search(r"XX\s*%|GST[^.\n]{0,40}\bXX\b", text, re.I):
        reasons.append("placeholder_gst")
    if re.search(r"category_info|nfo_risk|tax helper", text, re.I):
        reasons.append("excluded_research_metadata")
    if re.search(r"fund\s+[XY]\b|illustrative example|let us consider two", text, re.I):
        reasons.append("illustrative_fund_comparison")
    if role == "support" and re.search(r"\bintraday\b|\bF&O\b|\bfutures\b|\boptions trading\b", text, re.I):
        reasons.append("outside_release1_support_scope")
    return reasons


def conflicts(facts: list[dict]) -> list[dict]:
    groups: dict[tuple, list[dict]] = {}
    for item in facts:
        if item["disposition"] == "reviewable" and item["value"] is not None:
            key = (item["scheme_id"], item["field"], item["basis"], item["unit"], item["effective_date"], item["date_basis"])
            groups.setdefault(key, []).append(item)
    result = []
    for key, items in groups.items():
        values = {json.dumps(i["value"], sort_keys=True) for i in items}
        if len(values) > 1:
            result.append({"scheme_id": key[0], "field": key[1], "fact_ids": [i["fact_id"] for i in items],
                           "reason": "conflicting_values_same_basis_date" if key[4] else "snapshot_terms_need_version_review", "resolution": "pending"})
            for item in items:
                item["disposition"] = "quarantined"
                item["quality_reasons"].append(result[-1]["reason"])
    return result
