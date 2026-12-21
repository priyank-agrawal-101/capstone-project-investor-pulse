"""Immutable prepared evidence, exact review decisions and atomic corpus activation."""
from collections import Counter
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
from pathlib import Path
import re
from urllib.parse import urlparse

from .domain import CandidateDecision, CorpusActivation, DomainError, EvidenceRetirement, Knowledge, Question, QuestionStatus, Source, now
from .privacy import OFFICIAL_EVIDENCE_HOSTS, sensitive
from .store import Store, digest
from .retrieval_terms import search_tokens

SCHEMA = "corpus.v1"
INDEX = {"algorithm": "scoped-bm25-v1", "k1": 1.2, "b": 0.75, "tokenizer": "support-aliases-v2"}
OFFICIAL_HOSTS = OFFICIAL_EVIDENCE_HOSTS
FIELDS = frozenset({"nav", "ber", "ter", "exit_load", "lock_in", "minimum_sip", "minimum_lumpsum", "minimum_application", "sip_allowed", "lumpsum_allowed"})
FAMILIES = ("KYC", "SIP/AutoPay", "MF payments", "MF redemption", "login", "statements/CAS")


def tokens(text: str) -> list[str]:
    return search_tokens(text)


def official(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname in OFFICIAL_HOSTS and not parsed.username and not parsed.password and parsed.port in (None, 443)


class CorpusVersions:
    def __init__(self, store: Store):
        self.store = store
        self._bundle_cache: dict[str, tuple[str, str, dict]] = {}

    def import_prepared(self, directory: Path, root: Path) -> dict:
        receipt = json.loads((directory / "receipt.json").read_text())
        if receipt["schema_version"] != "p1.preparation.v1":
            raise DomainError("INVALID_CORPUS", "Unsupported preparation schema.")
        values = {}
        for name, expected in receipt["output_hashes"].items():
            if Path(name).name != name:
                raise DomainError("INVALID_CORPUS", "Invalid preparation filename.")
            raw = (directory / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != expected:
                raise DomainError("HASH_MISMATCH", "Prepared evidence changed; rebuild preparation.", 409)
            values[name] = json.loads(raw)
        snapshots = {s["snapshot_id"]: s for s in values["sources.json"]}
        identities = {s["scheme_id"]: s for s in values["identities.json"]}
        if len(identities) != len(values["identities.json"]):
            raise DomainError("INVALID_IDENTITY", "Duplicate scheme identity.")
        documents = {d["source_id"]: d for d in values["documents.json"]}
        conflicts = values["conflicts.json"]
        prepared, privacy_excluded = [], []
        for role, records, id_key in (("fact", values["facts.json"], "fact_id"), (None, values["passages.json"], "passage_id")):
            for record in records:
                snapshot = snapshots.get(record["source_id"])
                if not snapshot:
                    raise DomainError("BROKEN_REFERENCE", "An evidence record has no snapshot.")
                scheme_ids = [record["scheme_id"]] if role == "fact" else record["scheme_ids"]
                if any(s not in identities for s in scheme_ids):
                    raise DomainError("INVALID_IDENTITY", "Evidence has an out-of-roster scheme.")
                candidate = {"id": record[id_key], "role": role or record["role"], "record": record,
                             "snapshot": snapshot, "identities": [identities[s] for s in scheme_ids],
                             "document": documents.get(record["source_id"]),
                             "conflicts": [c for c in conflicts if record.get("fact_id") in c["fact_ids"]],
                             "exclusions": record.get("quality_reasons", []), "preparation_hash": digest(receipt),
                             "parser": {"extractor": receipt["extractor_version"], "normalizer": receipt["normalizer_version"]}}
                if sensitive(record.get("text", "")):
                    # Never persist private text, even in a candidate or a rejection preview.
                    privacy_excluded.append({"id": record[id_key], "source_id": record["source_id"], "reason": "privacy_filter"})
                    continue
                prepared.append(candidate)
        for snapshot in snapshots.values():
            path = (root / snapshot["snapshot_path"]).resolve()
            if not path.is_relative_to(root.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != snapshot["sha256"]:
                raise DomainError("HASH_MISMATCH", "Source snapshot changed or is outside the corpus root.", 409)
        metadata = {"receipt": receipt, "coverage": values["coverage.json"], "gaps": values["gaps.json"],
                    "quarantine": values["quarantine.json"] + privacy_excluded, "conflicts": conflicts, "identities": list(identities.values())}
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            for snapshot in snapshots.values():
                self._immutable(db, "source_snapshots", snapshot["snapshot_id"], snapshot)
            for candidate in prepared:
                prior = db.execute("SELECT hash FROM corpus_candidates WHERE id=?", (candidate["id"],)).fetchone()
                if prior and prior["hash"] != digest(candidate):
                    raise DomainError("VERSION_CONFLICT", "Candidate identity already has different content; prepare a new revision.", 409)
                db.execute("INSERT OR IGNORE INTO corpus_candidates(id,hash,data) VALUES(?,?,?)", (candidate["id"], digest(candidate), json.dumps(candidate)))
            self._immutable(db, "source_snapshots", "preparation-" + digest(metadata), metadata)
            self.store.event(db, "corpus_prepared", digest(metadata), {"candidates": len(prepared), "snapshots": len(snapshots)})
        return {"candidates": len(prepared), "snapshots": len(snapshots), "preparation_hash": digest(metadata)}

    @staticmethod
    def _immutable(db, table, id, data):
        row = db.execute(f"SELECT hash FROM {table} WHERE id=?", (id,)).fetchone()
        if row and row["hash"] != digest(data):
            raise DomainError("VERSION_CONFLICT", "Immutable evidence identity changed.", 409)
        db.execute(f"INSERT OR IGNORE INTO {table} VALUES(?,?,?)", (id, digest(data), json.dumps(data)))

    def candidates(self, *, offset: int = 0, limit: int = 50, decision: str | None = None) -> list[dict]:
        with self.store.connection() as db:
            rows = db.execute("SELECT id,hash,data,decision FROM corpus_candidates WHERE (? IS NULL OR decision=?) ORDER BY id LIMIT ? OFFSET ?", (decision, decision, limit, offset)).fetchall()
        return [{"id": r["id"], "candidate_hash": r["hash"], "decision": r["decision"], "role": (c := json.loads(r["data"]))["role"],
                 "title": " / ".join(c["record"].get("heading_ancestry", [])) or c["record"].get("scheme_id", ""),
                 "field": c["record"].get("field"), "disposition": c["record"]["disposition"]} for r in rows]

    def preview(self, id: str) -> dict:
        with self.store.connection() as db:
            row = db.execute("SELECT * FROM corpus_candidates WHERE id=?", (id,)).fetchone()
        if not row:
            raise DomainError("NOT_FOUND", "Candidate not found.", 404)
        return {"candidate": json.loads(row["data"]), "candidate_hash": row["hash"], "decision": row["decision"], "review": json.loads(row["review"]) if row["review"] else None}

    @staticmethod
    def validate(candidate: dict, request: CandidateDecision):
        record, source = candidate["record"], candidate["snapshot"]
        if request.reviewer == 'scheduled_nav_policy' and (candidate['role'] != 'fact' or record.get('field') != 'nav' or request.currency != 'dated'):
            raise DomainError('INVALID_SCOPE', 'The scheduled policy can review only dated NAV facts.')
        if not request.reviewed or request.role != candidate["role"]:
            raise DomainError("REVIEW_REQUIRED", "Review the exact content and intended source role.")
        if request.decision == "exclude":
            return
        if record["disposition"] != "reviewable" or candidate["conflicts"] or candidate["exclusions"]:
            raise DomainError("EVIDENCE_UNCERTAIN", "Conflicting or quarantined evidence must remain excluded.", 409)
        if request.currency in {"uncertain", "superseded"}:
            raise DomainError("SOURCE_STALE", "Uncertain or superseded content cannot be admitted.")
        urls = [source.get("citation_url") or source["url"], source.get("resolved_url") or source["url"]]
        if not all(official(url) for url in urls):
            raise DomainError("SOURCE_BLOCKED", "Only explicitly approved official HTTPS hosts are supported.")
        if urlparse(urls[0]).hostname == 'assets-netstorage.growwmf.in' and source.get('discovered_from') not in {
            'https://www.growwmf.in/downloads', 'https://www.growwmf.in/downloads/kim',
            'https://www.growwmf.in/downloads/sid', 'https://www.growwmf.in/downloads/addendum'}:
            raise DomainError("SOURCE_BLOCKED", "AMC document assets require official download-catalog provenance.")
        if any(i["verification"] != "unique_code_isin_plan" or i["plan"] != "Direct" or i["option"] != "Growth" for i in candidate["identities"]):
            raise DomainError("INVALID_IDENTITY", "Evidence requires a unique Direct Growth identity.")
        effective = record.get("effective_date") or record.get("document_date")
        if request.currency == "dated" and not effective:
            raise DomainError("SOURCE_STALE", "A dated decision needs an explicit source or document date.")
        if request.currency == "snapshot" and (record.get("date_basis") == "effective" or candidate["document"]):
            raise DomainError("SOURCE_STALE", "A fetch date cannot replace an unresolved document/effective date.")
        if candidate["document"] and (not request.supersession_reviewed or candidate["document"].get("quality_reasons")):
            raise DomainError("SOURCE_STALE", "Document currency and applicable addenda need exact review.")
        if candidate["role"] == "fact":
            if record["field"] not in FIELDS or record.get("value") is None or record["availability"] == "unknown":
                raise DomainError("FACT_GAP", "Missing or unavailable values cannot be turned into facts.")
            if record["field"] in {"nav", "ber", "ter", "minimum_sip", "minimum_lumpsum", "minimum_application"}:
                try:
                    value = Decimal(record["value"])
                    if not value.is_finite() or value < 0 or not record["unit"]:
                        raise InvalidOperation()
                except (InvalidOperation, ValueError, TypeError):
                    raise DomainError("INVALID_FACT", "Numeric facts require finite decimals and explicit units.") from None
            if record["field"] in {"nav", "ber", "ter"} and request.currency != "dated":
                raise DomainError("SOURCE_STALE", "NAV and expenses require a verified disclosure date.")

    def decide(self, id: str, request: CandidateDecision, *, guard=None) -> dict:
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if guard:
                guard(db)
            row = db.execute("SELECT * FROM corpus_candidates WHERE id=?", (id,)).fetchone()
            if not row or row["hash"] != request.candidate_hash:
                raise DomainError("VERSION_CONFLICT", "Inspect the current candidate/hash.", 409)
            candidate = json.loads(row["data"])
            self.validate(candidate, request)
            if db.execute("SELECT 1 FROM retired_evidence WHERE id=?", (id,)).fetchone() and request.decision == "approve":
                raise DomainError("SOURCE_RETIRED", "Retired evidence requires a new reviewed revision.", 409)
            db.execute("UPDATE corpus_candidates SET decision=?,review=? WHERE id=?", (request.decision, request.model_dump_json(), id))
            if request.decision == "exclude" and row["decision"] == "approve" and (bundle := self.bundle(db=db)):
                self._invalidate(db, bundle)
            self.store.event(db, "candidate_" + request.decision, id, {"candidate_hash": row["hash"], "role": request.role, "currency": request.currency, "reviewer": request.reviewer})
        return self.preview(id)

    def active_id(self, db=None) -> str | None:
        if db is not None:
            return db.execute("SELECT active FROM corpus_state WHERE id=1").fetchone()[0]
        with self.store.connection() as connection:
            return self.active_id(connection)

    def bundle(self, id: str | None = None, db=None) -> dict | None:
        if db is None:
            with self.store.connection() as connection:
                return self.bundle(id, connection)
        id = id or self.active_id(db)
        if not id:
            return None
        row = db.execute("SELECT * FROM corpus_builds WHERE id=?", (id,)).fetchone()
        if not row:
            raise DomainError("INVALID_BUILD", "Corpus build integrity failed.", 409)
        raw_hash = hashlib.sha256(row["data"].encode()).hexdigest()
        cached = self._bundle_cache.get(id)
        if cached and cached[:2] == (row["hash"], raw_hash):
            return cached[2]
        bundle = json.loads(row["data"])
        if digest(bundle) != row["hash"]:
            raise DomainError("INVALID_BUILD", "Corpus build integrity failed.", 409)
        if len(self._bundle_cache) >= 2:
            self._bundle_cache.pop(next(iter(self._bundle_cache)))
        self._bundle_cache[id] = (row["hash"], raw_hash, bundle)
        return bundle

    @staticmethod
    def source(candidate: dict) -> Source:
        r, s = candidate["record"], candidate["snapshot"]
        effective = r.get("effective_date") or r.get("document_date")
        title = candidate["identities"][0]["name"] if candidate["identities"] else " / ".join(r.get("heading_ancestry", []))
        if candidate["role"] == "fact":
            field, value = r["field"], str(r["value"])
            label = {"nav": "NAV", "ber": "base expense ratio (BER)", "ter": "total expense ratio (TER)"}.get(field, field)
            rendered = "INR " + value if r["unit"] == "INR" else value + "%" if r["unit"] == "percent" else value
            text = f"{title}: {label} {rendered}."
        else:
            text = r["text"]
        return Source(id=candidate["id"], url=s.get("citation_url") or r.get("canonical_url") or s["url"],
                      date=effective or r["checked_at"][:10], checked_at=r["checked_at"], text=text,
                      date_basis="effective" if r.get('effective_date') else "document" if r.get('document_date') else "snapshot", snapshot_id=s["snapshot_id"], content_hash=s["sha256"],
                      location=r["location"], unit=r.get("unit"), conditions=r.get("conditions"))

    def build(self) -> dict:
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            candidates = [json.loads(r["data"]) | {"candidate_hash": r["hash"], "admission": json.loads(r["review"])} for r in db.execute("SELECT * FROM corpus_candidates WHERE decision='approve' AND id NOT IN (SELECT id FROM retired_evidence) ORDER BY id")]
            legacy = [json.loads(r["data"]) for r in db.execute("SELECT data FROM knowledge WHERE json_extract(data,'$.active')=1 ORDER BY id")]
            metadata = [json.loads(r["data"]) for r in db.execute("SELECT data FROM source_snapshots WHERE id LIKE 'preparation-%' ORDER BY id")]
            facts = [c for c in candidates if c["role"] == "fact"]
            passages = [c for c in candidates if c["role"] in {"support", "education", "scheme_terms"}]
            keys = [(f["record"]["scheme_id"], f["record"]["field"]) for f in facts]
            if len(keys) != len(set(keys)):
                raise DomainError("AMBIGUOUS_FACT", "Exclude competing field versions before building.", 409)
            if not candidates and not legacy:
                raise DomainError("EMPTY_CORPUS", "Admit a useful evidence subset before building.")
            identities = {i["scheme_id"]: i for m in metadata for i in m["identities"]}
            coverage = []
            for scheme in identities:
                coverage.append({"scheme_id": scheme, "fields": {field: "admitted" if (scheme, field) in keys else "gap" for field in sorted(FIELDS)},
                                 "primary_corroboration": next((r.get("primary_corroboration_gap") for m in metadata for r in m["coverage"] if r["scheme_id"] == scheme), None)})
            support = {family: "admitted" if any(family in p["record"]["topic_tags"] for p in passages) else "gap" for family in FAMILIES}
            topics = {tag for r in db.execute("SELECT data FROM corpus_candidates") for tag in json.loads(r["data"])["record"].get("topic_tags", [])}
            topic_coverage = {tag: "admitted" if any(tag in p["record"]["topic_tags"] for p in passages) else "gap" for tag in sorted(topics)}
            index = {p["id"]: dict(Counter(tokens(" ".join(p["record"]["heading_ancestry"]) + " " + p["record"]["text"]))) for p in passages}
            receipt = {"schema_version": SCHEMA, "created_at": now(), "base_version": self.active_id(db), "index_configuration": INDEX,
                       "counts_by_role": dict(Counter(c["role"] for c in candidates)), "legacy_count": len(legacy),
                       "legacy_counts_by_kind": dict(Counter(item["kind"] for item in legacy)), "topic_coverage": topic_coverage,
                       "candidate_hashes": {c["id"]: c["candidate_hash"] for c in candidates},
                       "source_hashes": {c["snapshot"]["snapshot_id"]: c["snapshot"]["sha256"] for c in candidates},
                       "preparation_hashes": [digest(m) for m in metadata], "scheme_coverage": coverage, "support_coverage": support,
                       "excluded_or_pending": dict(Counter(r["decision"] for r in db.execute("SELECT decision FROM corpus_candidates WHERE decision!='approve'"))),
                       "gaps": [g for m in metadata for g in m["gaps"]], "quarantine": [g for m in metadata for g in m["quarantine"]],
                       "conflicts": [g for m in metadata for g in m["conflicts"]], "model_calls": 0}
            bundle = {"receipt": receipt, "candidates": candidates, "legacy": legacy, "identities": identities,
                      "field_index": {scheme + ":" + field: c["id"] for (scheme, field), c in zip(keys, facts)}, "passage_index": index}
            id = "corpus-" + digest(bundle)
            self._immutable(db, "corpus_builds", id, bundle)
        return {"id": id, "build_hash": digest(bundle), "receipt": receipt}

    def builds(self) -> list[dict]:
        with self.store.connection() as db:
            active = self.active_id(db)
            return [{"id": r["id"], "build_hash": r["hash"], "active": r["id"] == active, "receipt": json.loads(r["data"])["receipt"]} for r in db.execute("SELECT * FROM corpus_builds ORDER BY rowid DESC LIMIT 20")]

    def items(self, bundle: dict, db=None) -> list[Knowledge]:
        retired = set()
        if db is not None:
            retired = {r[0] for r in db.execute("SELECT id FROM retired_evidence")}
            retired.update(r[0] for r in db.execute("SELECT id FROM corpus_candidates WHERE decision!='approve'"))
        items = {item["id"]: Knowledge.model_validate(item) for item in bundle["legacy"]}
        # A migrated scheme never falls back to old, less precise fields.
        schemes = {c["record"]["scheme_id"] for c in bundle["candidates"] if c["role"] == "fact"}
        for scheme in schemes:
            identity = bundle["identities"][scheme]
            facts = [c for c in bundle["candidates"] if c["role"] == "fact" and c["record"]["scheme_id"] == scheme and c["id"] not in retired]
            if not facts:
                items.pop(scheme, None)
                continue
            sources = {c["record"]["field"]: self.source(c) for c in facts}
            source = sources.get("nav") or next(iter(sources.values()))
            items[scheme] = Knowledge(id=scheme, kind="fund", title=identity["name"], topic="Fund facts", text=source.text, source=source, active=True,
                                      facts={c["record"]["field"]: str(c["record"]["value"]) for c in facts}, field_sources=sources)
        for c in bundle["candidates"]:
            if c["role"] not in {"support", "education"} or c["id"] in retired:
                continue
            r = c["record"]
            items[c["id"]] = Knowledge(id=c["id"], kind="faq", title=" / ".join(r["heading_ancestry"]), topic=", ".join(r["topic_tags"]), text=r["text"], source=self.source(c), active=True)
        return list(items.values())

    def sources(self, bundle: dict, db) -> dict[str, Source]:
        refs = {}
        for item in self.items(bundle, db):
            if item.kind not in {"fund", "faq"}:
                continue
            refs.update({s.id: s for s in [item.source, *item.field_sources.values()]})
        # Scheme-term passages are eligible only through their scoped evidence reader.
        retired = {r[0] for r in db.execute("SELECT id FROM retired_evidence")}
        retired.update(r[0] for r in db.execute("SELECT id FROM corpus_candidates WHERE decision!='approve'"))
        for c in bundle["candidates"]:
            if c["role"] == "scheme_terms" and c["id"] not in retired:
                refs[c["id"]] = self.source(c)
        return refs

    def _invalidate(self, db, bundle: dict):
        refs = self.sources(bundle, db)
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='approved_explainers'").fetchone():
            for row in db.execute("SELECT id,data FROM approved_explainers WHERE status='active'").fetchall():
                sources = [Source.model_validate(s) for s in json.loads(row['data']).get('sources', [])]
                if any(refs.get(s.id) != s for s in sources):
                    db.execute("UPDATE approved_explainers SET status='stale' WHERE id=?", (row['id'],))
                    self.store.event(db, 'explainer_stale', row['id'], {})
        for row in db.execute("SELECT id,data,pending FROM questions").fetchall():
            q = Question.model_validate_json(row["data"])
            changed = any(s.id not in refs or refs[s.id] != s for s in q.evidence)
            if q.reply and q.reply.method == 'automatic' and db.execute("SELECT 1 FROM sqlite_master WHERE name='workflow_artifacts'").fetchone():
                publication=db.execute("SELECT data FROM publications WHERE question_id=? AND method='automatic' ORDER BY rowid DESC LIMIT 1",(q.id,)).fetchone()
                artifact_hash=json.loads(publication['data']).get('release',{}).get('artifact_hash') if publication else None
                artifact=db.execute("SELECT data FROM workflow_artifacts WHERE run_id=? AND hash=?",(q.id,artifact_hash)).fetchone() if artifact_hash else None
                if artifact:
                    dependencies=[Source.model_validate(s) for s in json.loads(artifact['data']).get('dependencies',[])]
                    changed=changed or any(refs.get(s.id)!=s for s in dependencies)
            if q.reply and (q.reply.source.id not in refs or refs[q.reply.source.id] != q.reply.source):
                changed = True
            if changed:
                q.reply, q.evidence_stale = None, True
                q.evidence = []
                q.status, q.notice = QuestionStatus.NEEDS_REVIEW, "Supporting evidence changed or was retired. This answer needs a fresh review."
                db.execute("UPDATE questions SET data=?,pending=NULL WHERE id=?", (q.model_dump_json(), q.id))
                self.store.event(db, "answer_stale", q.id, {"corpus_version": self.active_id(db)})
            elif row["pending"]:
                from .domain import Reply
                pending = Reply.model_validate_json(row["pending"])
                if pending.source.id not in refs or refs[pending.source.id] != pending.source:
                    db.execute("UPDATE questions SET pending=NULL WHERE id=?", (q.id,))

    def activate(self, id: str, request: CorpusActivation, *, guard=None, superseded=()) -> dict:
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if guard:
                guard(db)
            row = db.execute("SELECT hash FROM corpus_builds WHERE id=?", (id,)).fetchone()
            if not row or row["hash"] != request.build_hash or self.active_id(db) != request.expected_active:
                raise DomainError("VERSION_CONFLICT", "Reload the build and active version before switching.", 409)
            bundle = self.bundle(id, db)
            for c in bundle["candidates"]:
                current = db.execute("SELECT hash,decision,review FROM corpus_candidates WHERE id=?", (c["id"],)).fetchone()
                if not current or current["hash"] != c["candidate_hash"] or current["decision"] != "approve" or json.loads(current["review"]) != c["admission"] or db.execute("SELECT 1 FROM retired_evidence WHERE id=?", (c["id"],)).fetchone():
                    raise DomainError("SOURCE_RETIRED", "A build dependency is no longer approved; create a new build.", 409)
                if bundle["receipt"]["source_hashes"].get(c["snapshot"]["snapshot_id"]) != c["snapshot"]["sha256"]:
                    raise DomainError("BROKEN_REFERENCE", "Build source integrity failed.", 409)
                snapshot = db.execute("SELECT data FROM source_snapshots WHERE id=?", (c["snapshot"]["snapshot_id"],)).fetchone()
                if not snapshot or json.loads(snapshot["data"]) != c["snapshot"]:
                    raise DomainError("BROKEN_REFERENCE", "Immutable snapshot reference changed.", 409)
            db.execute("UPDATE corpus_state SET active=? WHERE id=1", (id,))
            for old, retirement in superseded:
                candidate = db.execute('SELECT hash,data FROM corpus_candidates WHERE id=?', (old,)).fetchone()
                record = json.loads(candidate['data'])['record'] if candidate else {}
                replacement = next((c for c in bundle['candidates'] if c['role'] == 'fact' and c['record']['field'] == 'nav' and c['record']['scheme_id'] == record.get('scheme_id')), None)
                if not candidate or candidate['hash'] != retirement.candidate_hash or record.get('field') != 'nav' or retirement.reason != 'superseded' or not replacement or replacement['id'] == old or replacement['record']['effective_date'] <= record['effective_date']:
                    raise DomainError('INVALID_SCOPE', 'Atomic retirement needs the exact superseded NAV and a newer replacement.', 409)
                db.execute('INSERT OR IGNORE INTO retired_evidence VALUES(?,?)', (old, retirement.model_dump_json()))
                db.execute("UPDATE corpus_candidates SET decision='exclude' WHERE id=?", (old,))
                self.store.event(db, 'evidence_retired', old, {'candidate_hash': retirement.candidate_hash, 'reason': retirement.reason})
            self._invalidate(db, bundle)
            self.store.event(db, "corpus_activated", id, {"build_hash": row["hash"], "prior_version": request.expected_active})
        return {"active": id, "build_hash": request.build_hash}

    def retire(self, id: str, request: EvidenceRetirement, *, guard=None) -> dict:
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if guard:
                guard(db)
            row = db.execute("SELECT hash FROM corpus_candidates WHERE id=?", (id,)).fetchone()
            if not row or row["hash"] != request.candidate_hash:
                raise DomainError("VERSION_CONFLICT", "Inspect the exact evidence before retirement.", 409)
            db.execute("INSERT OR IGNORE INTO retired_evidence VALUES(?,?)", (id, request.model_dump_json()))
            db.execute("UPDATE corpus_candidates SET decision='exclude' WHERE id=?", (id,))
            bundle = self.bundle(db=db)
            if bundle:
                self._invalidate(db, bundle)
            self.store.event(db, "evidence_retired", id, {"candidate_hash": row["hash"], "reason": request.reason})
        return {"id": id, "retired": True}

    def lookup(self, scheme: str, fields: list[str], version: str | None = None) -> list[dict]:
        if not fields or len(fields) > 10 or set(fields) - FIELDS:
            raise DomainError("INVALID_SCOPE", "Use supported fact fields.")
        with self.store.connection() as db:
            bundle = self.bundle(version, db)
            if not bundle or scheme not in bundle["identities"]:
                raise DomainError("INVALID_IDENTITY", "Choose a verified corpus scheme.")
            refs = self.sources(bundle, db)
            selected = {bundle["field_index"].get(scheme + ":" + field) for field in fields}
            return [{"record": c["record"], "source": self.source(c).model_dump(), "corpus_version": version or self.active_id(db)} for c in bundle["candidates"] if c["role"] == "fact" and c["id"] in selected and c["id"] in refs]

    def search(self, topic: str, query: str, scheme: str | None = None, version: str | None = None, limit: int = 5) -> list[dict]:
        if not topic or not query or len(query) > 500 or sensitive(query) or not 1 <= limit <= 10:
            raise DomainError("INVALID_SCOPE", "Use a bounded privacy-safe topic and query.")
        with self.store.connection() as db:
            bundle = self.bundle(version, db)
            if not bundle:
                return []
            if scheme and scheme not in bundle["identities"]:
                raise DomainError("INVALID_IDENTITY", "Choose a verified scheme.")
            refs = self.sources(bundle, db)
            # Scope filtering precedes every ranking statistic.
            passages = [c for c in bundle["candidates"] if c["role"] in {"support", "education", "scheme_terms"} and c["id"] in refs
                        and topic in c["record"]["topic_tags"] and (not c["record"]["scheme_ids"] or scheme in c["record"]["scheme_ids"])]
            if not passages:
                return []
            counts = bundle["passage_index"]
            average = sum(sum(counts[c["id"]].values()) for c in passages) / len(passages)
            ranked = []
            for c in passages:
                terms = counts[c["id"]]
                score = 0.0
                for term in set(tokens(query)):
                    freq = terms.get(term, 0)
                    if not freq:
                        continue
                    df = sum(term in counts[p["id"]] for p in passages)
                    idf = math.log(1 + (len(passages) - df + .5) / (df + .5))
                    score += idf * freq * 2.2 / (freq + 1.2 * (.25 + .75 * sum(terms.values()) / max(average, 1)))
                if score > 0:
                    ranked.append({"record": c["record"], "source": refs[c["id"]].model_dump(), "score": score, "corpus_version": version or self.active_id(db)})
        return sorted(ranked, key=lambda r: (-r["score"], r["record"]["passage_id"]))[:limit]
