"""LangGraph response stages checkpoint safe references, never provider messages."""
import json
from contextlib import closing
from pathlib import Path
import sqlite3
from typing import TypedDict
from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.sqlite import SqliteSaver

from .domain import DomainError, Question, QuestionStatus, Reply
from .evidence import EvidenceTools
from .execution import Budget, Limits, initialize_run
from .privacy import validate_evidence_reply
from .provider import ModelGateway
from .rag import Orchestrator, POLICY, PROMPT, RagService, canonical_key
from .rag_models import RagRequest, RagResult, RouteDecision, Selection
from .store import digest


class GraphState(TypedDict, total=False):
    run_id: str
    input_revision: int
    route_ref: str
    selection_ref: str
    artifact_ref: str


class ReleasePolicy:
    def __init__(self, *, generated: bool = False, disabled: frozenset[str] = frozenset(), source_hashes: frozenset[str] | None = None):
        self.generated,self.disabled,self.source_hashes=generated,disabled,source_hashes

    def enabled(self,family):return family not in self.disabled and (family in {'typed-v2','excerpt-v2','approved-reuse-v1'} or (family=='generated-v1' and self.generated))

    def check(self,result: RagResult):
        if not result.candidate or result.outcome not in {'supported','partial'}:return False
        if not self.enabled(result.family):return False
        if result.family=='generated-v1':
            if self.source_hashes is not None and any(e.source.content_hash not in self.source_hashes for e in result.evidence):return False
            if not result.review or result.verifier!='ai_review' or result.review.attempt_id!=result.candidate.attempt_id or result.review.issues or result.review.unsupported_claim_ids:return False
        return True


class ResponseWorkflow:
    def __init__(self,corpus,gateway: ModelGateway,checkpoint: Path,limits: Limits | None = None,policy: ReleasePolicy | None = None, ledger=None, disabled: frozenset[str] = frozenset()):
        self.corpus,self.store,self.gateway,self.checkpoint=corpus,corpus.store,gateway,checkpoint
        self.limits=limits or Limits(daily_calls=gateway.config.daily_calls,daily_tokens=gateway.config.daily_tokens)
        self.policy=policy or ReleasePolicy(generated=gateway.enabled and gateway.config.generated_qualified,disabled=disabled,source_hashes=gateway.config.qualified_sources)
        self.views={}
        self.ledger=ledger
        checkpoint.parent.mkdir(parents=True,exist_ok=True,mode=0o700)

    def _save_stage(self,q,stage,data):
        id=q.id+':'+str(q.version)+':'+stage+':'+digest(data)
        with self.store.connection() as db:
            db.execute('INSERT OR IGNORE INTO workflow_stages VALUES(?,?,?)',(id,q.id,json.dumps(data)))
        return id

    def _load_stage(self,id):
        with self.store.connection() as db:row=db.execute('SELECT data FROM workflow_stages WHERE id=?',(id,)).fetchone()
        if not row:raise DomainError('STAGE_MISSING','The saved workflow stage needs recovery.')
        data=json.loads(row['data'])
        if id.rsplit(':',1)[1]!=digest(data):raise DomainError('STAGE_CHANGED','The saved workflow stage changed.')
        return data

    def _save_artifact(self,q,result):
        data=result.model_dump();id=q.id+':'+str(q.version)+':'+digest(data)
        with self.store.connection() as db:
            db.execute('INSERT OR IGNORE INTO workflow_artifacts VALUES(?,?,?,?)',(id,q.id,digest(data),json.dumps(data)))
        return id

    def _load_artifact(self,id):
        with self.store.connection() as db:row=db.execute('SELECT * FROM workflow_artifacts WHERE id=?',(id,)).fetchone()
        if not row or digest(json.loads(row['data']))!=row['hash']:raise DomainError('ARTIFACT_CHANGED','The saved checked artifact changed.')
        return RagResult.model_validate_json(row['data'])

    def run(self,q: Question, *, job_id: str | None = None, fence: int | None = None) -> Question:
        data=initialize_run(self.store,q,self.corpus.versions.active_id(),self.gateway.model,POLICY,PROMPT)
        budget=Budget(self.store,q.id,self.limits,job_id=job_id,fence=fence,ledger=self.ledger)
        tools=EvidenceTools(self.corpus,budget,views=self.views);rag=RagService(tools,self.gateway,budget);orchestrator=Orchestrator(tools,self.gateway)
        version=data['corpus_version']
        def request(route):return RagRequest(question_id=q.id,input_revision=q.version,text=q.text,corpus_version=version,route=route)
        def route_node(state):
            budget.step()
            route=orchestrator.route(q.text,q.fund_id,version,budget)
            return {'route_ref':self._save_stage(q,'route',route.model_dump())}
        def retrieve_node(state):
            budget.step();route=RouteDecision.model_validate(self._load_stage(state['route_ref']))
            selection=rag.select(request(route));return {'selection_ref':self._save_stage(q,'selection',selection.model_dump())}
        def produce_node(state):
            budget.step();route=RouteDecision.model_validate(self._load_stage(state['route_ref']));selection=Selection.model_validate(self._load_stage(state['selection_ref']))
            result=rag.compose(request(route),selection)
            # Only a hard-checked candidate can cross this compound production/review boundary.
            if result.candidate:RagService.validate_candidate(result.candidate,result.evidence)
            return {'artifact_ref':self._save_artifact(q,result)}
        graph=StateGraph(GraphState);graph.add_node('route',route_node);graph.add_node('retrieve',retrieve_node);graph.add_node('produce_review',produce_node)
        graph.add_edge(START,'route');graph.add_edge('route','retrieve');graph.add_edge('retrieve','produce_review');graph.add_edge('produce_review',END)
        try:
            if data['policy']!=POLICY or data['prompt']!=PROMPT or data['model']!=self.gateway.model:raise DomainError('CONFIGURATION_CHANGED','The pinned workflow configuration changed.')
            with closing(sqlite3.connect(self.checkpoint,timeout=5,check_same_thread=False)) as connection:
                connection.execute('PRAGMA journal_mode=WAL')
                compiled=graph.compile(checkpointer=SqliteSaver(connection));config={'configurable':{'thread_id':q.id+':'+str(q.version)},'recursion_limit':40}
                saved=compiled.get_state(config)
                if saved.values and not saved.next:state=saved.values
                else:state=compiled.invoke(None if saved.values else {'run_id':q.id,'input_revision':q.version},config)
            self.checkpoint.chmod(0o600)
            budget.step()
            result=self._load_artifact(state['artifact_ref']);route=RouteDecision.model_validate(self._load_stage(state['route_ref']))
            q.corpus_version=version;q.fund_id=route.scheme_id or q.fund_id
            q.signal_key=canonical_key(q.text,route.scheme_id,route.fields) if route.intent in {'fund_facts','support'} else None
            q.workflow_outcome=result.outcome;q.evidence=list({e.source.id:e.source for e in result.evidence}.values())
            q.unresolved_scopes=result.unresolved_scopes;q.coverage='partial' if result.outcome=='partial' else 'full'
            if self.policy.check(result):
                text=' '.join(c.text for c in result.candidate.claims);validate_evidence_reply(text,q.evidence)
                q.reply=Reply(text=text,source=q.evidence[0],method='automatic',version=q.version)
                q.status=QuestionStatus.NEEDS_REVIEW if result.outcome=='partial' else QuestionStatus.ANSWERED
                q.notice='This confirms the supported portion. The remaining details need review.' if result.outcome=='partial' else None
            else:
                q.reply=None
                q.status=QuestionStatus.CLARIFICATION if result.outcome=='clarification' else QuestionStatus.LIMITED if result.outcome=='policy_limited' else QuestionStatus.NEEDS_REVIEW
                q.notice=self.notice(result.outcome,'unqualified_family' if result.candidate else result.reason)
            self.store_trace(q,result,state['artifact_ref'],budget)
        except DomainError as error:
            q.reply=None;q.workflow_outcome='budget_exhausted' if error.code in {'BUDGET_EXHAUSTED','PROVIDER_QUOTA'} else 'stale_source' if error.code in {'SOURCE_RETIRED','STAGE_CHANGED','ARTIFACT_CHANGED'} else 'service_failure'
            q.status=QuestionStatus.NEEDS_REVIEW;q.notice=self.notice(q.workflow_outcome,error.code)
            with self.store.connection() as db:self.store.event(db,'response_stopped',q.id,{'code':error.code,'outcome':q.workflow_outcome,'input_revision':q.version})
        return q

    @staticmethod
    def notice(outcome,reason):
        if outcome=='clarification':return 'Which fund and Direct Growth plan do you mean? Choose one reviewed fund.'
        if outcome=='policy_limited':return 'I can explain supported fund facts and general procedures. Investment decisions, comparisons, calculations and account diagnosis are outside this app’s scope.'
        if outcome=='stale_source':return 'Supporting evidence changed. This saved question needs fresh evidence or review.'
        if outcome=='budget_exhausted':return 'This saved response reached its execution limit. Browse reviewed knowledge or official Groww help.'
        if reason in {'provider_disabled','PROVIDER_DISABLED'}:return 'The question is saved. Model access is not configured for this wording; browse reviewed knowledge or official Groww help.'
        if reason=='unqualified_family':return 'This wording needs review before release. Your question and checked evidence are saved.'
        if outcome=='service_failure':return 'This saved response could not complete safely. Browse reviewed knowledge or official Groww help.'
        return 'The admitted evidence does not fully support this question. You can track it here or browse official Groww help.'

    def store_trace(self,q,result,artifact,budget):
        with self.store.connection() as db:
            self.store.event(db,'response_completed',q.id,{'artifact_ref':artifact,'outcome':result.outcome,'family':result.family,'verifier':result.verifier,
                'tool_attempts':[t.attempt_id for t in result.traces],'usage':budget.used(),'input_revision':q.version})

    def verify_commit(self,q,db):
        row=db.execute('SELECT * FROM workflow_artifacts WHERE run_id=? ORDER BY rowid DESC LIMIT 1',(q.id,)).fetchone()
        if not row:return False
        result=RagResult.model_validate_json(row['data'])
        valid=digest(json.loads(row['data']))==row['hash'] and self.policy.check(result) and q.reply.text==' '.join(c.text for c in result.candidate.claims)
        if not all(self.corpus.current_source(s,db) for s in result.dependencies):return False
        if result.family=='approved-reuse-v1':
            for evidence in result.evidence:
                approved=db.execute('SELECT hash,status,data FROM approved_explainers WHERE id=?',(evidence.excerpt_id,)).fetchone()
                if not approved or approved['status']!='active':return False
                refs=json.loads(approved['data'])['excerpt_source_ids'];base='excerpt:'+evidence.excerpt_id+':'+approved['hash']
                expected=base if refs and evidence.source.id==refs[0] else base+':'+evidence.source.id
                if evidence.source.id not in refs or evidence.id!=expected:return False
        return valid

    def release_record(self,q,db):
        row=db.execute('SELECT * FROM workflow_artifacts WHERE run_id=? ORDER BY rowid DESC LIMIT 1',(q.id,)).fetchone()
        result=RagResult.model_validate_json(row['data'])
        return {'policy_version':POLICY,'prompt_version':PROMPT,'model':self.gateway.model,'family':result.family,'verifier':result.verifier,'artifact_hash':row['hash'],
            'corpus_version':q.corpus_version,'claim_map':[c.model_dump() for c in result.candidate.claims],
            'semantic_review_hash':digest(result.review.model_dump()) if result.review else None,'tool_attempts':[t.attempt_id for t in result.traces],
            'source_hashes':{s.id:digest(s.model_dump()) for s in q.evidence},
            'provider_attempts':[dict(r) for r in db.execute('SELECT stage,provider,state,actual FROM usage_reservations WHERE run_id=?',(q.id,))], 'disabled_families':sorted(self.policy.disabled),'checks':['privacy','scope','current_dependencies','units_basis_dates','claim_support','shape','family']}

    def trace(self,id):
        self.store.question(id)
        with self.store.connection() as db:
            run=db.execute('SELECT data FROM workflow_runs WHERE id=?',(id,)).fetchone()
            stages=[json.loads(r['data']) for r in db.execute('SELECT data FROM workflow_stages WHERE run_id=? ORDER BY rowid',(id,))]
            artifacts=[json.loads(r['data']) for r in db.execute('SELECT data FROM workflow_artifacts WHERE run_id=? ORDER BY rowid',(id,))]
        return {'run':json.loads(run['data']) if run else None,'stages':stages,'checked_artifacts':artifacts}
