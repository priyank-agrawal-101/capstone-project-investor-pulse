"""Typed, provider-independent evidence and response contracts."""
from typing import Literal
from pydantic import Field
from .domain import Contract, Source

FAMILIES = ('typed-v2','excerpt-v2','approved-reuse-v1','generated-v1')
FactField = Literal['nav','ber','ter','exit_load','lock_in','minimum_sip','minimum_lumpsum','minimum_application','sip_allowed','lumpsum_allowed']
ToolName = Literal['lookup_fund_facts','search_official_passages','get_approved_explainer','get_review_evidence']
Outcome = Literal['supported','partial','clarification','policy_limited','evidence_gap','stale_source','service_failure','budget_exhausted','needs_review']


class Evidence(Contract):
    id: str
    role: Literal['fact','support','education','scheme_terms','approved_excerpt']
    source: Source
    scheme_id: str | None = None
    scheme_ids: list[str] = Field(default_factory=list)
    field: FactField | None = None
    value: str | None = None
    unit: str | None = None
    basis: str | None = None
    conditions: dict | list | str | None = None
    topic_tags: list[str] = Field(default_factory=list)
    text: str
    excerpt_id: str | None = None


class ToolTrace(Contract):
    tool: ToolName
    attempt_id: str
    filters: dict
    evidence_ids: list[str] = Field(default_factory=list)
    searched_source_ids: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    outcome: Literal['hit','miss','stale','denied','incomplete']
    elapsed_ms: float = 0


class EvidenceResult(Contract):
    evidence: list[Evidence] = Field(default_factory=list)
    trace: ToolTrace


class FactRequest(Contract):
    scheme_id: str
    fields: list[FactField] = Field(min_length=1,max_length=10)
    corpus_version: str | None
    plan: Literal['Direct'] = 'Direct'
    option: Literal['Growth'] = 'Growth'
    effective_date: str | None = None


class PassageRequest(Contract):
    topic: str = Field(min_length=1,max_length=100)
    query: str = Field(min_length=1,max_length=500)
    scheme_id: str | None = None
    corpus_version: str | None
    role: Literal['support','education','scheme_terms'] = 'support'
    limit: int = Field(default=5,ge=1,le=5)


class ExplainerRequest(Contract):
    canonical_key: str = Field(min_length=1,max_length=200)
    corpus_version: str | None
    policy_version: str


class ReviewEvidenceRequest(Contract):
    import_id: str
    start: str
    end: str
    theme: str | None = None
    limit: int = Field(default=40,ge=1,le=40)


class ReviewSpan(Contract):
    review_id: str
    date: str
    rating: int
    theme: str
    text: str
    start: int
    end: int


class ReviewEvidenceResult(Contract):
    spans: list[ReviewSpan]
    trace: ToolTrace


class RouteDecision(Contract):
    intent: Literal['fund_facts','support','clarification','policy_limited','unsupported']
    scheme_id: str | None = None
    fields: list[FactField] = Field(default_factory=list,max_length=10)
    topic: str | None = None
    procedure: str | None = None
    reason: str


class EvidencePlan(Contract):
    tool: Literal['lookup_fund_facts','search_official_passages','get_approved_explainer']
    topic: str | None = None
    query: str | None = Field(default=None,max_length=500)
    role: Literal['support','education','scheme_terms'] = 'support'
    reason: Literal['initial','missing_condition','alternate_terms','approved_reuse'] = 'initial'


class Claim(Contract):
    id: str = Field(pattern=r'^[a-zA-Z0-9_-]{1,40}$')
    text: str = Field(min_length=1,max_length=700)
    evidence_ids: list[str] = Field(min_length=1,max_length=5)


class Candidate(Contract):
    attempt_id: str
    claims: list[Claim] = Field(min_length=1,max_length=3)


class ReviewFindings(Contract):
    attempt_id: str
    supported_claim_ids: list[str]
    unsupported_claim_ids: list[str]
    issues: list[Literal['unsupported_claim','omitted_condition','wrong_scope','wrong_basis','freshness','privacy','shape']]


class RagRequest(Contract):
    question_id: str
    input_revision: int
    text: str = Field(min_length=1,max_length=1500)
    corpus_version: str | None
    route: RouteDecision


class RagResult(Contract):
    outcome: Outcome
    evidence: list[Evidence] = Field(default_factory=list)
    traces: list[ToolTrace] = Field(default_factory=list)
    dependencies: list[Source] = Field(default_factory=list)
    candidate: Candidate | None = None
    family: Literal['typed-v2','excerpt-v2','approved-reuse-v1','generated-v1'] | None = None
    verifier: Literal['typed_renderer','complete_excerpt','approved_excerpt','ai_review'] | None = None
    review: ReviewFindings | None = None
    unresolved_scopes: list[str] = Field(default_factory=list)
    reason: str


class Selection(Contract):
    evidence_ids: list[str] = Field(default_factory=list)
    traces: list[ToolTrace] = Field(default_factory=list)
    outcome: Outcome
    family: Literal['typed-v2','excerpt-v2','approved-reuse-v1','generated-v1'] | None = None
    unresolved_scopes: list[str] = Field(default_factory=list)
    reason: str
