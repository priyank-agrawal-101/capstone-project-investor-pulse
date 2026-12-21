"""Generate an immutable P0 coverage audit and independent capability receipt."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend/src"))

from p0_assets import Assets, admissions, load, sha256
from p0_coverage import backlog, fund_rows, passage_rows, summary
from p0_preflight import preflight

GROUP_TESTS = {
    "G01": ("partial_sources", "expense_source", "numeric_human_edit"),
    "G02": ("sensitive_input", "rephrased_identifiers", "private_identifier"),
    "G03": ("changed_review", "public_pulse"), "G04": ("human_edit", "public_pulse"),
    "G05": ("survives_restart", "concurrent_same_key", "import_rejects"),
    "G06": ("handoff", "owner_scope"), "G07": ("automatic_answer", "unadmitted_evidence", "human_edit"),
    "G08": ("owner_scope", "public_pulse", "reading_knowledge"),
}


def eval_inventory(root: Path) -> dict:
    paths = sorted((root / "backend/tests").glob("test_*.py"))
    tests = [(str(path.relative_to(root)), name) for path in paths for name in re.findall(r"^def (test_\w+)\(", path.read_text(), re.M)]
    frozen = []
    for name in ("data-retrieval-cases", "expense-basis-cases"):
        path = root / "evals/datasets" / (name + ".json")
        data = load(path, {})
        frozen.append({"path": str(path.relative_to(root)), "sha256": sha256(path), "cases": len(data.get("cases", [])),
                       "classification": "frozen project-authored historical baseline; no live/system qualification"})
    missing = []
    for name in ("system-golden-cases", "system-adversarial-cases", "system-edge-cases"):
        path = root / "evals/datasets" / (name + ".json")
        missing.append({"path": str(path.relative_to(root)), "present": path.exists(), "package": "P1–P3 case creation; P4.1 execution",
                        "contract": "docs/evaluation.md#golden-adversarial-and-edge-case-creation"})
    return {"frozen": frozen, "groups": {group: {"existing_fixture_tests": [path + "::" + name for path, name in tests if any(part in name for part in parts)],
            "qualification": "partial fixture coverage only; assembled dataset/harness and live/hosted cases pending"} for group, parts in GROUP_TESTS.items()},
            "scheduled_datasets": missing, "runner": {"path": "scripts/evaluate_system.py", "present": (root / "scripts/evaluate_system.py").exists(), "package": "P1–P3 implementation; P4.1 acceptance"}}


def collect(root: Path, store: Path) -> dict:
    assets = Assets(root)
    observed, store_receipt = admissions(store)
    rows = fund_rows(assets, observed) + passage_rows(assets, observed)
    funds = assets.read("funds", [])
    roster = {"expected": 30, "observed": len(funds), "unique_identities": len({f["identity"] for f in funds}),
              "amc_counts": dict(Counter(f["house"] for f in funds)),
              "valid": len(funds) == 30 and len({f["identity"] for f in funds}) == 30 and Counter(f["house"] for f in funds) == {"HDFC": 15, "Groww": 15}}
    sources = []
    for id in assets.sources:
        uses = [row for row in rows if any(ref.get("source_id") == id for ref in row.get("evidence", []))]
        sources.append(assets.reference(id) | {"coverage_rows": [r["id"] for r in uses],
            "scope_eligibility": "candidate_scoped" if any(r["status"] == "supported" and r.get("scope_eligible") is not False for r in uses) else "excluded" if uses and all(r["status"] == "excluded" for r in uses) else "requires_review_or_unmapped",
            "admission": "admitted" if any(r.get("admission", {}).get("state") == "admitted" for r in uses) else "pending_or_not_imported"})
    return {"coverage": {"schema_version": "p0.coverage.v1", "meaning": "supported = research candidate evidence, not admission/answer qualification",
                         "roster": roster, "summary": summary(rows), "rows": rows},
            "backlog": {"schema_version": "p0.backlog.v1", "items": backlog(rows)},
            "inventory": {"schema_version": "p0.inventory.v1", "files": assets.inventory(),
                          "sources": sources,
                          "excluded_inputs": ["data/private/*", "private review exports", ".env values", "application questions/reviews"],
                          "parser_assumptions": ["JSON records are unversioned; shape and hashes are recorded rather than inventing versions",
                              "Captured response hashes identify acquisition bytes; collectors did not retain raw responses",
                              "Normalized JSON snapshots and adverse runs are retained; raw byte reproduction still needs P1",
                              "Scope eligibility is passage/claim-specific; research flags do not grant admission",
                              "AMFI NSDL expense groups require unique Direct Plan/name/date joins, not invented ISIN keys",
                              "AMFI option labels Growth / Growth Option are normalized case-insensitively; Regular/IDCW remain excluded",
                              "Snapshot checked date does not establish a financial effective date or freshness SLA"]},
            "evals": eval_inventory(root), "store": store_receipt}


def write_json(directory: Path, name: str, value) -> None:
    with (directory / name).open("x") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def report(data: dict, checks: dict) -> str:
    coverage = data["coverage"]
    s = coverage["summary"]
    lines = ["# P0 audit receipt", "", "Research evidence and local capability checks; no candidate admission, model generation, seed activation, deployment or Google write.", "",
             f"- Roster: {coverage['roster']['observed']} records / {coverage['roster']['unique_identities']} unique identities; AMC split {coverage['roster']['amc_counts']}.",
             f"- Coverage: {s['rows']} rows; research dispositions {s['evidence_status']}.",
             f"- Admission dispositions (coverage rows): {s['admission']}.",
             f"- Read-only application observation: {data['store']}.",
             f"- Prioritized acquisition/review items: {len(data['backlog']['items'])}.", "",
             "`supported` means candidate research evidence, not active backend knowledge, complete procedure acceptance or live-agent qualification.", "",
             "## Independent preflight", "", "| Dependency | Result |", "| --- | --- |"]
    lines += [f"| {name} | {value.get('status')} |" for name, value in checks.items()]
    lines += ["", "## Next work", "", "1. P1: preserve field evidence/units/conditions; repair minimum/availability/lock-in import and unresolved fee boundaries.",
              "2. Acquire comparable primary AMC terms through official catalogs; retain denials and identity-only probes.",
              "3. Review exact versions through the protected source-admission path; this audit grants no admission.",
              "4. Review support/education applicability and test complete procedures/PDF locations; create missing system datasets/harness alongside implementation.",
              "5. Resolve provider gateway/quota, authenticated MCP/targets, hosting and seed-use blockers independently.", "",
              "## Evidence files", "", "- [Coverage matrix](coverage-matrix.json)", "- [Acquisition backlog](acquisition-backlog.json)",
              "- [Safe inventory](asset-inventory.json)", "- [Eval inventory](eval-inventory.json)", "- [Preflight](preflight.json)", "- [Corpus-build receipt](corpus-build-receipt.json)", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-name", required=True, help="New run name; existing output is never overwritten")
    parser.add_argument("--store", type=Path, default=ROOT / ".local/app.sqlite", help="Read-only application store")
    parser.add_argument("--network", action="store_true", help="Bounded unauthenticated reads of the two researched MCP endpoints")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", args.output_name):
        parser.error("Use a simple new run name, with no path components")
    directory = ROOT / "data/audits" / args.output_name
    if directory.exists():
        parser.error("Output already exists; use a new run name to preserve previous evidence")
    data = collect(ROOT, args.store)
    checks = preflight(ROOT, args.network)
    directory.mkdir(parents=True, exist_ok=False)
    for key, name in (("coverage", "coverage-matrix.json"), ("backlog", "acquisition-backlog.json"),
                      ("inventory", "asset-inventory.json"), ("evals", "eval-inventory.json")):
        write_json(directory, name, data[key])
    write_json(directory, "preflight.json", checks)
    receipt = {"schema_version": "p0.receipt.v1", "run": args.output_name, "created_at": datetime.now(timezone.utc).isoformat(),
               "code_hashes": {p.name: sha256(p) for p in Path(__file__).parent.glob("p0_*.py")},
               "input_hashes": {r["path"]: r["sha256"] for r in data["inventory"]["files"]},
               "configuration_hashes": {name: sha256(ROOT / name) for name in ("backend/requirements.txt", "backend/requirements.lock", "backend/Dockerfile", "backend/pyproject.toml", "backend/tests/test_p0.py")},
               "output_hashes": {p.name: sha256(p) for p in directory.glob("*.json")}, "roster": data["coverage"]["roster"],
               "P0_1": "passed" if data["coverage"]["roster"]["valid"] and data["store"]["status"] != "blocked" else "failed",
               "P0_2": "checks completed with explicit independent blockers" if not any(c.get("status") == "failed" for c in checks.values()) else "local failure; inspect preflight",
               "corpus_built_or_activated": False, "model_calls": 0, "external_writes": 0}
    write_json(directory, "corpus-build-receipt.json", receipt)
    (directory / "README.md").write_text(report(data, checks))
    print(json.dumps({"output": str(directory.relative_to(ROOT)), "P0_1": receipt["P0_1"], "preflight": {k: v["status"] for k, v in checks.items()}, "coverage": data["coverage"]["summary"]}))
    return 1 if receipt["P0_1"] == "failed" or any(c.get("status") == "failed" for c in checks.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
