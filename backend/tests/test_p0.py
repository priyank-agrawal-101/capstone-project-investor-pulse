"""P0 must preserve evidence and distinguish candidate/admitted/blocked states."""
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import uuid
import sys

import pytest

from investorpulse.store import Store, digest
from p0_assets import Assets, admissions
from p0_audit import ROOT, collect, main
from p0_coverage import fund_rows
from p0_preflight import graph_probe, preflight, provider, seed, storage_probe


@pytest.fixture
def assets(tmp_path):
    (tmp_path / "data/research").mkdir(parents=True)
    names = ("funds", "fund-expenses", "amfi-matches", "scheme-alias-probes")
    for name in names:
        (tmp_path / f"data/research/{name}.json").write_bytes((ROOT / f"data/research/{name}.json").read_bytes())
    (tmp_path / "data/source-manifest.json").write_bytes((ROOT / "data/source-manifest.json").read_bytes())
    return Assets(tmp_path)


def update(assets, name, mutate):
    data = assets.read(name)
    mutate(data)
    (assets.research / (name + ".json")).write_text(json.dumps(data))


def test_exact_identity_and_dates_required_for_nav(assets):
    before = fund_rows(assets, {})
    id = assets.read("funds")[0]["search_id"]
    assert next(r for r in before if r["id"] == id + ":nav")["status"] == "supported"
    update(assets, "amfi-matches", lambda d: d["matches"][0]["amfi_record"].update({"Date": "17-Dec-2026"}))
    after = fund_rows(assets, {})
    assert next(r for r in after if r["id"] == id + ":nav")["status"] == "ambiguous"
    update(assets, "amfi-matches", lambda d: d["matches"][0]["amfi_record"].update({"Plan": "Regular Plan"}))
    assert next(r for r in fund_rows(assets, {}) if r["id"] == id + ":identity")["status"] == "ambiguous"


def test_official_growth_label_variants_do_not_create_false_ambiguity(assets):
    rows = fund_rows(assets, {})
    assert sum(r["type"] == "scheme" and r["status"] == "supported" for r in rows) == 30
    assert next(r for r in rows if r["id"] == "groww-elss-tax-saver-fund-direct-growth:lock_in")["value"]["years"] == 3


def test_duplicate_expense_group_and_zero_are_distinct(assets):
    update(assets, "fund-expenses", lambda d: d["records"].append(copy.deepcopy(d["records"][0])))
    id = assets.read("funds")[0]["search_id"]
    rows = fund_rows(assets, {})
    assert next(r for r in rows if r["id"] == id + ":ber")["status"] == "missing"
    update(assets, "funds", lambda d: d[0].update({"min_investment_amount": 0, "sip_allowed": False}))
    rows = fund_rows(assets, {})
    assert next(r for r in rows if r["id"] == id + ":min_investment_amount")["value"] == 0
    assert next(r for r in rows if r["id"] == id + ":sip_allowed")["status"] == "supported"


def test_manifest_roster_prevents_silent_deleted_scheme(assets):
    update(assets, "funds", lambda d: d.pop())
    rows = fund_rows(assets, {})
    assert len([r for r in rows if r["type"] == "scheme"]) == 30
    assert any("no normalized fund record" in " ".join(r.get("gaps", [])) for r in rows)


def test_null_lockin_and_liquid_boundary_remain_gaps(assets):
    rows = fund_rows(assets, {})
    first = assets.read("funds")[0]["search_id"]
    assert next(r for r in rows if r["id"] == first + ":lock_in")["status"] == "missing"
    liquid = next(r for r in rows if r["id"] == "groww-liquid-fund-direct-growth:exit_load")
    assert liquid["status"] == "ambiguous"
    assert any("day-seven" in g for g in liquid["gaps"])


def test_failed_refresh_keeps_valid_acquisition_hash(assets):
    source = next(iter(assets.sources.values()))
    before = assets.reference(source["source_id"])
    source["attempts"].append({"status": "failed", "http_status": 403, "sha256": None})
    after = assets.reference(source["source_id"])
    assert after["snapshot_sha256"] == before["snapshot_sha256"]
    assert after["captured"] is True and after["latest_attempt_status"] == "failed"


def test_http200_shell_does_not_replace_extractable_evidence(assets):
    source = next(s for s in assets.sources.values() if s["kind"] == "fund_snapshot")
    before = assets.reference(source["source_id"])
    source["attempts"].append({"status": "fetched", "http_status": 200, "extraction_status": "html_shell", "sha256": "0" * 64})
    after = assets.reference(source["source_id"])
    assert after["snapshot_sha256"] == before["snapshot_sha256"] and after["extractable"]


def test_admission_requires_matching_current_version_and_event(tmp_path):
    path = tmp_path / "app.sqlite"
    store = Store(path)
    value = {"active": False, "kind": "fund", "source": {"id": "fixture"}, "facts": {}, "field_sources": {}}
    hash_ = digest(value)
    with store.connection() as db:
        db.execute("INSERT INTO knowledge VALUES(?,?,?)", ("fixture", json.dumps(value | {"active": True}), hash_))
    assert admissions(path)[0]["fixture"]["state"] == "active_without_matching_audit"
    with store.connection() as db:
        store.event(db, "source_admitted", "fixture", {"source_hash": hash_})
    assert admissions(path)[0]["fixture"]["state"] == "admitted"
    with store.connection() as db:
        db.execute("UPDATE knowledge SET data=?", (json.dumps(value | {"active": True, "facts": {"nav": "1"}}),))
    assert admissions(path)[0]["fixture"]["state"] == "stale"


def test_audit_preserves_inputs_and_never_reads_private_exports(monkeypatch, tmp_path):
    paths = [ROOT / "evals/datasets/data-retrieval-cases.json", ROOT / "evals/datasets/expense-basis-cases.json", ROOT / "data/source-manifest.json"]
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    original = Path.read_text

    def guarded(path, *args, **kwargs):
        assert path.name != ".env" and "google_play-reviews" not in path.name and "private" not in path.parts
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", guarded)
    data = collect(ROOT, tmp_path / "absent.sqlite")
    ids = [r["id"] for r in data["coverage"]["rows"]]
    assert len(ids) == len(set(ids))
    assert data["coverage"]["roster"]["valid"]
    assert data["store"]["status"] == "not_observed"
    assert {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths} == before
    assert len(data["evals"]["groups"]) == 8
    assert all(r["present"] == (ROOT / r["path"]).exists() for r in data["evals"]["scheduled_datasets"])
    assert len(data["evals"]["scheduled_datasets"]) == 3


def test_local_checkpoint_resume_and_worker_recovery():
    assert graph_probe()["status"] == "passed"
    result = storage_probe(ROOT)
    assert result["local_status"] == "passed" and result["status"] == "partial", result


def test_provider_no_secret_or_fabricated_quota(tmp_path):
    token = uuid.uuid4().hex
    result = provider({"GROQ_API_KEY": token}, tmp_path)
    assert token not in json.dumps(result)
    assert result["status"] == "blocked" and result["model_calls"] == 0
    assert result["account_day_ceiling"]["model_calls"] == 0


def test_offline_preflight_makes_no_network_calls(monkeypatch):
    def denied(*args, **kwargs):
        raise AssertionError("Offline preflight attempted network access")
    monkeypatch.setattr("p0_preflight.urlopen", denied)
    results = preflight(ROOT)
    assert results["workspace_mcp"]["transport_reads"] == []
    assert results["feedback_seed"]["private_rows_read"] is False
    assert results["hosting"]["deployment_performed"] is False


def test_preflight_failures_are_independent_and_error_text_is_private(monkeypatch):
    token = uuid.uuid4().hex
    def failed(*args):
        raise RuntimeError(token)
    monkeypatch.setattr("p0_preflight.runtime", failed)
    results = preflight(ROOT)
    assert results["runtime"] == {"status": "failed", "error_type": "RuntimeError"}
    assert results["storage_worker"]["local_status"] == "passed"
    assert token not in json.dumps(results)


def test_missing_seed_is_an_explicit_independent_blocker(assets):
    result = seed(assets)
    assert result["status"] == "blocked" and result["manifest_sha256"] is None
    assert not result["manifest_checks"]["safe_manifest_present"]


def test_existing_run_is_never_overwritten(monkeypatch, tmp_path):
    run = tmp_path / "data/audits/retained-run"
    run.mkdir(parents=True)
    original = uuid.uuid4().hex
    (run / "receipt.json").write_text(original)
    monkeypatch.setattr("p0_audit.ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["p0_audit.py", "--output-name", "retained-run"])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 2 and (run / "receipt.json").read_text() == original
