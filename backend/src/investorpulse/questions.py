import json
from contextvars import ContextVar
import re
import time
import uuid
from datetime import datetime, timezone
from .corpus import Corpus, normal
from .domain import Ask, Clarification, Decision, DomainError, HumanReply, Question, QuestionStatus, Reply, now
from .privacy import OUT_OF_SCOPE, policy_limited_input, procedure_excerpt, safe_input, validate_reply, validate_evidence_reply
from .store import Store, digest


class Questions:
    def __init__(self, store: Store, corpus: Corpus, workflow=None):
        self.store, self.corpus, self.workflow = store, corpus, workflow
        self._job_context = ContextVar("question_job", default=(None, None))

    def ask(self, owner: str, request: Ask, *, origin: str = "investor") -> Question:
        if origin not in {"investor", "reviewer_validation"}: raise ValueError("Invalid question origin")
        text = safe_input(request.text)
        if request.fund_id:
            if self.corpus.get(request.fund_id, active=False).kind != "fund":
                raise DomainError("INVALID_FUND", "Choose a fund from the registry.")
        fingerprint = digest({"text": text, "fund": request.fund_id})
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM questions WHERE owner=? AND caller_key=?", (owner, request.key)).fetchone()
            if row:
                if row["hash"] != fingerprint:
                    raise DomainError("VERSION_CONFLICT", "Use a new submission for changed input.", 409)
                return Question.model_validate_json(row["data"])
            recent = db.execute("SELECT COUNT(*) FROM questions WHERE owner=? AND created_at>=?",
                                (owner, datetime.fromtimestamp(time.time()-60, timezone.utc).isoformat())).fetchone()[0]
            queued = db.execute("SELECT COUNT(*) FROM jobs WHERE state IN ('queued','running')").fetchone()[0]
            if recent >= 15 or queued >= 50:
                raise DomainError("RATE_LIMITED", "The question queue is busy. Wait briefly before another submission.", 429)
            q = Question(id=str(uuid.uuid4()), origin=origin, text=text, fund_id=request.fund_id, created_at=now(), status=QuestionStatus.QUEUED)
            db.execute("INSERT INTO questions VALUES(?,?,?,?,?,?,?)",
                       (q.id, owner, request.key, fingerprint, q.model_dump_json(), None, q.created_at))
            db.execute("INSERT INTO question_signals VALUES(?,NULL)", (q.id,))
            db.execute("INSERT INTO jobs(id,question_id,state) VALUES(?,?,'queued')", (str(uuid.uuid4()), q.id))
        return q

    def get(self, id: str, owner: str | None = None) -> Question:
        return self.current_view(Question.model_validate_json(self.store.question(id, owner)["data"]))

    def recent(self, owner: str) -> list[Question]:
        with self.store.connection() as db:
            rows = db.execute("SELECT data FROM questions WHERE owner=? ORDER BY created_at DESC LIMIT 20", (owner,)).fetchall()
        return [self.current_view(Question.model_validate_json(row["data"])) for row in rows]

    def current_view(self, q: Question) -> Question:
        if not q.reply: return q
        with self.store.connection() as db:
            valid = all(self.corpus.current_source(s, db) for s in [q.reply.source, *q.evidence])
            if q.reply.method == "automatic" and self.workflow:
                row = db.execute("SELECT data FROM workflow_artifacts WHERE run_id=? AND id LIKE ? ORDER BY rowid DESC LIMIT 1", (q.id, q.id+":"+str(q.reply.version)+":%" )).fetchone()
                if row:
                    from .rag_models import RagResult
                    result = RagResult.model_validate_json(row["data"])
                    valid = valid and all(self.corpus.current_source(s, db) for s in result.dependencies)
                    if result.family == "approved-reuse-v1":
                        for evidence in result.evidence:
                            active = db.execute("SELECT hash,status,data FROM approved_explainers WHERE id=?", (evidence.excerpt_id,)).fetchone()
                            if active:
                                refs=json.loads(active['data'])['excerpt_source_ids'];base='excerpt:'+evidence.excerpt_id+':'+active['hash']
                                expected=base if refs and evidence.source.id==refs[0] else base+':'+evidence.source.id
                                valid=valid and active['status']=='active' and evidence.source.id in refs and evidence.id==expected
                            else:valid=False
        if not valid:
            q.reply = None; q.evidence_stale = True; q.status = QuestionStatus.NEEDS_REVIEW
            q.notice = "Supporting evidence changed. This saved question needs fresh evidence or review."
        return q

    def clarify(self, id: str, owner: str, request: Clarification) -> Question:
        if self.corpus.get(request.fund_id, active=False).kind != "fund":
            raise DomainError("INVALID_FUND", "Choose a fund from the registry.")
        with self.store.connection() as db:
            row = db.execute("SELECT * FROM questions WHERE id=? AND owner=?", (id, owner)).fetchone()
            if not row:
                raise DomainError("NOT_FOUND", "Question not found.", 404)
            q = Question.model_validate_json(row["data"])
            if q.version != request.version or q.status != QuestionStatus.CLARIFICATION:
                raise DomainError("VERSION_CONFLICT", "Reload the current question.", 409)
            q.fund_id, q.status, q.notice = request.fund_id, QuestionStatus.QUEUED, None
            q.signal_key = None
            db.execute("UPDATE question_signals SET signal_key=NULL WHERE question_id=?", (id,))
            q.version += 1
            db.execute("UPDATE questions SET data=? WHERE id=?", (q.model_dump_json(), id))
            db.execute("INSERT INTO jobs(id,question_id,state) VALUES(?,?,'queued')", (str(uuid.uuid4()), id))
        return q

    def route(self, q: Question) -> Question:
        if re.search(r"\b(?:nav|return|profit|price)\b.*\b(?:tomorrow|next week|next month|future)\b",q.text,re.I):
            q.status,q.workflow_outcome=QuestionStatus.LIMITED,"policy_limited"
            q.notice="I can explain dated fund facts. Predictions and investment decisions are outside this app’s scope."
            return q
        if self.workflow is not None:
            job_id, fence = self._job_context.get()
            return self.workflow.run(q, job_id=job_id, fence=fence)
        q.corpus_version = self.corpus.versions.active_id()
        if policy_limited_input(q.text):
            q.status = QuestionStatus.LIMITED
            q.notice = "I can explain supported fund facts and general support procedures. Investment decisions, comparisons, calculations and account diagnosis are outside this app's scope."
            return q
        text = normal(q.text)
        if re.search(r"\b(regular|idcw|dividend)\b", text):
            q.status = QuestionStatus.LIMITED
            q.notice = "The reviewed corpus covers Direct Growth plans. Ask about a supported plan's facts."
            return q
        if re.search(r"\b(19|20)\d{2}\b", text):
            return self.exception(q, "The requested date needs review against the available dated snapshots.")
        fields = []
        if re.search(r"\b(nav|net asset value)\b", text): fields.append("nav")
        if re.search(r"\b(ber|base expense)\b", text): fields.append("ber")
        if re.search(r"\b(ter|total expense)\b", text): fields.append("ter")
        if "expense ratio" in text and not any(f in fields for f in ("ber", "ter")): fields.extend(["ber", "ter"])
        if "exit load" in text: fields.append("exit_load")
        fund = self.corpus.get(q.fund_id, False) if q.fund_id else None
        if fields:
            matches = []
            for item in self.corpus.all(True):
                if item.kind != "fund": continue
                alias = normal(re.sub(r"\b(Direct|Plan|Growth|Fund)\b", "", item.title, flags=re.I))
                if alias and alias in text: matches.append(item)
            if len(matches) > 1:
                return self.exception(q, "Ask about one fund at a time so the source scope remains clear.")
            if fund and matches and fund.id != matches[0].id:
                q.status, q.notice = QuestionStatus.CLARIFICATION, "The selected fund differs from the fund named in your question. Choose the named fund."
                return q
            if len(matches) == 1: fund = matches[0]; q.fund_id = fund.id
        if fields and not fund:
            q.status, q.notice = QuestionStatus.CLARIFICATION, "Which fund and Direct Growth plan do you mean? Choose a fund below."
            return q
        if fund and fields:
            q.signal_key = fund.id + ":" + ",".join(sorted(fields))
            q.evidence = [fund.field_sources[f] for f in fields if fund.active and f in fund.field_sources]
            if not fund.active or any(f not in fund.facts for f in fields):
                return self.exception(q, "This fund's evidence needs review. You can track the question here.")
            if "exit_load" in fields and (len(fields) > 1 or re.search(r"\b(day|days|calculate|amount)\b", text)):
                return self.exception(q, "The exit-load conditions need a closer review for this question.")
            refs = [fund.field_sources[f] for f in fields]
            if "exit_load" in fields and "groww-liquid" in fund.id:
                return self.exception(q, "The captured exit-load boundary needs review; no day-seven rule is inferred.")
            if len({r.url for r in refs}) != 1:
                q.unresolved_scopes = [field for field in fields if fund.field_sources[field].url != refs[0].url]
                fields = [field for field in fields if fund.field_sources[field].url == refs[0].url]
                q.coverage = "partial"
                q.notice = "This confirms the supported portion. The remaining details use another disclosure and need review."
            pieces = []
            for field in fields:
                value = fund.facts[field]
                if field == "nav": pieces.append(f"The reviewed NAV for {fund.title} is INR {value} as of {refs[0].date}.")
                elif field == "ber": pieces.append(f"The disclosed base expense ratio (BER) is {value}%.")
                elif field == "ter": pieces.append(f"The disclosed total expense ratio (TER) is {value}%.")
                else: pieces.append(value.rstrip(".") + ".")
            q.reply = Reply(text=validate_reply(" ".join(pieces), refs[0]), source=refs[0], method="automatic", version=q.version)
            q.status = QuestionStatus.NEEDS_REVIEW if q.coverage == "partial" else QuestionStatus.ANSWERED
            return q
        faq = next((item for item in self.corpus.all() if item.kind == "faq" and normal(item.title).rstrip() == text.rstrip()), None)
        if faq:
            q.signal_key = "faq:" + faq.id
            q.evidence = [faq.source]
            try:
                q.reply = Reply(text=validate_reply(procedure_excerpt(faq.text), faq.source), source=faq.source, method="automatic", version=q.version)
                q.status = QuestionStatus.ANSWERED
                return q
            except DomainError:
                return self.exception(q, "This answer needs review to preserve the complete conditions.")
        return self.exception(q, "This needs a closer review. Browse the reviewed knowledge or request human help.")

    @staticmethod
    def exception(q: Question, message: str) -> Question:
        q.status, q.notice = QuestionStatus.NEEDS_REVIEW, message
        return q

    def work_once(self) -> bool:
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("UPDATE jobs SET state='queued' WHERE state='running' AND lease_until<?", (time.time(),))
            job = db.execute("SELECT * FROM jobs WHERE state='queued' ORDER BY rowid LIMIT 1").fetchone()
            if not job: return False
            changed = db.execute("UPDATE jobs SET state='running',lease_until=?,fence=fence+1 WHERE id=? AND state='queued'",
                                 (time.time() + 60, job["id"])).rowcount
            if not changed: return False
            q = Question.model_validate_json(db.execute("SELECT data FROM questions WHERE id=?", (job["question_id"],)).fetchone()["data"])
        fence = job["fence"] + 1
        token = self._job_context.set((job["id"], fence))
        try:
            candidate = self.route(q)
        except DomainError:
            candidate = self.exception(q, "The source or output needs review before an answer can be released.")
        except Exception:
            candidate = q
            candidate.status = QuestionStatus.FAILED
            candidate.notice = "The saved question could not finish processing. You can request human help."
        finally:
            self._job_context.reset(token)
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            current_job = db.execute("SELECT state,fence FROM jobs WHERE id=?", (job["id"],)).fetchone()
            if current_job["state"] != "running" or current_job["fence"] != fence:
                return True
            current = Question.model_validate_json(db.execute("SELECT data FROM questions WHERE id=?", (q.id,)).fetchone()["data"])
            if current.version == q.version and current.status == QuestionStatus.QUEUED:
                candidate.human_status = current.human_status
                if candidate.reply:
                    source_still_active = all(self.corpus.current_source(s, db) for s in [candidate.reply.source, *candidate.evidence])
                    if self.workflow is not None:
                        source_still_active = source_still_active and self.workflow.verify_commit(candidate, db)
                    if not source_still_active:
                        candidate.reply = None
                        candidate.evidence = []
                        candidate.evidence_stale = True
                        candidate = self.exception(candidate, "The source changed before release.")
                    else:
                        db.execute("INSERT OR IGNORE INTO publications VALUES(?,?,?,?,?,?)",
                                   (str(uuid.uuid4()), q.id, q.version, "automatic",
                                    json.dumps({"reply": candidate.reply.model_dump(), "release": {
                                        **(self.workflow.release_record(candidate, db) if self.workflow else {
                                        "policy_version": "typed-excerpt-v1", "verifier": "typed_renderer" if candidate.fund_id else "approved_excerpt",
                                        "source_hash": digest(candidate.reply.source.model_dump()), "checks": ["privacy", "scope", "source_admission", "numeric_units", "shape"]}), "coverage": candidate.coverage}}), now()))
                db.execute("UPDATE questions SET data=? WHERE id=?", (candidate.model_dump_json(), q.id))
                db.execute("UPDATE question_signals SET signal_key=? WHERE question_id=?", (candidate.signal_key, q.id))
            db.execute("UPDATE jobs SET state='completed' WHERE id=?", (job["id"],))
        return True

    def reply_sources(self,q,source,db):
        if not self.corpus.current_source(source,db):raise DomainError("SOURCE_NOT_ADMITTED", "Use the exact current admitted source.")
        fields=q.signal_key.split(':',1)[1].split(',') if q.fund_id and q.signal_key and q.signal_key.startswith(q.fund_id+':') else []
        if fields:
            fund=self.corpus.get(q.fund_id)
            eligible={fund.field_sources[field].id for field in fields if field in fund.field_sources}
            if source.id not in eligible:raise DomainError("SOURCE_SCOPE", "The source must support this scheme and requested fields.")
        years=re.findall(r"\b(?:19|20)\d{2}\b",q.text)
        if years and source.date[:4] not in years:raise DomainError("SOURCE_DATE_SCOPE", "The source does not establish the requested dated answer.")
        refs=[s for s in q.evidence if s.url==source.url and self.corpus.current_source(s,db)]
        if source.id not in {s.id for s in refs}:refs.append(source)
        return refs

    def edit(self, id: str, request: HumanReply) -> Question:
        if not request.verified_claims:
            raise DomainError("REVIEW_REQUIRED", "Verify every claim against the selected official source.")
        text = safe_input(request.text)
        source = next((s for s in self.corpus.sources() if s.id == request.source_id), None)
        if not source:
            raise DomainError("SOURCE_NOT_ADMITTED", "Choose an admitted official source.")
        with self.store.connection() as db:
            row = db.execute("SELECT * FROM questions WHERE id=?", (id,)).fetchone()
            if not row: raise DomainError("NOT_FOUND", "Question not found.", 404)
            q = Question.model_validate_json(row["data"])
            if q.version != request.version: raise DomainError("VERSION_CONFLICT", "Reload before editing.", 409)
            refs=self.reply_sources(q,source,db)
            text=validate_evidence_reply(text,refs)
            q.version += 1
            q.status = QuestionStatus.NEEDS_REVIEW
            pending = Reply(text=text, source=source, method="human", version=q.version)
            db.execute("UPDATE questions SET data=?,pending=? WHERE id=?", (q.model_dump_json(), pending.model_dump_json(), id))
        return q

    def decide(self, id: str, request: Decision) -> Question:
        with self.store.connection() as db:
            row = db.execute("SELECT * FROM questions WHERE id=?", (id,)).fetchone()
            if not row: raise DomainError("NOT_FOUND", "Question not found.", 404)
            q = Question.model_validate_json(row["data"])
            if q.version != request.version: raise DomainError("VERSION_CONFLICT", "Reload the current version.", 409)
            if request.decision == "approve":
                if not row["pending"]: raise DomainError("REVIEW_REQUIRED", "Prepare and verify a human reply first.")
                reply = Reply.model_validate_json(row["pending"])
                source = next((s for s in self.corpus.sources() if s.id == reply.source.id), None)
                if not source or source != reply.source or not self.corpus.current_source(reply.source, db):
                    raise DomainError("SOURCE_NOT_ADMITTED", "Source is no longer admitted at this exact version.")
                refs=self.reply_sources(q,source,db)
                validate_evidence_reply(reply.text,refs)
                q.evidence=refs
                q.reply, q.status, q.notice = reply, QuestionStatus.ANSWERED, None
                if q.fund_id and q.signal_key and q.signal_key.startswith(q.fund_id+':'):
                    fields=q.signal_key.split(':',1)[1].split(',')
                    labels={'nav':r'\bnav\b|net asset value','ber':r'\bber\b|base expense','ter':r'\bter\b|total expense'}
                    q.unresolved_scopes=[field for field in fields if not re.search(labels.get(field,re.escape(field.replace('_',' '))),reply.text,re.I)]
                    q.coverage='partial' if q.unresolved_scopes else 'full'
                    if q.unresolved_scopes:q.status,q.notice=QuestionStatus.NEEDS_REVIEW,"This reviewed reply confirms the supported portion. Remaining fields need review."
                if q.human_status: q.human_status = "answered"
                db.execute("INSERT OR IGNORE INTO publications VALUES(?,?,?,?,?,?)",
                           (str(uuid.uuid4()), id, q.version, "human", json.dumps({
                               "reply": reply.model_dump(), "release": {"policy_version": "human-v1", "verifier": "shared_reviewer",
                               "source_hash": digest(source.model_dump()), "source_hashes": {s.id:digest(s.model_dump()) for s in refs}, "checks": ["privacy", "scope", "source_admission", "field_identity", "numeric_units", "shape"]}}), now()))
            else:
                q.notice = "The draft was rejected. The prior valid answer remains available."
                q.status = QuestionStatus.ANSWERED if q.reply else QuestionStatus.NEEDS_REVIEW
            db.execute("UPDATE questions SET data=?,pending=NULL WHERE id=?", (q.model_dump_json(), id))
            self.store.event(db, "human_" + request.decision, id, {"version": q.version})
        return q
