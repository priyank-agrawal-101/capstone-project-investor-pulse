from contextlib import contextmanager
from pathlib import Path
import hashlib
import json
import sqlite3
import uuid
from .domain import DomainError, now


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class Store:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.connection() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1, 2, 3, 4, 5):
                raise RuntimeError("Unsupported application database version.")
            db.executescript("""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS knowledge(id TEXT PRIMARY KEY, data TEXT NOT NULL, hash TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS questions(id TEXT PRIMARY KEY, owner TEXT NOT NULL, caller_key TEXT NOT NULL,
                  hash TEXT NOT NULL, data TEXT NOT NULL, pending TEXT, created_at TEXT NOT NULL, UNIQUE(owner,caller_key));
                CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, question_id TEXT NOT NULL,
                  state TEXT NOT NULL, lease_until REAL NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS publications(id TEXT PRIMARY KEY, question_id TEXT NOT NULL,
                  version INTEGER NOT NULL, method TEXT NOT NULL, data TEXT NOT NULL, created_at TEXT NOT NULL,
                  UNIQUE(question_id,version,method));
                CREATE TABLE IF NOT EXISTS reviews(id TEXT PRIMARY KEY, data TEXT NOT NULL, date TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS imports(id TEXT PRIMARY KEY, hash TEXT UNIQUE NOT NULL, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS pulses(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, kind TEXT NOT NULL, target TEXT NOT NULL,
                  data TEXT NOT NULL, created_at TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS question_owner ON questions(owner,created_at);
                CREATE INDEX IF NOT EXISTS review_date ON reviews(date);
                CREATE TABLE IF NOT EXISTS source_snapshots(id TEXT PRIMARY KEY, hash TEXT NOT NULL, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS staged_import_coverage(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS corpus_candidates(id TEXT PRIMARY KEY, hash TEXT NOT NULL, data TEXT NOT NULL,
                  decision TEXT NOT NULL DEFAULT 'pending', review TEXT);
                CREATE TABLE IF NOT EXISTS corpus_builds(id TEXT PRIMARY KEY, hash TEXT NOT NULL, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS corpus_state(id INTEGER PRIMARY KEY CHECK(id=1), active TEXT);
                INSERT OR IGNORE INTO corpus_state VALUES(1,NULL);
                CREATE TABLE IF NOT EXISTS retired_evidence(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS question_signals(question_id TEXT PRIMARY KEY REFERENCES questions(id),
                  signal_key TEXT);
                INSERT OR IGNORE INTO question_signals SELECT id,json_extract(data,'$.signal_key') FROM questions;
                CREATE TABLE IF NOT EXISTS import_reviews(import_id TEXT NOT NULL REFERENCES imports(id),
                  review_id TEXT NOT NULL REFERENCES reviews(id), PRIMARY KEY(import_id,review_id));
                CREATE TABLE IF NOT EXISTS approved_explainers(id TEXT PRIMARY KEY, canonical_key TEXT NOT NULL,
                  version INTEGER NOT NULL, hash TEXT NOT NULL, data TEXT NOT NULL, status TEXT NOT NULL,
                  approval TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS workflow_runs(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS workflow_stages(id TEXT PRIMARY KEY, run_id TEXT NOT NULL, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS workflow_artifacts(id TEXT PRIMARY KEY, run_id TEXT NOT NULL, hash TEXT NOT NULL, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS usage_reservations(id TEXT PRIMARY KEY, run_id TEXT NOT NULL, day TEXT NOT NULL,
                  stage TEXT NOT NULL, tokens INTEGER NOT NULL, actual INTEGER, state TEXT NOT NULL, provider TEXT NOT NULL DEFAULT 'app');
                CREATE TABLE IF NOT EXISTS weekly_runs(id TEXT PRIMARY KEY, data TEXT NOT NULL, inputs TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS weekly_jobs(id TEXT PRIMARY KEY REFERENCES weekly_runs(id), state TEXT NOT NULL,
                  lease_until REAL NOT NULL DEFAULT 0, fence INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS weekly_assignments(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS weekly_batches(id TEXT PRIMARY KEY, run_id TEXT NOT NULL, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS weekly_schedule(id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS weekly_due(week TEXT PRIMARY KEY, run_id TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS explainer_candidates(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS scheduled_jobs(kind TEXT NOT NULL, due_key TEXT NOT NULL, state TEXT NOT NULL,
                  attempts INTEGER NOT NULL DEFAULT 0, next_attempt REAL NOT NULL DEFAULT 0, lease_until REAL NOT NULL DEFAULT 0,
                  result TEXT, last_error TEXT, updated_at TEXT NOT NULL, PRIMARY KEY(kind,due_key));
                CREATE TABLE IF NOT EXISTS scheduler_settings(kind TEXT PRIMARY KEY, enabled INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS staged_imports(id TEXT PRIMARY KEY, week TEXT, source_ref TEXT NOT NULL, sha256 TEXT NOT NULL,
                  row_count INTEGER NOT NULL, excluded INTEGER NOT NULL, csv TEXT NOT NULL, state TEXT NOT NULL, import_id TEXT,
                  created_at TEXT NOT NULL, UNIQUE(week,sha256));
                PRAGMA user_version=5;
            """)
            if db.execute("PRAGMA foreign_key_list(workflow_runs)").fetchall():
                db.execute("CREATE TABLE workflow_runs_v5(id TEXT PRIMARY KEY, data TEXT NOT NULL)")
                db.execute("INSERT INTO workflow_runs_v5 SELECT * FROM workflow_runs")
                db.execute("DROP TABLE workflow_runs")
                db.execute("ALTER TABLE workflow_runs_v5 RENAME TO workflow_runs")
            columns = {row[1] for row in db.execute("PRAGMA table_info(jobs)")}
            if "fence" not in columns:
                db.execute("ALTER TABLE jobs ADD COLUMN fence INTEGER NOT NULL DEFAULT 0")
            usage_columns={row[1] for row in db.execute("PRAGMA table_info(usage_reservations)")}
            if "provider" not in usage_columns:db.execute("ALTER TABLE usage_reservations ADD COLUMN provider TEXT NOT NULL DEFAULT 'app'")
        path.chmod(0o600)

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def event(db, kind: str, target: str, data: dict):
        db.execute("INSERT INTO events VALUES(?,?,?,?,?)", (str(uuid.uuid4()), kind, target, json.dumps(data), now()))

    def question(self, id: str, owner: str | None = None):
        with self.connection() as db:
            row = db.execute("SELECT * FROM questions WHERE id=?", (id,)).fetchone()
        if not row or (owner is not None and row["owner"] != owner):
            raise DomainError("NOT_FOUND", "Question not found.", 404)
        return row

    def items(self, table: str, limit: int = 100):
        if table not in {"questions", "knowledge", "pulses", "reviews"}:
            raise ValueError("Unsupported repository")
        with self.connection() as db:
            return [dict(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY rowid DESC LIMIT ?", (limit,))]
