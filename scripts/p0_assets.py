"""Read-only research inventory and safe application-admission projection."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit


def load(path: Path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(url: str) -> str:
    parsed = urlsplit(url)
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path.rstrip("/"), parsed.query, ""))


class Assets:
    def __init__(self, root: Path):
        self.root = root
        self.research = root / "data/research"
        self.manifest = load(root / "data/source-manifest.json", {})
        self.sources = {row["source_id"]: row for row in self.manifest.get("source_records", [])}

    def read(self, name: str, default=None):
        return load(self.research / (name + ".json"), default)

    def reference(self, source_id: str | None) -> dict:
        source = self.sources.get(source_id, {})
        attempts = source.get("attempts", [])
        valid = [a for a in attempts if a.get("status") == "fetched" and a.get("sha256")]
        unusable = {None, "missing_or_identity_mismatch", "html_shell", "no_answer", "error_page", "empty", "missing_answer", "not_extractable"}
        extracted = [a for a in valid if a.get("extraction_status") not in unusable]
        chosen = extracted[-1] if extracted else valid[-1] if valid else (attempts[-1] if attempts else {})
        extraction = chosen.get("extraction_status")
        return {
            "source_id": source_id,
            "manifest_pointer": f"data/source-manifest.json#/source_records/{list(self.sources).index(source_id)}" if source else None,
            "authority": source.get("authority"), "role": source.get("role"),
            "citation_url": source.get("citation_url", source.get("url")),
            "request_url": source.get("url"), "resolved_url": chosen.get("resolved_url"),
            "discovered": bool(source), "captured": bool(valid),
            "extraction_status": extraction,
            "extractable": extraction not in unusable and bool(valid),
            "snapshot_sha256": chosen.get("sha256"), "checked_at": chosen.get("checked_at"),
            "source_effective_date": chosen.get("source_effective_date"),
            "latest_attempt_status": attempts[-1].get("status") if attempts else "not_discovered",
            "attempts": attempts,
            "raw_snapshot_available": False,
        }

    def inventory(self) -> list[dict]:
        # Never read private review exports, identity keys, .env, or application input.
        paths = [self.root / "data/source-manifest.json"]
        paths += sorted(self.research.glob("*.json"))
        paths += sorted((self.root / "evals/datasets").glob("*.json"))
        paths += sorted((self.root / "scripts").glob("research_*.py"))
        paths += [self.root / "backend/src/investorpulse/corpus.py"]
        rows = []
        for path in paths:
            if path.is_symlink():
                raise ValueError("Symlinked audit input is not allowed")
            data = load(path) if path.suffix == ".json" else None
            rows.append({"path": str(path.relative_to(self.root)), "sha256": sha256(path),
                         "bytes": path.stat().st_size,
                         "schema_version": data.get("schema_version", "unversioned research schema") if isinstance(data, dict) else "unversioned research schema",
                         "shape": type(data).__name__ if data is not None else "python extractor",
                         "records": len(data) if isinstance(data, list) else None,
                         "handling": "safe metadata only" if "review" in path.name or "seed" in path.name else "official research / labelled evaluation"})
        return rows


def admissions(path: Path) -> tuple[dict, dict]:
    """Query only knowledge and source-admission events, never questions/reviews."""
    if not path.exists():
        return {}, {"status": "not_observed", "reason": "application store absent"}
    try:
        with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
            db.execute("PRAGMA query_only=ON")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            rows = db.execute("SELECT id,data,hash FROM knowledge").fetchall()
            events = db.execute("SELECT target,data FROM events WHERE kind='source_admitted'").fetchall()
        decisions = {(target, json.loads(value).get("source_hash")) for target, value in events}
        result = {}
        for id, value, hash_ in rows:
            data = json.loads(value)
            active = data.get("active") is True
            candidate_hash = hashlib.sha256(json.dumps(data | {"active": False}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            state = "stale" if candidate_hash != hash_ else "admitted" if active and (id, hash_) in decisions else "active_without_matching_audit" if active else "pending"
            result[id] = {"state": state,
                          "hash": hash_, "kind": data["kind"], "facts": data.get("facts", {}),
                          "field_sources": {k: {f: s.get(f) for f in ("id", "date", "date_basis", "checked_at", "url")} for k, s in data.get("field_sources", {}).items()},
                          "source_id": data.get("source", {}).get("id")}
        return result, {"status": "read_only", "schema_version": version, "knowledge_records": len(result)}
    except (sqlite3.Error, ValueError, KeyError):
        return {}, {"status": "blocked", "reason": "application admission schema unreadable"}
