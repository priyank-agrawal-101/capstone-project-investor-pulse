from datetime import datetime, timezone
from enum import StrEnum
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DomainError(Exception):
    def __init__(self, code: str, message: str, status: int = 422):
        self.code, self.message, self.status = code, message, status
        super().__init__(code)


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Source(Contract):
    id: str
    url: str
    date: str
    checked_at: str
    text: str
    date_basis: Literal["effective", "document", "snapshot"] = "effective"
    snapshot_id: str | None = None
    content_hash: str | None = None
    location: dict = Field(default_factory=dict)
    unit: str | None = None
    conditions: dict | list | str | None = None


class Knowledge(Contract):
    id: str
    kind: Literal["fund", "faq", "video", "insight"]
    title: str
    topic: str
    text: str
    source: Source
    active: bool = False
    facts: dict[str, str] = Field(default_factory=dict)
    field_sources: dict[str, Source] = Field(default_factory=dict)


class Reply(Contract):
    text: str
    source: Source
    method: Literal["automatic", "human"]
    version: int


class QuestionStatus(StrEnum):
    QUEUED = "queued"
    ANSWERED = "answered"
    NEEDS_REVIEW = "needs_review"
    CLARIFICATION = "clarification_required"
    LIMITED = "policy_limited"
    FAILED = "service_failure"


class Question(Contract):
    id: str
    origin: Literal["investor", "reviewer_validation"] = "investor"
    text: str
    fund_id: str | None = None
    created_at: str
    status: QuestionStatus
    version: int = 1
    reply: Reply | None = None
    notice: str | None = None
    human_status: str | None = None
    signal_key: str | None = None
    evidence: list[Source] = Field(default_factory=list)
    coverage: Literal["full", "partial"] = "full"
    unresolved_scopes: list[str] = Field(default_factory=list)
    corpus_version: str | None = None
    evidence_stale: bool = False
    workflow_outcome: str | None = None


class Ask(Contract):
    text: str = Field(min_length=1, max_length=1500)
    fund_id: str | None = Field(default=None, max_length=120)
    key: str = Field(pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


class Clarification(Contract):
    fund_id: str
    version: int


class Admission(Contract):
    source_hash: str
    reviewed: bool


class HumanReply(Contract):
    version: int
    text: str = Field(min_length=1, max_length=700)
    source_id: str
    verified_claims: bool


class Decision(Contract):
    version: int
    decision: Literal["approve", "reject"]


class ImportReviews(Contract):
    csv: str = Field(max_length=1_000_000)
    privacy_reviewed: bool
    reuse_reviewed: bool
    expected_sha256: str | None = None
    expected_count: int | None = Field(default=None, ge=0, le=5000)
    source_ref: str = Field(default="reviewer-upload", max_length=200)
    source_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    source_count: int | None = Field(default=None, ge=0, le=5000)
    week: str | None = None
    source_complete: bool | None = None


class ImportReceipt(Contract):
    id: str
    accepted: int
    excluded: int
    sha256: str
    source_ref: str = "reviewer-upload"
    source_sha256: str | None = None
    source_count: int | None = None
    week: str | None = None
    rows: int = 0
    source_complete: bool | None = None


class Review(Contract):
    id: str
    date: str
    rating: int
    text: str
    theme: str
    canonical_ref: str = ""
    verbatim_quote_eligible: bool = True
    evidence_suitable: bool = True


class Theme(Contract):
    name: str
    count: int
    action: str


class Quote(Contract):
    review_id: str
    text: str
    start: int = 0
    end: int | None = None


class Recurrence(Contract):
    origin: Literal["investor", "reviewer_validation"] = "investor"
    title: str
    count: int
    week: str | None = None


class Pulse(Contract):
    id: str
    week: str
    end: str
    version: int = 1
    status: Literal["draft", "published"] = "draft"
    analysis_method: str = "Deterministic baseline; human-reviewed publication"
    total: int
    themes: list[Theme]
    quotes: list[Quote]
    signals: list[Recurrence]
    partial: bool
    body: str
    payload_hash: str
    published_at: str | None = None
    review_ids: list[str] = Field(default_factory=list)
    counts: dict[str, int] = Field(default_factory=dict)
    classified: int = 0
    failed_batches: list[str] = Field(default_factory=list)


class GeneratePulse(Contract):
    week: str
    question_week: str | None = None
    import_ids: list[str] | None = Field(default=None, max_length=100)
    mode: Literal["baseline", "model"] = "baseline"


class PublishPulse(Contract):
    version: int
    payload_hash: str
    public_reuse_reviewed: bool
    quotes_reviewed: bool


class PublicPulse(Contract):
    id: str
    week: str
    end: str
    version: int
    total: int
    themes: list[Theme]
    quotes: list[str]
    signals: list[Recurrence]
    partial: bool
    body: str
    published_at: str
    counts: dict[str, int] = Field(default_factory=dict)
    classified: int = 0


class PublicResources(Contract):
    help_url: str
    contact_url: str
    email: str
    checked_at: str
    phone_available: bool = False


class Dashboard(Contract):
    questions: list[Question]
    knowledge: list[Knowledge]
    pulses: list[Pulse]
    review_count: int
    capabilities: dict[str, bool]


class KnowledgeReview(Contract):
    entry: Knowledge
    source_hash: str


class DraftReview(Contract):
    question: Question
    pending: Reply | None


class CandidateDecision(Contract):
    candidate_hash: str
    decision: Literal["approve", "exclude"]
    role: Literal["fact", "support", "education", "scheme_terms"]
    currency: Literal["dated", "snapshot", "uncertain", "superseded"]
    reviewed: bool
    supersession_reviewed: bool = False
    reviewer: Literal["shared", "implementation_review", "scheduled_nav_policy"] = "shared"


class CorpusActivation(Contract):
    build_hash: str
    expected_active: str | None = None


class EvidenceRetirement(Contract):
    candidate_hash: str
    reason: Literal["superseded", "uncertain", "source_use", "incorrect"]


class WeeklyRun(Contract):
    id: str
    week: str
    state: Literal["queued", "running", "completed", "failed"] = "queued"
    pulse_id: str | None = None
    explainer_ids: list[str] = Field(default_factory=list)
    pulse_findings: list[str] = Field(default_factory=list)
    explainer_findings: list[str] = Field(default_factory=list)
    mode: Literal["baseline", "model"] = "baseline"


class WeeklySchedule(Contract):
    enabled: bool
    first_week: str
    import_ids: list[str] = Field(max_length=100)
    mode: Literal["baseline", "model"] = "baseline"
    use_weekly_imports: bool = False


class Explainer(Contract):
    id: str
    canonical_key: str
    version: int
    title: str
    bullets: list[str]
    sources: list[Source]
    excerpt: str
    excerpt_source_ids: list[str]
    policy_version: str
    claim_map: list[dict]
    triggering_run: str
    artifact_hash: str
    status: Literal["draft", "active", "stale", "retired"] = "draft"


class ActivateExplainer(Contract):
    version: int
    artifact_hash: str
    sources_reviewed: bool
    excerpt_reviewed: bool


class PublicExplainer(Contract):
    id: str
    version: int
    title: str
    bullets: list[str]
    sources: list[Source]
