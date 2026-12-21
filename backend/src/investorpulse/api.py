import asyncio
from contextlib import asynccontextmanager
import hmac
import json
import logging
import uuid
from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from .config import Settings
from .corpus import Corpus
from .domain import (Admission, Ask, Clarification, Dashboard, Decision, DomainError, GeneratePulse,
                     HumanReply, ImportReceipt, ImportReviews, Knowledge, PublicPulse, PublicResources,
                     PublishPulse, Pulse, Question, Review, Source, KnowledgeReview, DraftReview)
from .questions import Questions
from .store import Store
from .weekly import Weekly
from .weekly_workflow import WeeklyWorkflow
from .domain import WeeklyRun, WeeklySchedule, Explainer, ActivateExplainer, PublicExplainer
from .provider import create_transport, ModelGateway
from .workflow import ResponseWorkflow
from .execution import QuotaLedger
from .domain import CandidateDecision, CorpusActivation, EvidenceRetirement
from .effects import Effects, Effect, PrepareEffect, EffectDecision
from .workspace import WorkspaceClient
from .domain import Contract
from .nav_refresh import AmfiNavFeed, NavRefreshJob
from .review_fetch import ApproveStaged, GooglePlayReviews, ReviewFetchJob, ReviewStaging, StageUpload
from .scheduler import Scheduler


class ScheduleSwitch(Contract):
    enabled: bool


class BodyTooLarge(Exception):
    pass


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        size = 0
        async def bounded():
            nonlocal size
            message = await receive()
            size += len(message.get("body", b""))
            if size > 1_100_000: raise BodyTooLarge()
            return message
        try:
            await self.app(scope, bounded, send)
        except BodyTooLarge:
            await JSONResponse({"code": "BODY_LIMIT", "message": "The request is too large."}, status_code=413)(scope, receive, send)


def create_app(settings: Settings, *, worker: bool = True) -> FastAPI:
    store = Store(settings.database)
    corpus = Corpus(store, settings.research)
    if settings.preparation is not None:
        corpus.versions.import_prepared(settings.preparation, settings.research.parent.parent)
    for preparation in settings.preparations:
        corpus.versions.import_prepared(preparation, settings.research.parent.parent)
    fallback_gateway = ModelGateway(settings.fallback, create_transport(settings.fallback)) if settings.provider.kind == "azure_openai" and settings.fallback and settings.fallback.ready else None
    gateway = ModelGateway(settings.provider, create_transport(settings.provider) if settings.provider.ready else None, fallback=fallback_gateway)
    workflow = ResponseWorkflow(corpus, gateway, settings.checkpoint or settings.database.with_name("checkpoints.sqlite"),
                                ledger=QuotaLedger(settings.quota or settings.database.with_name("provider-usage.sqlite")), disabled=settings.disabled_families)
    questions, weekly = Questions(store, corpus, workflow), Weekly(store)
    weekly_workflow = WeeklyWorkflow(weekly, corpus, gateway, workflow.checkpoint, workflow.ledger)
    workspace = WorkspaceClient(settings.workspace)
    effects = Effects(store,weekly,weekly_workflow.explainers,workspace,settings.workspace)
    staging = ReviewStaging(store, weekly)
    jobs = []
    if settings.nav_refresh: jobs.append(NavRefreshJob(store, corpus.versions, AmfiNavFeed(), settings.database.parent))
    if settings.review_fetch: jobs.append(ReviewFetchJob(staging, GooglePlayReviews()))
    scheduler = Scheduler(store, jobs)

    async def run_worker():
        while True:
            try:
                worked = await asyncio.to_thread(questions.work_once)
                app.state.worker_ready = True
            except Exception:
                app.state.worker_ready = False
                logging.getLogger("investorpulse").error("worker_storage_unavailable")
                await asyncio.sleep(1)
                continue
            await asyncio.sleep(0.05 if worked else 0.3)

    async def run_weekly_worker():
        while True:
            try:
                await asyncio.to_thread(scheduler.tick)
                await asyncio.to_thread(weekly_workflow.recover_due)
                worked = await asyncio.to_thread(weekly_workflow.work_once)
                app.state.weekly_ready = True
            except Exception:
                app.state.weekly_ready = False
                logging.getLogger("investorpulse").error("weekly_storage_unavailable")
                await asyncio.sleep(1)
                continue
            await asyncio.sleep(0.05 if worked else 0.5)

    async def run_effect_worker():
        while True:
            try:
                worked=await asyncio.to_thread(effects.work_once)
                app.state.effects_ready = True
            except Exception:
                app.state.effects_ready = False
                logging.getLogger("investorpulse").error("effect_storage_unavailable");worked=False
            await asyncio.sleep(0.1 if worked else 1)

    @asynccontextmanager
    async def lifespan(app):
        tasks = [asyncio.create_task(run_worker()), asyncio.create_task(run_weekly_worker()),asyncio.create_task(run_effect_worker())] if worker else []
        try:
            yield
        finally:
            for task in tasks: task.cancel()
            for task in tasks:
                try: await task
                except asyncio.CancelledError: pass

    app = FastAPI(title="InvestorPulse", version="0.1.0", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.add_middleware(BodyLimit)
    app.state.questions, app.state.corpus, app.state.weekly, app.state.store = questions, corpus, weekly, store
    app.state.weekly_workflow = weekly_workflow
    app.state.scheduler, app.state.staging = scheduler, staging
    app.state.effects = effects
    app.state.worker_ready = not worker
    app.state.weekly_ready = not worker
    app.state.effects_ready = not worker

    @app.exception_handler(DomainError)
    async def domain_error(request, error):
        return JSONResponse({"code": error.code, "message": error.message}, status_code=error.status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        return JSONResponse({"code": "INVALID_INPUT", "message": "Check required fields, types, and input limits."}, status_code=422)

    def principal(authorization: str = Header(""), x_owner: str = Header(""), x_role: str = Header("public")):
        if not hmac.compare_digest(authorization, "Bearer " + settings.proxy_token):
            raise DomainError("ACCESS_DENIED", "Use the application session.", 401)
        try: uuid.UUID(x_owner)
        except ValueError: raise DomainError("ACCESS_DENIED", "A valid application session is required.", 401) from None
        return x_owner, x_role

    def reviewer(auth=Depends(principal)):
        if auth[1] != "reviewer": raise DomainError("ACCESS_DENIED", "Reviewer login required.", 403)
        return auth

    @app.get("/healthz")
    def health():
        return {"status": "ok", "model_drafting": gateway.enabled, "mcp_live": False, "candidate_id": settings.candidate_id}

    @app.get("/readyz")
    def ready():
        with store.connection() as db: db.execute("SELECT 1")
        if not app.state.worker_ready or not app.state.weekly_ready or not app.state.effects_ready:
            raise DomainError("SERVICE_UNAVAILABLE", "Worker recovery is pending.", 503)
        return {"status": "ready"}

    @app.post("/questions", response_model=Question, status_code=202)
    def ask(request: Ask, auth=Depends(principal)):
        return questions.ask(auth[0], request, origin="reviewer_validation" if auth[1] == "reviewer" else "investor")

    @app.get("/questions", response_model=list[Question])
    def recent(auth=Depends(principal)):
        return questions.recent(auth[0])

    @app.get("/questions/{id}", response_model=Question)
    def question(id: str, auth=Depends(principal)):
        return questions.get(id, auth[0])

    @app.post("/questions/{id}/clarifications", response_model=Question)
    def clarify(id: str, request: Clarification, auth=Depends(principal)):
        return questions.clarify(id, auth[0], request)

    @app.get("/knowledge", response_model=list[Knowledge])
    def knowledge(auth=Depends(principal)):
        return corpus.all()

    @app.get("/explainers", response_model=list[PublicExplainer])
    def explainers(auth=Depends(principal)):
        return weekly_workflow.explainers.public()

    @app.get("/funds", response_model=list[Knowledge])
    def funds(auth=Depends(principal)):
        return [item for item in corpus.all() if item.kind == "fund"]

    @app.get("/sources", response_model=list[Source])
    def sources(auth=Depends(principal)):
        return corpus.sources()

    @app.get("/resources", response_model=PublicResources)
    def resources(auth=Depends(principal)):
        return PublicResources(help_url="https://groww.in/help",
                               contact_url="https://groww.in/help/my-account/searchable/how-to-call-groww-customer-care",
                               email="support@groww.in", checked_at="2026-12-20")

    @app.get("/pulses", response_model=list[PublicPulse])
    def pulses(auth=Depends(principal)):
        return weekly.published()

    @app.get("/pulses/{id}", response_model=PublicPulse)
    def pulse(id: str, auth=Depends(principal)):
        return weekly.public(id)

    @app.get("/internal/dashboard", response_model=Dashboard)
    def dashboard(auth=Depends(reviewer)):
        with store.connection() as db: count = db.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
        return Dashboard(questions=[Question.model_validate_json(r["data"]) for r in store.items("questions", 100)],
                         knowledge=corpus.all(True), pulses=[Pulse.model_validate_json(r["data"]) for r in store.items("pulses")],
                         review_count=count, capabilities={"source_review": True, "typed_answers": True, "model_drafting": gateway.enabled, "mcp_live": False})

    @app.get("/internal/knowledge/{id}", response_model=KnowledgeReview)
    def knowledge_review(id: str, auth=Depends(reviewer)):
        with store.connection() as db: row = db.execute("SELECT * FROM knowledge WHERE id=?", (id,)).fetchone()
        if not row: raise DomainError("NOT_FOUND", "Entry not found.", 404)
        return {"entry": json.loads(row["data"]), "source_hash": row["hash"]}

    @app.post("/internal/knowledge/{id}/admission", response_model=Knowledge)
    def admit(id: str, request: Admission, auth=Depends(reviewer)):
        return corpus.admit(id, request)

    @app.get("/internal/questions/{id}/trace")
    def response_trace(id: str, auth=Depends(reviewer)):
        return workflow.trace(id)

    @app.get("/internal/provider")
    def provider_capability(auth=Depends(reviewer)):
        return {"provider": settings.provider.kind, "model": settings.provider.model, "endpoint": settings.provider.endpoint, "api_mode": settings.provider.api_mode, "credential_configured": bool(settings.provider.key),
                "verified": settings.provider.verified, "enabled": gateway.enabled,
                "daily_calls": settings.provider.daily_calls, "daily_tokens": settings.provider.daily_tokens,
                "generated_family": workflow.policy.enabled("generated-v1"),
                "fallback": {"provider": settings.fallback.kind, "model": settings.fallback.model, "enabled": bool(fallback_gateway and fallback_gateway.enabled)} if settings.fallback else None}

    @app.get("/internal/corpus/candidates")
    def candidates(offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100),
                   decision: str | None = Query(None, pattern="^(pending|approve|exclude)$"), auth=Depends(reviewer)):
        return corpus.versions.candidates(offset=offset, limit=limit, decision=decision)

    @app.get("/internal/corpus/candidates/{id}")
    def candidate(id: str, auth=Depends(reviewer)):
        return corpus.versions.preview(id)

    @app.post("/internal/corpus/candidates/{id}/decision")
    def candidate_decision(id: str, request: CandidateDecision, auth=Depends(reviewer)):
        return corpus.versions.decide(id, request)

    @app.post("/internal/corpus/candidates/{id}/retirement")
    def retire(id: str, request: EvidenceRetirement, auth=Depends(reviewer)):
        return corpus.versions.retire(id, request)

    @app.get("/internal/corpus/builds")
    def builds(auth=Depends(reviewer)):
        return {"active": corpus.versions.active_id(), "builds": corpus.versions.builds()}

    @app.post("/internal/corpus/builds")
    def build(auth=Depends(reviewer)):
        return corpus.versions.build()

    @app.post("/internal/corpus/builds/{id}/activation")
    def activate(id: str, request: CorpusActivation, auth=Depends(reviewer)):
        return corpus.versions.activate(id, request)

    @app.get("/internal/drafts/{id}", response_model=DraftReview)
    def draft(id: str, auth=Depends(reviewer)):
        row = store.question(id)
        return {"question": json.loads(row["data"]), "pending": json.loads(row["pending"]) if row["pending"] else None}

    @app.patch("/internal/drafts/{id}", response_model=Question)
    def edit(id: str, request: HumanReply, auth=Depends(reviewer)):
        return questions.edit(id, request)

    @app.post("/internal/drafts/{id}/decisions", response_model=Question)
    def decide(id: str, request: Decision, auth=Depends(reviewer)):
        return questions.decide(id, request)

    @app.get("/internal/review-imports", response_model=list[ImportReceipt])
    def review_imports(auth=Depends(reviewer)):
        with store.connection() as db:
            return [ImportReceipt.model_validate_json(row[0]) for row in db.execute("SELECT data FROM imports ORDER BY rowid DESC LIMIT 100")]

    @app.post("/internal/review-imports", response_model=ImportReceipt)
    def import_reviews(request: ImportReviews, auth=Depends(reviewer)):
        return weekly.import_reviews(request)

    @app.get("/internal/review-imports/staged")
    def staged_imports(auth=Depends(reviewer)):
        return staging.listing()

    @app.post("/internal/review-imports/staged", status_code=201)
    def stage_upload(request: StageUpload, auth=Depends(reviewer)):
        return staging.stage_upload(request)

    @app.get("/internal/review-imports/staged/{id}")
    def staged_import(id: str, auth=Depends(reviewer)):
        return staging.get(id)

    @app.get('/internal/review-imports/staged/{id}/file')
    def staged_file(id: str, auth=Depends(reviewer)):
        return staging.file(id)

    @app.post("/internal/review-imports/staged/{id}/approve", response_model=ImportReceipt)
    def approve_staged(id: str, request: ApproveStaged, auth=Depends(reviewer)):
        return staging.approve(id, request)

    @app.post("/internal/review-imports/staged/{id}/reject")
    def reject_staged(id: str, auth=Depends(reviewer)):
        return staging.reject(id)

    @app.get("/internal/schedules")
    def schedules(auth=Depends(reviewer)):
        # Reads only stored state; it never fetches, imports or generates.
        with store.connection() as db:
            waiting = [r["due_key"] for r in db.execute("SELECT due_key FROM scheduled_jobs WHERE kind='weekly_pulse' AND state='waiting_import' ORDER BY due_key")]
            row = db.execute("SELECT data FROM weekly_schedule WHERE id=1").fetchone()
        return {"schedules": scheduler.status(),
                "weekly_pulse": {"schedule": json.loads(row[0]) if row else None, "waiting_for_import": waiting, "pending_staged_imports": staging.pending()}}

    @app.post("/internal/schedules/{kind}/run")
    def run_schedule(kind: str, auth=Depends(reviewer)):
        return scheduler.run_now(kind)

    @app.post("/internal/schedules/{kind}")
    def set_schedule(kind: str, request: ScheduleSwitch, auth=Depends(reviewer)):
        return scheduler.set_enabled(kind, request.enabled)

    @app.post("/internal/weekly-runs", response_model=WeeklyRun, status_code=202)
    def generate(request: GeneratePulse, auth=Depends(reviewer)):
        return weekly_workflow.enqueue(request)

    @app.post("/internal/weekly-runs/{id}/reviewable-draft", response_model=WeeklyRun)
    def reviewable_draft(id: str, auth=Depends(reviewer)):
        return weekly_workflow.reviewable_draft(id)

    @app.get("/internal/weekly-runs/{id}", response_model=WeeklyRun)
    def weekly_run(id: str, auth=Depends(reviewer)):
        return weekly_workflow.get(id)

    @app.get("/internal/weekly-runs/{id}/trace")
    def weekly_trace(id: str, auth=Depends(reviewer)):
        return weekly_workflow.trace(id)

    @app.post("/internal/weekly-schedule", response_model=WeeklySchedule)
    def weekly_schedule(request: WeeklySchedule, auth=Depends(reviewer)):
        return weekly_workflow.schedule(request)

    @app.get("/internal/explainers", response_model=list[Explainer])
    def explainer_candidates(auth=Depends(reviewer)):
        return weekly_workflow.explainers.candidates()

    @app.get("/internal/explainers/{id}", response_model=Explainer)
    def explainer_candidate(id: str, auth=Depends(reviewer)):
        return weekly_workflow.explainers.get(id)

    @app.post("/internal/explainers/{id}/activation", response_model=Explainer)
    def explainer_activation(id: str, request: ActivateExplainer, auth=Depends(reviewer)):
        return weekly_workflow.explainers.activate(id, request)

    @app.get("/internal/pulses/{id}", response_model=Pulse)
    def pulse_preview(id: str, auth=Depends(reviewer)):
        return weekly.get(id)

    @app.get("/internal/weekly-runs/{id}/evidence", response_model=list[Review])
    def review_evidence(id: str, auth=Depends(reviewer)):
        return weekly.evidence(id)

    @app.post("/internal/pulses/{id}/publication", response_model=Pulse)
    def publish(id: str, request: PublishPulse, auth=Depends(reviewer)):
        return weekly.publish(id, request)

    @app.get("/internal/workspace")
    def workspace_status(auth=Depends(reviewer)):
        configured={'document_configured':bool(settings.workspace.document_id),'recipients_configured':bool(settings.workspace.recipients),'live_effects_enabled':settings.workspace.live_enabled}
        try:return {**configured,'status':'connected',**workspace.discover()}
        except DomainError as error:return {**configured,'status':'blocked','code':error.code}

    @app.get("/internal/effects",response_model=list[Effect])
    def effect_list(auth=Depends(reviewer)):return effects.list()

    @app.post("/internal/effects",response_model=Effect,status_code=201)
    def effect_prepare(request:PrepareEffect,auth=Depends(reviewer)):return effects.prepare(request)

    @app.get("/internal/effects/{id}",response_model=Effect)
    def effect_read(id:str,auth=Depends(reviewer)):return effects.get(id)

    @app.post("/internal/effects/{id}/decisions",response_model=Effect)
    def effect_decision(id:str,request:EffectDecision,auth=Depends(reviewer)):return effects.decide(id,request)

    @app.post("/internal/effects/{id}/dispatch",response_model=Effect)
    def effect_dispatch(id:str,auth=Depends(reviewer)):return effects.dispatch(id)

    @app.post("/internal/effects/{id}/reconciliation",response_model=Effect)
    def effect_reconcile(id:str,auth=Depends(reviewer)):return effects.reconcile(id)

    return app
