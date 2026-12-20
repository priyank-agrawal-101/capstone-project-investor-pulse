"""Render the researched candidate source inventory from captured evidence."""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/research"


def merge_acquisitions(root: Path, batches: list[Path], output: Path) -> dict:
    """Extend the single source inventory, preserving earlier attempts/selections."""
    path = root / "data/source-manifest.json"
    before = path.read_bytes()
    with (output / "source-manifest-before.json").open("xb") as stream:
        stream.write(before)
    manifest = json.loads(before)
    by_id = {s["source_id"]: s for s in manifest["source_records"]}
    eligible = {"identity_matched_fields", "scoped_nav_rows", "expense_rows_extracted", "answer_extracted", "pdf_selected_pages", "text_candidate"}
    for batch in batches:
        records = json.loads((batch / "records.json").read_text())
        for source in json.loads((batch / "sources.json").read_text()):
            id = source["source_id"]
            entry = by_id.setdefault(id, {k: source.get(k) for k in ("source_id", "url", "authority", "kind", "role", "title")})
            entry.setdefault("candidate_corpus", False)
            attempts = entry.setdefault("attempts", [])
            if not any(a.get("attempt_id") == source["attempt_id"] for a in attempts):
                attempts.append(source)
            entry.setdefault("acquisition_batches", [])
            name = str(batch.relative_to(root))
            if name not in entry["acquisition_batches"]:
                entry["acquisition_batches"].append(name)
            successful = source["status"] == "fetched" and source.get("extraction_status") in eligible
            entry["latest_acquisition_status"] = source.get("extraction_status", source["status"])
            entry["admission"] = "pending; acquisition does not activate knowledge"
            if successful:
                record = next((r for r in records if r["source_id"] == id), {})
                entry.update(candidate_corpus=True, latest_candidate_snapshot=source.get("snapshot_path"),
                             latest_candidate_record=name + f"/records.json#/{records.index(record)}" if record else None)
                entry.setdefault("citation_url", source.get("citation_url") or source.get("canonical_url") or source.get("resolved_url") or source["url"])
                entry.setdefault("selected_title", source.get("title") or record.get("title") or source["kind"])
                entry.setdefault("candidate_group", "P1 official acquisition")
            # A failed refresh never clears an earlier candidate/source pointer.
    manifest["source_records"] = list(by_id.values())
    manifest["official_candidate_sources"] = len({s.get("citation_url", s["url"]).split("#")[0].rstrip("/") for s in by_id.values() if s.get("candidate_corpus")})
    manifest["status"] = "official research/acquisition candidate inventory; reviewer admission remains separate"
    temporary = path.with_suffix(".json.tmp")
    with temporary.open("x") as stream:
        json.dump(manifest, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    os.replace(temporary, path)
    with (output / "source-manifest-after.json").open("xb") as stream:
        stream.write(path.read_bytes())
    return manifest


def read(name):
    return json.loads((DATA / name).read_text())


def main():
    attempts = read("source-manifest.json")["sources"] + read("followup-source-probes.json")["sources"]
    attempts += read("help-selected-followup.json")["sources"] + read("kyc-pdf-evidence.json")["sources"]
    attempts += [x["source"] for x in read("scheme-alias-probes.json")]
    followup = read("claude-review-followup.json") if (DATA / "claude-review-followup.json").exists() else {}
    attempts += followup.get("sources", [])
    additions = read("additional-resources.json") if (DATA / "additional-resources.json").exists() else {}
    attempts += additions.get("sources", [])
    by_id = {}
    for row in attempts:
        identifier = row["source_id"]
        if identifier not in by_id:
            by_id[identifier] = {k: row.get(k) for k in ["source_id", "url", "authority", "kind", "role", "title"]}
            by_id[identifier]["attempts"] = []
        by_id[identifier]["attempts"].append({k: row.get(k) for k in ["checked_at", "status", "http_status", "extraction_status", "error_type", "sha256", "bytes", "resolved_url", "canonical_url", "source_effective_date"]})
    selections = []
    for f in read("funds.json"):
        selections.append({"source_id": f["source_id"], "title": f["scheme_name"], "citation_url": f["source_url"],
                           "group": "Fund snapshots", "effective_date": f["nav_date"]})
        amc = f.get("amc_corroboration", {})
        if amc.get("identity_matches"):
            selections.append({"source_id": amc["source_id"], "title": f["scheme_name"], "citation_url": amc["url"],
                               "group": "AMC corroboration", "effective_date": amc["facts"].get("navDate")})
    amfi_url = "https://portal.amfiindia.com/spages/NAVAll.txt"
    selections.append({"source_id": "src_" + hashlib.sha256(amfi_url.encode()).hexdigest()[:12], "title": "AMFI NAV feed",
                       "citation_url": amfi_url, "group": "NAV identity validation", "effective_date": "Per record"})
    for a in read("help-articles-final.json"):
        if a["release1_eligible"]:
            selections.append({"source_id": a["source_id"], "title": a["title"], "citation_url": a["url"],
                               "group": "Platform support", "effective_date": a["publisher_date"]})
    for a in read("official-education.json"):
        if a["url"].endswith("/kyc") or a["url"].endswith(".pdf"):
            continue
        selections.append({"source_id": a["source_id"], "title": a.get("title", "Official education"), "citation_url": a["url"],
                           "group": "Official education", "effective_date": None})
    faq = next(x for x in read("kyc-pdf-evidence.json")["records"] if "SEBI-FAQs" in x["url"])
    selections.append({"source_id": faq["source_id"], "title": "SEBI FAQs on KYC norms, linked by AMFI",
                       "citation_url": faq["url"], "group": "Official education", "effective_date": "Publisher document; confirm currency before activation"})
    for item in selections:
        source = by_id[item["source_id"]]
        source.update(candidate_corpus=True, citation_url=item["citation_url"], selected_title=item["title"],
                      effective_date=item["effective_date"], candidate_group=item["group"])
    extra_ids = {x["source_id"] for x in selections}
    for row in followup.get("records", []):
        if row["source_id"] in extra_ids:
            continue
        selection = {"source_id": row["source_id"], "title": row.get("title") or "Official source", "citation_url": row["url"],
                     "group": "Official education", "effective_date": row.get("publisher_date")}
        selections.append(selection)
        by_id[row["source_id"]].update(candidate_corpus=True, citation_url=row["url"], selected_title=selection["title"],
                                        effective_date=selection["effective_date"], candidate_group=selection["group"])
    for row in followup.get("sources", []):
        if row.get("kind") == "expense_disclosure" and row["status"] == "fetched":
            # Cite the public disclosure page; retain the exact export URL in metadata.
            by_id[row["source_id"]].update(candidate_corpus=True, citation_url="https://www.amfiindia.com/ter-of-mf-schemes",
                                           selected_title="AMFI Direct Plan BER / TER export", candidate_group="Official education")
    for source in by_id.values():
        source.setdefault("candidate_corpus", False)
    # The original renderer must not erase later immutable P1 acquisitions.
    current_path = ROOT / "data/source-manifest.json"
    current = json.loads(current_path.read_text()) if current_path.exists() else {}
    selected_ids = {s["source_id"] for s in selections}
    for previous in current.get("source_records", []):
        if not previous.get("acquisition_batches"):
            continue
        id = previous["source_id"]
        if id not in by_id:
            by_id[id] = previous
        else:
            source = by_id[id]
            source["attempts"] += [a for a in previous["attempts"] if a.get("attempt_id")]
            source.update({k: v for k, v in previous.items() if k.startswith("latest_") or k in {"acquisition_batches", "admission"}})
            if previous.get("candidate_corpus"):
                source.update({k: previous[k] for k in ("candidate_corpus", "citation_url", "selected_title", "candidate_group") if k in previous})
        if previous.get("candidate_corpus") and id not in selected_ids:
            selections.append({"source_id": id, "title": previous.get("selected_title") or previous.get("title") or "Official candidate",
                               "citation_url": previous.get("citation_url", previous["url"]), "group": "P1 official acquisition", "effective_date": None})
            selected_ids.add(id)
    reference_sources = []
    for row in additions.get("records", []):
        reference_sources.append({"source_id": row["source_id"], "title": row.get("title", "Additional reference"),
                                  "url": row["url"], "admission": row.get("admission"), "scope": row.get("scope")})
        by_id[row["source_id"]].update(reference_scope=row.get("scope"), reference_admission=row.get("admission"))
    result = {"status": "researched candidate inventory; production activation and independent review pending",
              "date": "2026-12-20", "official_candidate_sources": len({s["citation_url"] for s in selections}),
              "source_records": list(by_id.values()), "additional_reference_sources": reference_sources,
              "external_writes_performed": False}
    (ROOT / "data/source-manifest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    target = ROOT / "docs/source-manifest"
    target.mkdir(parents=True, exist_ok=True)
    previous_text = (target / "README.md").read_text() if (target / "README.md").exists() else ""
    lines = ["# Source manifest", "", "Checked: 20 December 2026. This is the candidate URL inventory. Eligibility rules and unresolved source checks live in Research.", "",
             f"The candidate corpus contains **{result['official_candidate_sources']} distinct official citation URLs**. The machine-readable inventory also retains the exact AMFI export requests. Dates belong to individual records; a fetch date is not a financial effective date.", "",
             "[Machine-readable inventory](../../data/source-manifest.json) retains successful, failed, and partial access attempts. [Research](../research.md) explains eligibility and unresolved gaps.", ""]
    for heading in ("Submission inventory", "P1.1 acquisition"):
        section = re.search(r"(?ms)^## " + re.escape(heading) + r"\n.*?(?=^## |\Z)", previous_text)
        if section:
            lines += [section.group().rstrip(), ""]
    for group in ["Fund snapshots", "AMC corroboration", "NAV identity validation", "Platform support", "Official education", "P1 official acquisition"]:
        lines += ["## " + group, "", "| Source | Effective date |", "| --- | --- |"]
        for item in selections:
            if item["group"] == group:
                title = item["title"].replace("|", " / ")
                date = item["effective_date"] or "Not published; last checked recorded"
                lines.append(f"| [{title}]({item['citation_url']}) | {date} |")
        lines.append("")
    if reference_sources:
        lines += ["## Additional scoped references", "", "| Reference | Admission / scope |", "| --- | --- |"]
        labels = {
            "scheme_document": "Scheme-specific reference; not yet admitted to the selected fund facts",
            "security_guidance": "Selected security background; not mutual-fund fee authority",
            "learning_channel": "Optional learning links; content review required",
            "institutional_contacts": "Official contact reference; phone discrepancy retained",
        }
        for row in reference_sources:
            label = labels.get(by_id[row["source_id"]].get("kind"), row["admission"])
            lines.append(f"| [{row['title']}]({row['url']}) | {label} |")
        lines += ["", "These references do not automatically expand the selected fund roster or become authority for unrelated claims. [Research](../research.md#additional-resources) owns applicability.", ""]
    lines += ["## Feedback and learning references", "",
              "- [Google Play Groww reviews](https://play.google.com/store/apps/details?id=com.nextbillion.groww&hl=en_IN); [collection evidence](../../data/research/review-manifest.json) owns counts, windows, filtering, and coverage.",
              "- [Mutual Funds with Groww](https://www.youtube.com/channel/UCbWW7i7KnwQfqp6HFg1diFw): optional learning links; videos do not replace written factual citations.",
              "- [Dataset discovery evidence](../../data/research/reference-probes.json): Kaggle/Hugging Face candidates are historical research material. Community sources do not establish fund facts or pulse counts.", "",
              "Source eligibility, expense basis, and excluded material are explained once in [research](../research.md). This document is the URL inventory.", ""]
    (target / "README.md").write_text("\n".join(lines))
    print(json.dumps({"official_candidate_sources": result["official_candidate_sources"], "source_records": len(by_id)}))


if __name__ == "__main__":
    main()
