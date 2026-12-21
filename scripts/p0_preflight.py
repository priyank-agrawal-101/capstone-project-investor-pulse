"""Independent, isolated capability checks. No model generation or external writes."""
from __future__ import annotations

import importlib.metadata
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from typing import TypedDict
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from p0_assets import Assets, load, sha256

PACKAGES = ("langgraph", "langgraph-checkpoint", "langgraph-checkpoint-sqlite", "groq", "mcp", "fastapi", "pydantic", "uvicorn")


class CheckpointState(TypedDict):
    fixture_id: str
    prepared: int
    completed: bool


@contextmanager
def no_tracing():
    names = ("LANGCHAIN_TRACING", "LANGCHAIN_TRACING_V2", "LANGSMITH_TRACING")
    previous = {name: os.environ.get(name) for name in names}
    try:
        for name in names:
            os.environ[name] = "false"
        yield
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def graph_probe() -> dict:
    with no_tracing():
        return _graph_probe()


def _graph_probe() -> dict:
    from langgraph.checkpoint.sqlite import SqliteSaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Command, interrupt

    def prepare(state):
        return {"prepared": state["prepared"] + 1}

    def finish(state):
        decision = interrupt({"fixture_id": state["fixture_id"], "stage": "safe_local_preflight"})
        return {"completed": decision == "resume-fixture"}

    builder = StateGraph(CheckpointState)
    builder.add_node("prepare", prepare)
    builder.add_node("finish", finish)
    builder.add_edge(START, "prepare")
    builder.add_edge("prepare", "finish")
    builder.add_edge("finish", END)
    config = {"configurable": {"thread_id": "p0-labelled-fixture"}, "recursion_limit": 8}
    with tempfile.TemporaryDirectory(prefix="investorpulse-p0-graph-") as directory:
        path = str(Path(directory) / "checkpoints.sqlite")
        with SqliteSaver.from_conn_string(path) as saver:
            first = builder.compile(checkpointer=saver).invoke({"fixture_id": "p0-fixture", "prepared": 0, "completed": False}, config)
        # New connection and compiled graph simulate process reconstruction.
        with SqliteSaver.from_conn_string(path) as saver:
            graph = builder.compile(checkpointer=saver)
            saved = graph.get_state(config)
            result = graph.invoke(Command(resume="resume-fixture"), config)
        checks = {"interrupted": bool(first.get("__interrupt__")), "checkpoint_reopened": saved.values.get("prepared") == 1,
                  "resumed": result.get("completed") is True, "completed_stage_not_repeated": result.get("prepared") == 1}
    return {"status": "passed" if all(checks.values()) else "failed", "checks": checks,
            "scope": "synthetic synchronous SQLite graph, separate store; not the P2/P3 graphs"}


def storage_probe(root: Path) -> dict:
    from fastapi.testclient import TestClient
    from investorpulse.api import create_app
    from investorpulse.config import Settings
    from investorpulse.corpus import Corpus
    from investorpulse.domain import Ask
    from investorpulse.questions import Questions
    from investorpulse.store import Store
    import uuid

    with tempfile.TemporaryDirectory(prefix="investorpulse-p0-store-") as directory:
        path = Path(directory) / "app.sqlite"
        empty = Path(directory) / "empty-research"
        empty.mkdir()
        store = Store(path)
        questions = Questions(store, Corpus(store, empty))
        owner = str(uuid.uuid4())
        request = Ask(text="What are the general KYC requirements?", key=str(uuid.uuid4()))
        question = questions.ask(owner, request)
        with store.connection() as db:
            db.execute("UPDATE jobs SET state='running',lease_until=1")
        restarted = Store(path)
        recovered = Questions(restarted, Corpus(restarted, empty))
        worked = recovered.work_once()
        replay = recovered.ask(owner, request)
        with restarted.connection() as db:
            jobs = db.execute("SELECT state,count(*) FROM jobs GROUP BY state").fetchall()
            question_count = db.execute("SELECT count(*) FROM questions").fetchone()[0]
            version = db.execute("PRAGMA user_version").fetchone()[0]
            app_tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        checks = {"schema_reopened": version == 5, "expired_lease_recovered": worked and jobs[0]["state"] == "completed",
                  "replay_same_question": replay.id == question.id and question_count == 1,
                  "no_checkpoint_tables_in_app_store": "checkpoints" not in app_tables, "no_second_job": len(jobs) == 1 and jobs[0][1] == 1}
        settings = Settings(path, empty, "p0-fixture-proxy-token-" + "x" * 40)
        app = create_app(settings)
        with TestClient(app) as client:
            import time
            deadline = time.monotonic() + 5
            while client.get("/readyz").status_code != 200 and time.monotonic() < deadline:
                time.sleep(0.05)
            checks["managed_worker_started"] = client.get("/readyz").status_code == 200
            health = client.get("/healthz")
            checks["health_no_generation"] = health.status_code == 200 and health.json().get("model_drafting") is False
            checks["private_read_denied"] = client.get("/internal/dashboard").status_code == 401
        bad = Path(directory) / "future.sqlite"
        with sqlite3.connect(bad) as db:
            db.execute("PRAGMA user_version=999")
        try:
            Store(bad)
            checks["unsupported_migration_denied"] = False
        except RuntimeError:
            checks["unsupported_migration_denied"] = True
    return {"status": "partial" if all(checks.values()) else "failed", "local_status": "passed" if all(checks.values()) else "failed", "checks": checks,
            "scope": "isolated application store + managed local worker; no source admission/import", "remaining":
            ["Weekly recovery and fenced response acceptance have separate P2/P3 checks", "Hosted volume and backup/redeploy not verified"]}


def safe_probe(function, *args) -> dict:
    try:
        return function(*args)
    except Exception as error:
        # Do not persist exception messages: SDK errors can carry credentials/payloads.
        return {"status": "failed", "error_type": type(error).__name__}


def environment(root: Path) -> dict:
    result = os.environ.copy()
    path = root / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                result.setdefault(key.strip(), value.strip().strip("\"'"))
    return result


def runtime() -> dict:
    versions = {}
    for package in PACKAGES:
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None
    result = subprocess.run([sys.executable, "-m", "pip", "check"], capture_output=True, timeout=30)
    ready = sys.version_info[:2] == (3, 13) and all(versions.values()) and result.returncode == 0
    checkpoint = safe_probe(graph_probe)
    return {"status": "failed" if checkpoint["status"] == "failed" else "passed" if ready else "blocked", "python": sys.version.split()[0], "packages": versions,
            "dependency_consistency": result.returncode == 0, "checkpoint_resume": checkpoint}


def provider(env: dict, root: Path) -> dict:
    # P0 reports missing gateway/access honestly; importing the SDK is not model acceptance.
    return {"status": "blocked", "provider": "Groq", "candidate_model": "openai/gpt-oss-120b",
            "credential_configured": bool(env.get("GROQ_API_KEY")), "gateway_implemented": False,
            "checks": {name: "not_executed" for name in ("exact_model_access", "structured_output", "allowed_tools", "safe_errors", "usage_reporting", "verified_quota")},
            "account_day_ceiling": {"model_calls": 0, "tokens": 0, "mode": "disabled until verified quota and gateway"},
            "reasons": ["Application provider gateway pending P2", "No verified model/quota capability result"],
            "model_calls": 0, "enables": "P2 live-model acceptance; does not block official data preparation"}


def http_status(url: str) -> dict:
    request = Request(url, headers={"User-Agent": "InvestorPulse-P0-read-only-preflight"})
    try:
        with urlopen(request, timeout=10) as response:
            return {"status": "observed", "http_status": response.status}
    except HTTPError as error:
        return {"status": "observed", "http_status": error.code}
    except (URLError, TimeoutError, OSError):
        return {"status": "unavailable", "reason": "bounded read failed"}


def workspace(assets: Assets, env: dict, network: bool) -> dict:
    historical = assets.read("integration-health", {})
    # Only these previously researched endpoints; never send a token on redirects.
    urls = [p["url"] for p in historical.get("probes", [])
            if p["url"] in ("https://google-workspace-mcp-production-2af8bdc2.up.railway.app/readyz",
                            "https://google-workspace-mcp-production-2af8bdc2.up.railway.app/mcp")]
    return {"status": "blocked", "credential_configured": bool(env.get("INVESTORPULSE_MCP_TOKEN")),
            "transport_reads": [{"url": url, **http_status(url)} for url in urls] if network else [],
            "authenticated_schema_discovery": "not_executed", "forced_previews": "not_executed", "external_writes": 0,
            "reason": "Authenticated Workspace tool connector/target configuration unavailable; HTTP reachability does not prove tool/Google access"}


def hosting(root: Path, env: dict, network: bool = False) -> dict:
    docker = (root / "backend/Dockerfile").read_text()
    config = (root / "backend/src/investorpulse/config.py").read_text()
    session = (root / "frontend/src/lib/session.ts").read_text()
    proxy = (root / "frontend/src/app/api/[...path]/route.ts").read_text()
    checks = {"dockerfile_exists": True, "entrypoint_platform_port": 'os.environ.get("PORT"' in (root / "backend/src/investorpulse/serve.py").read_text(),
              "persistent_app_path": "/data/investorpulse/app.sqlite" in docker, "database_path_configurable": "INVESTORPULSE_DB_PATH" in config,
              "proxy_server_credential": "INVESTORPULSE_PROXY_TOKEN" in proxy,
              "http_only_session": "httpOnly: true" in session, "production_secure_cookie": 'NODE_ENV === "production"' in session,
              "frontend_node22_contract": load(root / "frontend/package.json")["engines"]["node"] == ">=22 <23",
              "private_seed_not_copied": "data/private" not in docker and "google_play-reviews" not in docker}
    railway = {}
    if network and shutil.which("railway"):
        for name, command in (("account_access", "whoami"), ("linked_project", "status")):
            try:
                result = subprocess.run(["railway", command, "--json"], cwd=root, env=env, capture_output=True, timeout=10)
                railway[name] = "verified" if result.returncode == 0 else "blocked"
            except (OSError, subprocess.TimeoutExpired):
                railway[name] = "unavailable"
    node_version = None
    if shutil.which("node"):
        result = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=10)
        value = result.stdout.strip()
        node_version = value if value.startswith("v") and all(c in "v0123456789." for c in value) else None
    return {"status": "blocked", "local_configuration_checks": checks,
            "node_version": node_version, "railway_read_only_checks": railway,
            "tools_available": {name: bool(shutil.which(name)) for name in ("node", "npm", "docker", "railway", "vercel")},
            "credentials_configured": {name: bool(env.get(name)) for name in ("RAILWAY_TOKEN", "VERCEL_TOKEN")},
            "hosted_volume_scheduler_proxy": "not_executed", "deployment_performed": False,
            "reasons": ["Hosted volume/scheduler/frontend acceptance not executed", "Docker engine/build unavailable" if not shutil.which("docker") else "Docker build acceptance pending P4",
                        "Separate deployed checkpoint path, single replica/scheduler and restart proof pending", "Current image includes only existing fund/Help/video subset; future P1 corpus not yet included"]}


def seed(assets: Assets) -> dict:
    manifest = assets.read("seed-candidate-manifest", {})
    week = manifest.get("week", {})
    checks = {"safe_manifest_present": bool(manifest), "raw_identity_fields_absent": manifest.get("raw_identity_fields") is False,
              "hash_recorded": len(manifest.get("sha256", "")) == 64, "explicit_ist_period": week.get("timezone") == "Asia/Kolkata" and bool(week.get("end_exclusive"))}
    path = assets.research / "seed-candidate-manifest.json"
    return {"status": "blocked", "manifest_checks": checks, "manifest_sha256": sha256(path) if path.exists() else None,
            "candidate_records": manifest.get("records"), "period": week, "privacy_context_source_use_public_reuse": "pending human review",
            "private_rows_read": False, "activated": False, "reason": "Safe metadata/preparation does not authorize import or public quote reuse"}


def preflight(root: Path, network: bool = False) -> dict:
    assets, env = Assets(root), environment(root)
    return {"runtime": safe_probe(runtime), "storage_worker": safe_probe(storage_probe, root),
            "provider": safe_probe(provider, env, root), "workspace_mcp": safe_probe(workspace, assets, env, network),
            "hosting": safe_probe(hosting, root, env, network), "feedback_seed": safe_probe(seed, assets)}
