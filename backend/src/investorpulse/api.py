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
from .provider import create_transport, ModelGateway
from .workflow import ResponseWorkflow
from .execution import QuotaLedger
from .domain import CandidateDecision, CorpusActivation, EvidenceRetirement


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
    fallback_gateway = ModelGateway(settings.fallback, create_transport(settings.fallback)) if settings.provider.kind == "azure_openai" and settings.fallback and settings.fallback.ready else None
    gateway = ModelGateway(settings.provider, create_transport(settings.provider) if settings.provider.ready else None, fallback=fallback_gateway)
    workflow = ResponseWorkflow(corpus, gateway, settings.checkpoint or settings.database.with_name("checkpoints.sqlite"),
                                ledger=QuotaLedger(settings.quota or settings.database.with_name("provider-usage.sqlite")))
    questions, weekly = Questions(store, corpus, workflow), Weekly(store)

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

    @asynccontextmanager
    async def lifespan(app):
        task = asyncio.create_task(run_worker()) if worker else None
        try:
            yield
        finally:
            if task:
                task.cancel()
                try: await task
                except asyncio.CancelledError: pass

    app = FastAPI(title="InvestorPulse", version="0.1.0", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.add_middleware(BodyLimit)
    app.state.questions, app.state.corpus, app.state.weekly, app.state.store = questions, corpus, weekly, store
    app.state.worker_ready = True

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
        return {"status": "ok", "model_drafting": gateway.enabled, "mcp_live": False}

    @app.get("/readyz")
    def ready():
        with store.connection() as db: db.execute("SELECT 1")
        if not app.state.worker_ready:
            raise DomainError("SERVICE_UNAVAILABLE", "Worker recovery is pending.", 503)
        return {"status": "ready"}

    @app.post("/questions", response_model=Question, status_code=202)
    def ask(request: Ask, auth=Depends(principal)):
        return questions.ask(auth[0], request)

    @app.get("/questions", response_model=list[Question])
    def recent(auth=Depends(principal)):
        return questions.recent(auth[0])

    @app.get("/questions/{id}", response_model=Question)
    def question(id: str, auth=Depends(principal)):
        return questions.get(id, auth[0])

    @app.post("/questions/{id}/clarifications", response_model=Question)
    def clarify(id: str, request: Clarification, auth=Depends(principal)):
        return questions.clarify(id, auth[0], request)

    @app.post("/questions/{id}/handoff", response_model=Question)
    def handoff(id: str, auth=Depends(principal)):
        return questions.handoff(id, auth[0])

    @app.get("/knowledge", response_model=list[Knowledge])
    def knowledge(auth=Depends(principal)):
        return corpus.all()

    @app.get("/explainers", response_model=list[Knowledge])
    def explainers(auth=Depends(principal)):
        return []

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

    @app.post("/internal/review-imports", response_model=ImportReceipt)
    def import_reviews(request: ImportReviews, auth=Depends(reviewer)):
        return weekly.import_reviews(request)

    @app.post("/internal/weekly-runs", response_model=Pulse)
    def generate(request: GeneratePulse, auth=Depends(reviewer)):
        return weekly.generate(request.week)

    @app.get("/internal/weekly-runs/{id}/evidence", response_model=list[Review])
    def review_evidence(id: str, auth=Depends(reviewer)):
        return weekly.evidence(id)

    @app.post("/internal/pulses/{id}/publication", response_model=Pulse)
    def publish(id: str, request: PublishPulse, auth=Depends(reviewer)):
        return weekly.publish(id, request)

    return app
