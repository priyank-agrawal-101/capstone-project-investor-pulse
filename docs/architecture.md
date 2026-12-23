# Release 1 architecture plan

This document owns system design and implementation contracts. It expands the design after data research and the trainer's emphasis on agentic retrieval, connected loops, modular tools, efficiency, and individual-agent evaluation.

- **Problem and objective:** [Final problem statement](problemStatement.md).
- **Behaviour:** [Product brief](product-brief.md#requirements), including R16/R17 for public screens and shared Reviewer Mode.
- **Evidence and admission:** [Research](research.md); [source inventory](source-manifest/README.md).
- **Controls:** [Safety/security](safety-and-security.md).
- **Coding and resource ceilings:** [App efficiency](app-efficiency.md).
- **Work order and acceptance:** [Implementation](implementation-plan.md); [Evaluation](evaluation.md).
- **Actual implementation/deployment state:** [README](../README.md#current-status).

## 1. Design in one view

**Two connected workflows, one application, four logical AI roles.** Agents interpret and propose; code owns identity, counts, authorization, resource limits, and reply release. Eligible investor answers appear without a human wait. Humans resolve exceptions and approve human edits, weekly content, and each external effect.

R15 is the user-approved adaptation to the assignment's per-reply human gate. The [brief](product-brief.md#requirements) owns this behaviour; the original assignment remains preserved.

```mermaid
flowchart LR
  Q[Investor question] --> O[Orchestrator]
  O --> R[Agentic RAG specialist]
  R --> V[Reviewer agent and code checks]
  V --> G{Reply release eligible?}
  G -->|Yes| A[Source-checked answer]
  G -->|Needs review| H[Human reply review]
  H --> A
  Q --> C[Accepted question signals]
  I[Reviewed app reviews] --> W[Weekly specialist]
  C --> W
  W --> R
  W --> V
  V -->|Weekly artifacts| P[Human pulse and explainer review]
  P --> E[Active explainer library]
  E --> R
  P --> D[Separate action previews]
  D --> M[Approved MCP actions]
```

### Main choices and tradeoffs

| Area | Selected design | Reason / revisit condition |
| --- | --- | --- |
| Application | Modular monolith; agents are roles within one backend | Keeps shared state and recovery understandable; split services only after an observed scaling need |
| Frontend | Next.js, TypeScript, Tailwind on Vercel | Public and reviewer surfaces; short server-side proxy requests |
| Backend | Python 3.13, FastAPI, Pydantic on Railway | Typed domain contracts and async integrations |
| Workflow | LangGraph with a response graph and a weekly graph | Conditional retrieval, bounded repair, clarification, and checkpoints justify a graph; ordinary services remain usable without it |
| Worker | Managed async worker and scheduler in the same service | Durable SQL jobs survive requests/restarts; no in-memory queue as authority |
| Persistence | SQLite application database and separate graph-checkpoint database on one volume | Suitable for a single replica; multiple hosts require a shared database/queue redesign |
| Retrieval | Exact typed fund lookup plus scoped BM25 passages | Fits the researched corpus; semantic retrieval requires a separate quality/cost comparison |
| Models | Azure OpenAI configured deployment; Groq `openai/gpt-oss-120b` fallback | P0 verifies exact access, structured output, tool behaviour, quotas, and runtime compatibility |
| Google integration | Existing Workspace MCP service | Reuse protocol/policy infrastructure; keep Google OAuth outside the capstone |
| Changing facts | Reviewed, versioned snapshots | Dates and limitations remain visible; runtime browsing is outside this design |

Framework/checkpointer/client pins live in [backend requirements](../backend/requirements.txt), with the tested dependency set in [constraints](../backend/requirements.lock). [P0's reproducible checks](../scripts/p0_audit.py) verify compatibility independently from provider/MCP/hosting access; actual results belong in Evaluation. A named provider/model or existing server is a design input, not proof of capstone access. OpenAI alternatives require a verified exact model ID; do not infer IDs from Sol/Terra names.

## 2. Deployment and trust boundaries

```mermaid
flowchart TB
  subgraph Browser["Browser"]
    U[Public question and learning views]
    X[Protected reviewer workbench]
  end
  subgraph Vercel["Vercel"]
    B[Next.js server proxy and session checks]
  end
  subgraph Railway["Railway: one capstone replica"]
    API[FastAPI entrypoints]
    S[Use-case services]
    J[SQL job worker and scheduler]
    G[Response and weekly graphs]
    AD[Provider and evidence adapters]
    FX[Approved action dispatcher]
    DB[(Application SQLite)]
    CP[(Safe graph checkpoints)]
  end
  MODEL[Model provider]
  MCP[Separate Workspace MCP service]
  GOOGLE[Google Docs and Gmail]
  U --> B
  X --> B
  B -->|TLS and backend credential| API
  API --> S
  S --> DB
  J --> DB
  J --> G
  G --> CP
  G --> AD
  AD --> DB
  AD --> MODEL
  J --> FX
  FX --> DB
  FX -->|Authenticated Streamable HTTP| MCP
  MCP --> GOOGLE
```

- Run one API process with a managed worker in FastAPI lifespan; do not start duplicate workers through multiple Uvicorn processes.
- Use async network calls; move bounded CPU-heavy parsing/index work away from the event loop.
- Start jobs only after their enqueue transaction commits. Closing the browser does not cancel or own execution.
- Docker prepares the hash-checked public corpus and candidate manifest from Git inputs in a separate build stage. The final image receives only that prepared context; credentials, private feedback and stores remain outside the build. `.dockerignore` is generated from the exact public asset inventory and must match it.
- The backend volume contains `/data/investorpulse/app.sqlite`, `/data/investorpulse/checkpoints.sqlite` and the shared `/data/investorpulse/provider-usage.sqlite` ledger. Reviewed seed/import data stays on the backend. [Deployment plan](deployment-plan.md) owns packaging and state-transfer commands.
- Graphs can access evidence/model adapters. Only the deterministic action dispatcher receives a Workspace write capability.
- The capstone holds provider credentials and an MCP client credential. The MCP server owns Google authorization, encrypted credential storage, and its own operation ledger.
- Vercel receives no fund-review seed, Google tokens, model credentials, or MCP credentials in browser bundles.

### Component ownership

| Component | Responsibility | Input → output |
| --- | --- | --- |
| Intake service | Privacy/shape validation, owner association, atomic submission | Safe question → question/job receipt |
| Corpus service | Admission, activation, identity, facts, passages, dependencies | Reviewed snapshot → immutable corpus version |
| Evidence tools | Bounded reads with typed scope | Allowed arguments → evidence IDs and selected content |
| Response workflow | Route, retrieve, compose, review, release decision | Pinned request → published answer, review exception, or explicit outcome |
| Weekly workflow | Classify, count, select evidence, draft artifacts | Pinned week/import → pulse/explainer candidates |
| Review service | Exceptions, human edits/decisions and answer audit | Expected version/action → recorded transition |
| Reply release service | Code-owned eligibility, current-dependency checks, publication audit | Checked artifact → automatic publication or explicit review/withhold decision |
| Job service | Atomic claims, leases, progress, budgets, recovery | Stored job → stored result |
| Artifact renderer | One deterministic representation of approved content | Typed artifact → UI, Docs text, Gmail body |
| Action service | Preview, independent approval, dispatch, reconciliation | Immutable effect specification → effect status |
| Observability | Safe stage events and usage/timing | IDs/metrics → diagnostics without raw payloads |

### Six public screens and their service boundaries

R16's six public screens share the same backend services and admitted content. The table maps each interface to its system responsibilities; [UX/design](ux-design.md#public-screens-and-navigation) owns layouts, navigation, copy, and accessibility.

| Public screen / browser route | Backend reads | Allowed interaction |
| --- | --- | --- |
| Homepage — `/` | Admitted knowledge, including `insight` myth/fact cards (never answer evidence) | Submit through `POST /questions`; open the returned saved question in chat |
| Chat & KB — `/chat`, `/chat/{id}` | Owner's question/status/history; admitted knowledge and funds | Submit or clarify an owned question; open official help links |
| Weekly Pulse — `/pulse` | `GET /pulses` and `/pulses/{id}`; published public views only | Select/read a published week; no generation, private evidence access, or publication |
| FAQs & Learning — `/learn` | Admitted knowledge, fund facts, and sources; activated explainers when available | Filter/read content and open official learning links; no question or model run |
| Groww Support — `/groww-support` | `GET /resources`; verified institutional help/contact references | Open external resources; an email link opens the visitor's own client |
| About — `/about` | Static product/scope/privacy content | Explain the independent application and its source/review process; no workflow write |

- Homepage, chat/KB, and FAQs read one knowledge library. Fund cards preserve per-field source dates and BER/TER labels; optional tutorials stay outside reply citations.
- Chat uses one saved question/answer column. Native recent-question and related-learning disclosures, focus changes and reloads cannot resubmit or alter its job, answer or human-help status. The next composer does not inherit a previous answer's fund; explicit fund-card context is separate from conditional saved-question clarification.
- Public screens use the Next.js proxy. Anonymous sessions scope private question reads; published pulse and admitted knowledge reads require no reviewer login.

### Reviewer Mode and shared access

`/reviewer` is a separate protected workbench, not a seventh public screen. One server-validated shared username/password grants reviewer access; there are no individual team accounts. [API/session contracts](#9-api-contracts-and-sessions) define the server checks.

| Reviewer task | Service responsibility |
| --- | --- |
| Start here | Explain the work areas and offer continuation of recent private reports; read-only |
| Weekly reports | Stage and inspect feedback, approve the exact file for analysis, create/resume a saved job, inspect evidence and publish the exact report version |
| Questions | Separate exceptions and answered history; save private edits and approve only the displayed saved answer/version |
| Sources & answers | Separate source review, library entries, and reusable answers; preserve independent source, build-activation, and explainer decisions |
| Google previews | Prepare/read exact document/email previews from published reports, approve each action independently, and inspect confirmed or unknown outcomes |
| Advanced tools | Read schedule health, explicitly pause/resume schedules, and confirm run-now operations |

All reviewer reads and writes use existing protected `/internal/*` contracts. The proxy checks the session and the backend checks reviewer authority. Controls reflect capability and approval state; publishing a report cannot enable or authorize Google actions.

The frontend separates its authenticated shell from weekly, question, and library task components. `/reviewer` accepts validated navigation parameters: `view=home|weekly|questions|library|google|advanced`, `step=feedback|draft|publish`, `week` (ISO date), and `run`/`pulse` (bounded IDs). Omitted or invalid navigation values fall back to Start here or the default weekly step/week. These values select saved reads; they do not confer access or create jobs. Query-reading components use the installed Next.js Suspense boundary.

The upload interface uses staging only; the existing direct-import API remains available to authorized integrations. Generation retains its existing import selection and version semantics. Refreshing a job uses GET, not enqueue. Selection changes clear confirmations; stale writes require another review. A question editor with unsaved changes cannot approve its prior saved draft. Source, library, reusable-answer, report, and Google approvals remain independently bound to their existing hashes/versions.

### User journeys across screens

| Journey | Screen flow and system rule | Detailed workflow |
| --- | --- | --- |
| Ask and receive an answer | Homepage → saved Chat → checked answer or accurate next step; one submission key, no retyping or duplicate job | [Response sequence](#5-response-sequence-and-graph-state); [hero submission](#hero-submission-and-public-pulse-boundary) |
| Clarify missing details | Chat → select verified fund/plan → resume the same question/revision; no extra recurrence count | [Response state](#state-and-checkpoint-contract) |
| Official Groww help | Chat → official resource links; saved answer and evidence remain available | [Human review and edits](#7-human-review-and-edits) |
| Learn or find official help | Homepage/Chat → FAQs & Learning or Groww Support → official resource; browsing creates no submission or paid generation | [Evidence and rendering](#grounding-and-rendering) |
| Review and publish feedback | Reviewer Weekly reports → private evidence and exact preview → version-specific approval → public Weekly Pulse | [Weekly loop](#6-weekly-loop-and-support-connection); [publication sequence](#reviewer-mode-to-public-pulse-sequence) |
| Improve reusable knowledge | Reviewer Sources & answers → source admission or separate explainer activation → shared public library and eligible later answers | [Recurrence and reuse](#recurrence-and-explainer-reuse) |

## 3. Multi-agent responsibilities

These roles share a provider gateway and harness. They are not separate deployments, autonomous background bots, or unrestricted peer-to-peer conversations.

```mermaid
flowchart TD
  K[Code chooses job kind] --> O[Response Orchestrator]
  K --> W[Weekly specialist]
  O --> R[Agentic RAG subgraph]
  W --> R
  R --> T[Four read-only evidence tools]
  R --> V[Reviewer role]
  W --> V
  V --> C[Code-owned acceptance]
  C --> F{Artifact kind}
  F -->|Reply| P[Automatic release or exception queue]
  F -->|Weekly| H[Stored human-review artifacts]
```

### A1 — Orchestrator

- **Purpose:** classify a safe investor question and choose the next supported path.
- **Inputs:** sanitized question, available scheme aliases/topics, pinned corpus/policy versions.
- **Output:** `RouteDecision`: intent enum, proposed fund candidates, requested fields/procedure, clarification requirement, short safe routing reason.
- **Routes:** fund facts; general support procedure; approved-explainer reuse; clarification; policy limitation; unsupported scope.
- **Delegation:** calls the `agentic_rag` application facade with typed scope. It cannot invent a fund ID or factual answer from model memory.
- **Code checks:** resolve proposed identity against the registry; ambiguous plans/schemes require clarification. A confidence score alone never authorizes a route.
- **Failure:** invalid/unresolved routing becomes an inspectable clarification or service outcome; no silent default to a popular fund.
- **Trace:** route, selected IDs, policy flags, model/prompt identity, usage, elapsed time. No chain-of-thought storage.

### A2 — Agentic RAG specialist

- **Purpose:** choose useful evidence, assess sufficiency, and produce supported claims.
- **Inputs:** `RagRequest` with intent, verified identity/scope, corpus version, optional approved-explainer reference, and the parent's remaining budget.
- **Phases:** evidence plan → allowlisted reads → sufficiency assessment → structured candidate; a bounded alternate query is permitted.
- **Output:** `RagResult` with outcome, evidence bundle, claim-to-evidence map, candidate or reusable approved content, searched-source IDs, and gaps.
- **Tools:** exact facts, official passages, approved explainers; review evidence only when delegated for a weekly task.
- **Failure:** ambiguity, conflicting sources, stale dependencies, unavailable basis, or exhausted evidence produces a limitation. Do not convert an absent value into zero.
- **Authority:** proposes text; code resolves citation URLs and checks identity, units, dates, conditions, and output shape.

### A3 — Reviewer

- **Purpose:** independently inspect newly generated replies, pulse text, and factual explainers.
- **Inputs:** current candidate, exact evidence, scope, applicable requirement rules, deterministic check results.
- **Output:** `ReviewFindings`: supported/unsupported claim IDs, semantic issues, severity, safe repair instructions, candidate attempt ID.
- **Checks:** evidence entailment, omitted conditions, advice/comparisons/calculations, misleading freshness, quote context, unsupported action promises.
- **Permissions:** read the supplied bundle; cannot add sources, change counts, approve content, or call a write tool.
- **Repair:** the producer receives explicit issues. A repaired candidate must undergo the required checks and semantic review again.
- **Failure:** missing/invalid reviewer findings prevent automatic release of newly generated text. Return a service/review outcome; a human can inspect or rewrite using official evidence. Hard controls remain mandatory.

### A4 — Weekly specialist

- **Purpose:** turn actual app feedback and separately labelled question recurrence into useful product insight.
- **Inputs:** selected completed week, sanitized review batches, versioned taxonomy, deterministic aggregates, suitable quote candidates, recurrence signals.
- **Phases:** propose theme assignments → propose evidence-backed synthesis/action ideas → request official RAG evidence for an explainer.
- **Output:** `ThemeAssignment` records, `PulseCandidate`, and optional `ExplainerCandidate`.
- **Tools:** scoped review evidence and approved-explainer lookup; delegates official factual retrieval to A2.
- **Authority:** interprets feedback; code computes counts/denominators and verifies every verbatim span.
- **Failure:** thin evidence yields a partial artifact with the actual coverage gap. App feedback does not establish an individual account diagnosis.

### Agent harness and execution

| Harness element | Contract |
| --- | --- |
| Provider gateway | Validate structured responses; map safe errors; run output privacy checks before returning persistent state |
| Tool registry | Exact names/schemas, allowlisted IDs, bounded results, no arbitrary network/shell tool |
| Policy/shape validators | Run before semantic review and before automatic/human publication; hard failures remain blocked |
| Reply release gate | Versioned code policy decides automatic eligibility; model confidence and reviewer pass alone cannot publish |
| Budget ledger | Reserve before every model/tool attempt; reconcile usage; all nested calls share the parent's ceilings |
| Trace recorder | Stable event IDs, attempt/stage, safe outcome/usage; no prompts, raw reviews, or reasoning dumps |
| Replay fixtures | Same domain services with fake providers, stores, and Workspace gateway |
| Termination | Stop on repeated candidate, evidence exhaustion, deadline, quota, step ceiling, or failed required review |

Evaluate each role and the assembled workflows separately; [Evaluation](evaluation.md#individual-agent-evaluation) owns the rubrics and measures.

An ordinary generated reply can use routing, retrieval planning, drafting, and semantic-review calls. Replanning and repair consume the same allowance; reserve capacity for required final review. If it cannot fit, stop explicitly. See [execution budgets](app-efficiency.md#initial-execution-budgets), which owns the numeric limits.

## 4. Agentic RAG: corpus and retrieval design

### Offline admission pipeline

```mermaid
flowchart LR
  S[Allowlisted official sources] --> E[Bounded extraction]
  E --> N[Normalize identity and fields]
  N --> Q[Source and scope review]
  Q --> F[Typed fact records]
  Q --> P[Eligible passages]
  F --> V[Immutable corpus version]
  P --> V
  V --> I[Exact lookup and scoped BM25 index]
```

| Layer | Detailed contract |
| --- | --- |
| Source registry | Source role, canonical/fetched URL, authority, applicable scheme/topic, admission state, exclusions |
| Snapshot | Content hash, fetched/checked dates, source-effective dates, extractor version, eligible content references |
| Extraction | Preserve headings, tables, page/section locations, fee conditions, units; remove navigation/repeated boilerplate |
| Identity normalization | Scheme code, ISIN, AMC, plan/option, verified aliases; reject unresolved joins |
| Fact store | Typed decimals/percentages/currency, source ID/location, effective date, verification, availability/conditions |
| Passage store | Stable passage ID, source snapshot, heading/page, full relevant condition, scope tags, search text |
| Index | Versioned scoped BM25 plus exact identity/field indexes; build once per activation |
| Activation | Reviewer-approved candidate becomes active atomically; retain prior versions for audit/rollback |

- The research collectors are preparation tools, not runtime agents. They do not auto-promote fetched content.
- Build a new investment corpus. Earlier domain datasets/policies do not enter this pipeline.
- `ExpenseFigure.basis` is `BER | TER | unverified`; verified BER and TER remain distinct fields.
- Use decimals with explicit units; calculation requests remain outside scope even though typed values exist.
- Preserve exit-load ladder boundaries and availability restrictions. An unresolved boundary remains unresolved.
- Video/contact/reference-only resources have separate roles. They do not enter the financial claim index by default.
- Source-use/privacy/context review must precede review-seed activation; a successful parser or hash match is insufficient.

### Versioned admission and source currency

- `CorpusVersions` imports the hash-checked P1.2 preparation through the composition root. Snapshot IDs and candidate IDs are immutable; a changed ID/hash requires a new preparation revision. Unsupported schemas, missing references, out-of-root snapshots and hash mismatches fail before the import transaction writes.
- Each protected candidate preview includes exact content/hash, scheme/plan identity, source bytes/hash, field/unit/conditions/location, independent dates, document/addendum references, exclusions and conflicts. A review binds to that candidate, intended role and currency disposition. The reviewer may be the shared operator or an explicitly authorized implementation review; both use the same checks and audit path.
- Financial facts, support/education/scheme passages, optional resources, private feedback and future explainers retain separate roles. Only facts and scoped official passages enter their respective indexes. The validated education extension is limited to the exact `growwmf.in` and `investor.sebi.gov.in` hosts; arbitrary subdomains remain blocked. Acquisition-host eligibility does not imply backend evidence admission.
- AMC documents on `assets-netstorage.growwmf.in` additionally require official download-catalog provenance. Shared action/currency aliases build the versioned BM25 index; sufficiency independently checks requested actions, periods and scheme identity. Missing typed fields may use exact reviewed term excerpts with complete units/conditions, never another field or scheme. Support retrieval selects at most two passages before one bounded alternate read; long complete procedures require qualified generation.
- Dated NAV/BER/TER requires a source-effective date, finite decimal, explicit unit and verified identity/basis. A complete undated Help procedure can use its labelled capture date. A fetch date cannot establish a PDF's currency; document/addendum review is required, and conflicting/quarantined records cannot be approved. Uncertain or superseded content stays excluded. Historical dated facts are rendered with their source date, never represented as live values.
- A build freezes candidate and admission hashes, snapshot hashes, identity/field indexes, scoped BM25 configuration, parser/schema identities, counts by role, all roster fields/topic dispositions and preserved original gaps/conflicts. Competing admitted field versions fail the build. Existing admitted knowledge is preserved during schema migration; migrated scheme fields use the precise admitted records.
- Activation checks the expected active pointer, build hash, exact current review decisions and snapshot references in one SQLite transaction. It retains earlier immutable builds for rollback. Retirement/revocation immediately withholds the affected evidence and clears dependent public replies/pending edits while retaining publication audit records. Unrelated additions preserve answers; rollback never silently reapproves a stale reply or retired record.
- Reply publication checks the exact source record inside its commit transaction. Intake atomically writes the privacy-safe question, one recurrence placeholder and a job; clarification updates the same signal rather than inserting a second submission. Reviewed feedback manifest/hash/count validation precedes atomic import, and revisions retain immutable context.

### Response implementation and provider configuration

- `EvidenceTools` exposes four typed reads; `Orchestrator` resolves verified aliases and scope; `RagService.agentic_rag` plans, checks sufficiency, renders or produces/reviews a candidate. One parent `Budget` owns every role/tool/repair attempt. Investor tools cannot read private imported reviews.
- `ResponseWorkflow` checkpoints `run_id`, input revision and immutable route/selection/artifact references through LangGraph/SQLite. Accepted input lives in the application store; source chunks, model messages and unvalidated output never enter graph state. A completed checked artifact resumes without another model call; clarification preserves cumulative budget.
- Model generation and independent review share a transient compound boundary. Findings match the current candidate attempt and every claim ID. One bounded repair receives explicit findings and gets a new review. Repeated candidates, unsupported fields/conditions, wrong dates, failed hard checks and exhausted budgets terminate safely.
- Release binds to the exact source/claim/artifact, policy, prompt, provider profile and enabled family. Typed fields and complete admitted excerpts use deterministic verification. Generated wording requires semantic findings and a source-specific live family qualification receipt; a client flag cannot enable it. Source retirement also fences stale approved-explainer dependencies.
- The composition root builds Azure OpenAI as primary and Groq as an explicitly configured fallback. Azure's request `model=` uses `AZURE_OPENAI_DEPLOYMENT`; optional `AZURE_OPENAI_MODEL_NAME` is descriptive metadata. An endpoint ending in `/openai/v1/` uses the OpenAI v1 client automatically; versioned resource endpoints use `AzureOpenAI` and the specified API version. Credentials stay in backend configuration.
- Each provider needs its own bounded four-role capability check. Fallback handles transient availability/rate-limit or account-allowance failure within the same parent call/deadline budget and records the actual vendor/model attempt. Shape/privacy/grounding failures do not switch providers. SDK retries are disabled; unknown usage remains conservatively reserved.
- The separate account ledger is shared by app, preflight and isolated live evals. Application and checkpoint stores remain separate. Worker claims/commits use a fencing token; public reads, imports and builds create no generation.
- The protected trace endpoint exposes safe stages, tool filters/IDs/gaps, checked artifacts and provider usage to reviewers. Human edits use the same identity/date/unit/citation/current-source checks, exact input version and independent publication decision.

Provider setup follows [.env.example](../.env.example) and the [Railway configuration](deployment-plan.md#railway-configuration). Client choices follow the [OpenAI quickstart](https://developers.openai.com/api/docs/quickstart), [Azure client migration guide](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/migration) and [Azure structured outputs guide](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/structured-outputs). These implementation references do not enter the financial corpus.

### Four read-only evidence tools

| Tool | Typed inputs | Bounded output / guard |
| --- | --- | --- |
| `lookup_fund_facts` | Verified fund ID, allowed field enum, corpus version | Values, units/basis, conditions, dates, source/evidence IDs; no arithmetic |
| `search_official_passages` | Topic, query, optional verified fund ID, corpus version | Ranked passage IDs/text/locations; source scope enforced before ranking |
| `get_review_evidence` | Reviewed import ID, explicit period, theme/filter, quote eligibility | Anonymous review IDs, rating/date, suitable exact spans; reviewer/weekly use only |
| `get_approved_explainer` | Canonical question key, corpus/policy dependency context | Current approved version and its underlying official evidence, or explicit miss/stale |

The `agentic_rag(RagRequest) → RagResult` facade is the specialist delegation boundary above these tools. It shares budget/run identity with its caller; it does not create an unbounded nested agent.

### Runtime retrieval and sufficiency

```mermaid
flowchart TD
  R[Verified intent and identity] --> E[Check approved explanation]
  E --> F[Choose exact facts or scoped passages]
  F --> T[Execute bounded read tools]
  T --> C[Check identity and source eligibility]
  C --> S{Evidence sufficient?}
  S -->|Yes| G[Group claims by official citation]
  S -->|No and budget remains| P[Alternate bounded plan]
  P --> T
  S -->|No further useful plan| L[Explicit evidence gap]
  G --> D[Structured candidate and review]
```

1. Resolve scheme/plan and requested field first; do not let a generic Help article displace a named-fund fact.
2. Check approved knowledge and its source dependencies; reuse current content rather than recalling model memory.
3. Select exact lookup for structured facts; select scoped passages for definitions/procedures/conditions.
4. Record actual tools, source IDs, filters, evidence attempts, and misses.
5. Assess **identity, applicability, completeness, consistency, freshness, and citation coverage**. Ranking position is not proof of support.
6. If useful, change query/tool scope within the same run; reject identical repeated plans.
7. Bind each factual claim to evidence. Produce only the supported scope or ask the user to split/clarify a compound question.

### Grounding and rendering

- Model output contains evidence IDs, not arbitrary URLs. Code resolves canonical official citation links.
- A rendered factual reply must meet R03 using **one official URL that supports all included factual claims**. Several passages from that URL are allowed.
- If required claims need incompatible citation sources, return an explicit scope/clarification outcome; do not attach one misleading citation.
- Explainers follow R06; two fragments/pages of the same canonical URL are not two distinct sources.
- Approved explainers are internal reusable knowledge, not the official financial authority. Preserve underlying sources when reused.
- Source-effective dates and snapshot-check dates are separate. The footer must not imply that a checked snapshot is a live quote.
- `QuestionOutcome` distinguishes factual reply, clarification, policy limitation, evidence gap, stale source, and technical failure. Operational notices use fixed safe UI copy; they do not fabricate citations or searched sources.
- Policy/limitation templates are reviewed product copy. Any newly composed limitation message follows human review; service/progress notices remain operational status.
- Optional official learning/contact cards follow R14 outside the factual reply's citation field.
- Reuse avoids unnecessary generation. A new question can receive the reused answer automatically if the reply release gate passes; no per-question human approval is required.
- Approved reply excerpts are versioned sub-artifacts of an explainer, with their own canonical question key, claim/source map, and R03-compatible rendering. Include each excerpt in the human-approved activation package.
- Reusing a full explainer does not waive reply shape/citation rules. If recomposition introduces new claims or wording, follow the generated-text semantic-review path.
- Reviewed typed facts can use a tested deterministic renderer. Existing approved explainer pages remain immediately readable.

### Scheduled source refresh and review staging

The existing single-service weekly loop calls the deterministic due-key scheduler; it makes no model calls. `INVESTORPULSE_NAV_REFRESH` and `INVESTORPULSE_REVIEW_FETCH` register jobs, while persisted reviewer switches pause execution. Claims carry attempt and lease fences into every mutation and completion. Expired claims cannot activate a corpus or stage an import. Recovery considers bounded older unfinished keys as well as the current key; exhausted incomplete work is failed, never done.

- NAV runs at 08:00 IST with bounded AMFI reads. Code checks the roster, Direct Growth identity/ISIN, positive value, source date and suspicious movement. Missing or late schemes retain prior facts and report individual freshness. The captured active pointer is checked after the read and again during activation. Replacement and retirement are atomic; interrupted scheduler-owned candidates are reconciled without changing unrelated decisions. `scheduled_nav_policy` can approve only dated NAV facts. BER/TER and scheme terms still require exact review.
- Review fetching runs Monday 06:00 IST for the completed week. A bounded subprocess isolates the unofficial adapter, restores verified TLS and projects only date/rating/text/opaque ID. UTC timestamps normalize to IST. Pagination and privacy exclusions are recorded; incomplete source coverage remains explicit throughout import and pulse synthesis.
- Fetched/manual rows remain private staging. Validation, sensitive-identifier filtering and quote opt-out happen before persistence. A reviewer reads the entire exact CSV and approves its SHA-256/count and intended source use. Approval, import and decision/event storage share one transaction. Quote reuse needs a separate explicit opt-in; rejection and concurrent decisions cannot leave an imported rejected file.
- `WeeklySchedule.use_weekly_imports` requires a receipt for the exact due week. Missing approval waits; it does not synthesize from another week. Approval permits private generation only, with independent pulse/explainer publication and external-action gates unchanged.

| Protected API | Contract |
| --- | --- |
| `GET /internal/schedules` | Read persisted status, next due, per-scheme NAV freshness and import waits; no execution |
| `POST /internal/schedules/{kind}` | Persist enable/pause switch |
| `POST /internal/schedules/{kind}/run` | Bounded claim; refuses paused or already-running jobs |
| `GET/POST /internal/review-imports/staged` | Private list/manual staging |
| `GET /internal/review-imports/staged/{id}` and `/file` | Coverage/sample and full exact sanitized CSV/hash/count |
| `POST /internal/review-imports/staged/{id}/approve` or `/reject` | Exact atomic decision; no public publication |

Official document dates are labelled `document`, disclosed fact dates `effective`, and retrieval dates `snapshot`. A corrected proof can invalidate an older approved package even when its text is unchanged; exact reviewer reactivation is required. Live generated qualification binds the source hashes, provider profile, prompt/policy and all participating routing/proof/schema code.

### Refresh, cache, and rollback

- Refresh creates a candidate snapshot; it does not mutate evidence referenced by an approved artifact.
- Activation checks every affected dependency. Changed/retired supporting evidence marks dependent artifacts stale; unrelated corpus additions do not invalidate all content.
- Cache keys include scope, relevant source hashes, corpus/schema, prompt/model, and policy versions.
- Persist approved artifacts with their evidence versions. A source rollback never silently reapproves a stale artifact.
- Keep research retrieval failures and comparative runs separate from live-agent acceptance.

## 5. Response sequence and graph state

### Reply release gate

“Confident” means the following verifiable conditions pass. It does not mean a model reports a high confidence score.

| Eligibility dimension | Required for automatic publication |
| --- | --- |
| Request | Supported factual intent, resolved scheme/plan where needed, no account-specific diagnosis or decision |
| Evidence | Admitted and currently eligible sources; every included claim supported; required conditions complete; R03 citation coverage |
| Output | Privacy, facts-only scope, typed values/basis/units, dates, safe rendering, and shape checks pass |
| Semantic support | Newly composed text passes AI review with no unresolved issues; faithful typed rendering or exact approved excerpt uses its verified deterministic path |
| Release family | This response family/renderer/model-policy combination is enabled after its required evaluation; current disable switch is clear |
| Version/origin | Exact current artifact/input/dependencies; system-produced or approved reuse, never an unapproved human edit |

The release service returns one typed decision:

- **Automatic publication:** all conditions pass; persist the answer, release record, question pointer, and job completion atomically. No reviewer click or notification is a dependency.
- **Needs human review:** safe candidate with complex interpretation, unresolved semantic uncertainty, or an unqualified family. Store privately with reason codes; show accurate queue status and relevant approved knowledge.
- **Clarification/limitation:** missing identity, evidence, or supported scope. Show the reviewed fixed notice and actual searched-source references where applicable; offer official Groww help links.
- **Blocked:** privacy, scope, grounding, or shape failure. Withhold the candidate, apply bounded repair where appropriate, and expose only safe status/issues.

A semantic pass cannot compensate for failed hard checks. Human review must establish evidence support and pass the same hard controls before publication.

- Check current source eligibility, input/artifact version, policy, and family switch again when committing publication.
- Store a `ReplyReleaseDecision` with method/reason codes, source/check references, policy/family version, and artifact hash.
- Record the semantic verifier separately as AI review, typed renderer, approved excerpt, or human review with its proof reference. Reuse must not fabricate a fresh model-review event.
- Snapshot eligibility follows the source-admission/retirement policy. A dated reviewed value is labelled with its effective date; automatic release does not turn it into a live quote.
- The client never supplies an automatic-release flag. Only the trusted release service can create an automatic publication record.
- Show “Answered from our sources” versus “Reviewed by support” from recorded method, without a confidence percentage.
- “Immediate” means no human-review wait after automated checks finish; it is not a zero-latency or live-price promise.
- Never stream unchecked candidate tokens. Publish the complete checked answer.
- An automatic answer does not become approved reusable knowledge automatically. Explicit knowledge activation prevents unreviewed answers from recursively grounding later answers.
- Investor-requested handoff is deferred. Keep automatic answers and saved evidence available; uncertainty remains in the protected reviewer queue.
- A compound question may receive an independently supported portion with `coverage=partial`, explicit answered/unresolved scopes, and a clear limitation. Queue the unresolved part on the same question; never label the whole question resolved or hide uncertainty.
- Partial release still meets every gate condition for its stated scope. If the parts cannot be safely separated, clarify or withhold the candidate instead.

```mermaid
sequenceDiagram
  actor U as Investor
  participant B as Web proxy
  participant API as Intake and review API
  participant DB as App database
  participant W as Worker
  participant O as Orchestrator
  participant R as RAG specialist
  participant T as Evidence tools
  participant V as Reviewer and validators
  participant G as Reply release service
  actor H as Human reviewer
  U->>B: Submit question and stable key
  B->>API: Authenticated owner-scoped request
  API->>API: Privacy and input checks
  API->>DB: Atomically save safe question and job
  API-->>B: Receipt and checking status
  W->>DB: Claim job and reserve budget
  W->>O: Route pinned request
  O-->>W: Verified route or clarification
  alt Supported route
    W->>R: Delegate typed RAG request
    R->>T: Bounded read-only tool calls
    T-->>R: Scoped evidence and gaps
    R->>V: Transient candidate and evidence
    V-->>R: Checked support or bounded repair findings
    R-->>W: Safe candidate and check references
    W->>G: Decide release eligibility
    alt Automatic release eligible
      G->>DB: Publish exact answer, release record and any partial-scope ticket atomically
    else Human review required
      G->>DB: Store private candidate and exception status
      H->>API: Inspect evidence and approve checked version
      API->>G: Validate exact human publication decision
      G->>DB: Publish with human review record
    else Hard checks fail
      G->>DB: Store safe blocked outcome
    end
    U->>B: Read question status
    B->>API: Owner-scoped read
    API-->>B: Published answer or safe exception status
    B-->>U: Answer with source/date or accurate next step
  else Clarification or limitation
    W->>DB: Save safe notice and clarification state
    U->>B: Select verified clarification option
    B->>API: Resume same question and expected revision
    API->>DB: Enqueue checked resume without another signal
  end
```

### State and checkpoint contract

| Channel | Writer / update rule |
| --- | --- |
| `RunIdentity` | Code; immutable job/question ID, input revision, corpus/prompt/model/policy versions |
| `SafeInput` | Intake only; immutable sanitized text and selected verified clarification IDs |
| `RouteDecision` | Orchestrator phase; replace for the current input revision |
| `RetrievalAttempt` | RAG phase; attempt ID, plan, evidence IDs, searched sources and gaps |
| `ReviewFindings` | Reviewer phase; replace and match the current candidate attempt |
| `ValidatedArtifactRef` | Acceptance/persistence service only; ID/hash/version of stored safe artifact |
| `ReleaseDecisionRef` | Code-owned release service; exact attempt/version, method, checks, eligibility or escalation reasons |
| `BudgetRef` | Code-owned ledger reference; models cannot reset it |
| `Events` | Safe append-only events deduplicated by stable event ID |

- Do not merge failed-attempt evidence/findings into a new attempt without explicit selection.
- Do not store provider message histories, full source pages, or chain-of-thought in checkpoints.
- **Candidate generation/review is a compound graph node:** A2/A3 remain distinct roles, but unvalidated free text stays transient inside the node.
- The provider adapter runs privacy checks immediately. The compound node emits a privacy/shape-safe checked artifact/reference or safe issue codes; a review-required artifact remains private until publication.
- Apply the same transient boundary to pulse/explainer candidates and reviewer edits.
- Clarification suspends active work; a checked resume targets the same question and expected input revision. It does not reset budgets or create another recurrence count.
- Automatic publication completes within the response job. Exception review is a database workflow after generation finishes; never hold a worker lease or model deadline while waiting for a human.

## 6. Weekly loop and support connection

```mermaid
sequenceDiagram
  participant S as Scheduler or reviewer
  participant API as Weekly service
  participant DB as App database
  participant W as Worker
  participant A as Weekly specialist
  participant C as Deterministic analytics
  participant R as RAG specialist
  participant V as Reviewer and validators
  actor H as Human reviewer
  S->>API: Request specified completed IST week
  API->>DB: Enqueue unique pinned weekly job
  W->>DB: Claim job and load reviewed import
  W->>A: Classify bounded sanitized batches
  A-->>C: Versioned theme assignments
  C->>C: Validate assignments and compute counts
  C->>DB: Read accepted question recurrence
  C-->>A: Headline aggregates and eligible quote spans
  A->>V: Pulse candidate and exact review evidence
  A->>R: Request official evidence for explainer
  R-->>V: Factual explainer candidate and sources
  V-->>W: Validated artifacts or explicit gaps
  W->>DB: Save independent artifact versions
  H->>API: Review pulse and activate explainer
  API->>DB: Record separate approvals
  Note over API,DB: Docs and Gmail actions need their own previews and approvals
```

### Deterministic analytics

- Scheduler requests the preceding completed week at Monday 09:00 `Asia/Kolkata`; persist UTC timestamps and explicit IST boundaries.
- On restart, derive a due run from stored schedule/run keys. Never rely on an in-memory timer having fired.
- Manual runs use the same enqueue/identity contract.
- Deduplicate reviews by stable anonymous source reference; never use reviewer names as identifiers.
- Use a versioned taxonomy with a primary theme or explicit generic/unclassified state. Secondary tags do not inflate headline counts.
- Code derives theme counts, denominators, ordering/tie-breaks, and selected quote totals. Models cannot write these metrics.
- Scope headline and optional trailing context separately; apply [Research's count/quote rules](research.md#review-evidence).
- Quote selection returns original sanitized spans with offsets/context. Code verifies exactness; the model does not rewrite a quote.
- Failed batch classification is visible as incomplete coverage. Never report a subset as a complete week's analysis.
- Batch outputs have stable IDs and replace only their own assignments. The weekly graph joins all selected batch outcomes before computing headline aggregates.
- Pulse and explainer branches own separate candidate/findings fields. Completion records each branch's valid artifact or explicit gap; it never substitutes one branch's review for the other.

### Recurrence and explainer reuse

```mermaid
flowchart LR
  Q[Accepted question ID] --> K[Canonical intent, scheme, field key]
  K --> C[IST week submission count]
  C --> S[Separate support recurrence signal]
  S --> E[Officially grounded explainer candidate]
  E --> H[Human activation]
  H --> L[Approved library]
  L --> R[Later scoped retrieval]
```

- Count each accepted question ID once. Reads, retries, edits, and clarification do not add counts.
- Resolve pending identity before assigning an equivalent-question key. If resolution changes, move the same signal atomically rather than add another.
- Key specificity matters: BER, TER, a generic expense request, and a redemption procedure are not automatically equivalent.
- Policy-limited/advice requests can have separate operational categories; they do not become factual support-equivalence counts.
- R07's threshold belongs in the brief. Count submissions, not unique people; recurrence is not an app-review theme.
- An approved explainer links to its triggering signal, claims, and official source dependencies.
- A later question reads the active version, validates dependencies, and records actual reuse. No fabricated reuse metric.

Weekly identity includes period, review-import hash, taxonomy, recurrence revision, corpus, and prompt/model/policy versions. Same identity returns the same stored run. Changed inputs produce a new candidate run; they do not overwrite a published pulse.

The local P3 adapter defaults to a no-model baseline; explicit model mode uses the verified application gateway and shared account ledger. SQL pins imports/review revisions/signals and owns the job fence, batch outcomes and assignments; LangGraph checkpoints contain run references and stage-completion flags. The separate weekly worker does not occupy the response worker while processing. Pulse and explainer findings remain distinct even when one branch fails. An absent two-source explainer is an evidence gap, not permission to add unrelated citations. General exit-load meaning requests have a narrow education route and canonical source-search wording; they do not request a scheme. Rate/amount questions retain the verified scheme-fact path.

Wording-independent keys cover general mandate setup, UPI overview, SIP overview and BER/TER explanation. Amount/date/limit/cancellation and account-specific procedures retain distinct scopes; scheme field keys keep BER, TER and combined requests separate. Accepted question origin is assigned by the authenticated API role. Investor and reviewer-validation signals are grouped separately, with an independently pinned question week; a current validation question is never backdated into the headline review week. Approved reuse is rechecked at retrieval, reply commit and saved-answer reads, including every underlying source dependency. Compound BER/TER excerpts retain both source records even when their citation URL is shared; URL deduplication never removes a claim dependency. Public pulse counts include generic and failed-classification rows; private review IDs, full context, raw question text and operational findings stay behind Reviewer Mode.


Classification uses compact per-batch aliases mapped by code to immutable review revisions and a bounded theme enum. Classification cache identity is independent of synthesis prompt identity. Synthesis samples complete contexts across the selected themes and uses compact evidence aliases in a separate `evidence_ids` field for each action. Code verifies distinct references from the action’s own theme, verb/word/character limits and prohibited content before a separate semantic reviewer. That reviewer checks each linked report for unsupported assertions, scope expansion and material omitted conditions; a concise inspection suggestion need not summarize unrelated symptoms. Attempt/hash/reason codes and private reference links are retained in protected traces without model-written prose. A bounded repair cannot bypass that review. If complete checked assignments exist but generated synthesis fails, the protected `reviewable-draft` action creates a new, explicitly partial deterministic artifact with exact quotes, code-owned counts and conservative inspection ideas. It preserves the failed source run, makes no model calls and still requires exact human publication approval. It does not turn rejected wording into an approved report.


## 7. Human review and edits

Human review is for exceptions, human edits, and weekly artifacts. Routine eligible replies already appear through the release gate.

- Queue tabs distinguish **Needs review** and **Answered history** for audit.
- Complex factual interpretation may need a human; investment advice, transactions, and account diagnosis remain outside scope.
- Human edits create private versions and always need explicit human approval, even if their text would otherwise satisfy automatic eligibility.
- A human can resolve an AI uncertainty with recorded official evidence/semantic findings or a rewritten checked answer. Unsupported claims and failed hard controls cannot be approved.
- Withdrawal targets one published answer version; retain history and show a safe correction/withheld status. A replacement human edit follows the ordinary approval path.

```mermaid
sequenceDiagram
  actor U as Investor
  participant API as Question and review services
  participant DB as App database
  actor H as Human reviewer
  U->>API: Submit a factual question
  API->>DB: Save question and evidence; queue uncertainty
  API-->>U: Stored answer or actual review status
  H->>API: Read existing answer or draft and evidence
  H->>API: Edit with expected draft version
  API->>API: Privacy and hard checks before persistence
  API->>DB: Create only that draft's new version
  API->>DB: Enqueue semantic recheck if needed
  H->>API: Approve checked current version
  API->>DB: Record target-specific approval and human publication
  API-->>U: Approved answer through status read
```

| Operation | Allowed state change | Guard |
| --- | --- | --- |
| Edit draft | Private immutable version of that draft; explicit human approval required | Expected version, privacy/shape checks before storage, semantic recheck; no automatic release |
| Reject draft | Only that target version becomes rejected | Reviewer authority and expected version |
| Publish eligible reply | Automatic record and public pointer for that exact version | Code-owned gate, current dependencies and family switch |
| Approve exception/edited reply | Human record and publication of only the checked current version | Source eligibility, hard checks, established semantic support, version match |
| Withdraw reply | Withhold only the selected published version and record reason | Reviewer authority, expected version; preserve history |
| Activate explainer | Set active pointer to the checked selected version | Underlying source dependencies and R06 |
| Approve pulse | Record approval on that pulse version | Actual counts, evidence, scope, output checks |
| Approve external action | Only that action's exact effect specification | Independent preview/version/destination approval |

- Reviewer edits do not create question submissions, alter other drafts, regenerate a pulse, or authorize external actions.
- Store immutable versions, human approvals, and separate publication records. The UI distinguishes an older automatic/human-published answer from a newer pending human edit.
- Enforce one automatic publication per question/artifact version. Later human verification records its own decision without overwriting the original automatic-release history.
- A still-valid older published answer remains an identifiable historical version. Changed source eligibility can withhold it.
- Check the origin artifact version again at action dispatch. An old approval cannot authorize changed content.
- Confirmed external effects remain immutable history; edits do not rewrite what happened.
- Connect with Human is deferred. The investor handoff route is absent; legacy `human_status` records remain readable for persistence compatibility. Official Groww contact cards stay separate from reviewer exception handling.

## 8. Domain data and lifecycle

### Main records

| Record | Required fields / invariant |
| --- | --- |
| `SourceSnapshot` / `Passage` | Canonical/source URLs, scope, hash, dates, locations, admission/version; immutable activated evidence |
| `Fund` / `FundFact` | Code/ISIN, AMC/plan/option, verified aliases, typed value/unit/basis, conditions, source/date |
| `ReviewImport` / `Review` | Manifest/hash/period, anonymous source ref, UTC date/rating, sanitized text, privacy and quote-suitability status |
| `Question` / `QuestionSignal` | Opaque owner, sanitized input/revision, accepted time, canonical key; unique signal per question |
| `Draft` / `ArtifactVersion` | Kind/parent ID, version/hash, safe structured content, claims/evidence, checks, source dependencies |
| `Approval` | Human target kind/ID/version/hash, reviewer ref, decision/time; immutable record |
| `ReplyReleaseDecision` / `ReplyPublication` | Gate/policy/family version, checks/evidence, method `automatic \| human`, coverage/answered and unresolved scopes, target version/hash, publication/withdrawal time; never fabricate human approval |
| `HumanTicket` | Existing question/owner/draft refs, state, safe events; no private contact fields |
| `WeeklyRun` / `ThemeAssignment` | Pinned run key, scope/taxonomy, review assignments, deterministic aggregates, coverage |
| `ExplainerActivation` | Active artifact version, question key, approval, source dependency state |
| `Job` / `StageResult` | Input hash, kind, lease/fence, attempt/stage, pinned versions, budget, status/result ref |
| `Action` / `EffectAttempt` | Tool, exact normalized payload/destination, origin version, key/hash, approval, outcome/ref |
| `UsageReservation` / `Event` | Stable attempt/event ID, quota reservation/actual/unknown usage, safe timing/error metadata |

```mermaid
erDiagram
  QUESTION ||--o{ DRAFT : has
  QUESTION ||--o| HUMAN_TICKET : requests
  QUESTION ||--o| QUESTION_SIGNAL : contributes
  DRAFT ||--o{ ARTIFACT_VERSION : versions
  ARTIFACT_VERSION ||--o{ APPROVAL : reviewed
  ARTIFACT_VERSION ||--o{ REPLY_PUBLICATION : released
  REPLY_RELEASE_DECISION ||--o| REPLY_PUBLICATION : may_publish
  ARTIFACT_VERSION }o--o{ SOURCE_SNAPSHOT : grounded_in
  WEEKLY_RUN ||--o{ THEME_ASSIGNMENT : records
  REVIEW_IMPORT ||--o{ REVIEW : contains
  REVIEW ||--o{ THEME_ASSIGNMENT : receives
  WEEKLY_RUN ||--o{ ARTIFACT_VERSION : produces
  ARTIFACT_VERSION ||--o{ ACTION : originates
  ACTION ||--o{ EFFECT_ATTEMPT : records
  JOB ||--o{ STAGE_RESULT : persists
```

### State transitions

Durable job execution:

```mermaid
stateDiagram-v2
  [*] --> Queued
  Queued --> Running: atomic claim
  Running --> AwaitingClarification: identity unresolved
  AwaitingClarification --> Queued: checked resume
  Running --> Completed: stored artifact or safe outcome
  Running --> Failed: service or budget failure
  Running --> RecoveryRequired: interrupted stage needs inspection
  RecoveryRequired --> Queued: safe bounded resume
```

Reply-version lifecycle; clarification and fixed limitations are separate question outcomes:

```mermaid
stateDiagram-v2
  [*] --> Checking
  Checking --> PublishedAutomatic: release gate passes
  Checking --> NeedsHumanReview: safe exception
  Checking --> Blocked: hard check failure
  NeedsHumanReview --> PublishedHuman: checked human decision
  NeedsHumanReview --> Rejected: target rejected
  PublishedAutomatic --> Withheld: source stale or withdrawal
  PublishedHuman --> Withheld: source stale or withdrawal
```

- Job completion means execution finished. An eligible reply is already published; an exception can still await human review.
- Reply versions have checking, automatic-publication, human-review/publication, blocked, rejected, and withheld outcomes. An edit creates a new version; it does not mutate the published version.
- Pulse/explainer versions retain their explicit human approval/activation lifecycle.
- Stale source dependencies are a separate eligibility flag; neither automatic release nor human approval erases staleness.
- Public reads expose published automatic or human-reviewed replies and safe status only. Unreleased candidates/check findings stay reviewer-only.
- A draft container can hold reply, pulse, or explainer versions. The review API checks the kind-specific contract before publishing a reply, approving a pulse, or activating an explainer.
- Database constraints/indexes cover owner/question lookup, signal uniqueness, week/import/theme lookup, job claim order, artifact versions, and effect keys.

## 9. API contracts and sessions

Browser routes use a Next.js `/api` proxy; the table below names backend contracts. Pydantic/OpenAPI owns schemas; generated frontend types and drift checks prevent a second handwritten contract.

| Endpoint | Authority | Behaviour |
| --- | --- | --- |
| `POST /questions` | Public session | Safe text/key → atomic receipt; new execution returns 202 |
| `GET /questions` | Same owner | Latest stored questions; owner-scoped read limit from App Efficiency |
| `GET /questions/{id}` | Same owner | Published reply with delivery method/coverage/source dates, separate human-review status, safe clarification; no generation |
| `POST /questions/{id}/clarifications` | Same owner | Verified choice and expected input revision → resume same question |
| `GET /knowledge`, `/funds`, `/sources` | Public | Admitted facts/FAQ excerpts/curated resources only; candidate records remain private |
| `GET /resources` | Public | Source-checked institutional support links; no investor contact fields |
| `GET /explainers` | Public | Current activated explainers with official sources; stale dependencies are withheld |
| `GET /pulses`, `GET /pulses/{id}` | Public | Latest published version per week / exact published public projection; unpublished IDs return not found |
| `GET /internal/drafts`, `GET /internal/drafts/{id}` | Reviewer | Exception/human-request tabs and answered audit history; safe evidence/versions |
| `PATCH /internal/drafts/{id}` | Reviewer | Expected version + safe structured edit → checked new version |
| `POST /internal/drafts/{id}/decisions` | Reviewer | Exact target version + human approve/reject; never automatic authority |
| `POST /internal/drafts/{id}/withdrawal` | Reviewer | Withhold selected published reply and record correction reason |
| `GET /internal/dashboard` | Shared reviewer | Private queue, candidate knowledge, imports/counts, draft pulses, capability status |
| `GET /internal/workspace` | Shared reviewer | Bounded authenticated schema/auth discovery; no generation or Google write |
| `POST /internal/effects`, `GET /internal/effects/{id}` | Shared reviewer | Prepare/read exact independent artifact/target/payload preview; forced dry run |
| `POST /internal/effects/{id}/decisions` | Shared reviewer | Exact action version/hash review; approve/reject only this action |
| `POST /internal/effects/{id}/dispatch`, `/reconciliation` | Shared reviewer | Persist intent and single approved dispatch, or read-only uncertain-outcome reconciliation |
| `GET /internal/knowledge/{id}`, `POST /internal/knowledge/{id}/admission` | Shared reviewer | Exact candidate/hash preview and explicit source admission |
| `GET /internal/weekly-runs/{id}/evidence` | Shared reviewer | Pinned private review records for the selected run |
| `POST /internal/pulses/{id}/publication` | Shared reviewer | Version/hash plus explicit quote/context/public-reuse approval → publish exact public view |
| `POST /internal/review-imports` | Reviewer | Bounded reviewed CSV/manifest → sanitized import receipt |
| `POST /internal/weekly-runs`, `GET /internal/weekly-runs/{id}` | Reviewer/scheduler | 202 pinned job receipt / saved branch outcomes; no generation on GET |
| `GET /internal/weekly-runs/{id}/trace`, `GET /internal/pulses/{id}` | Shared reviewer | Private pinned inputs, batch outcomes/usage and exact stored preview |
| `GET /internal/review-imports`, `POST /internal/weekly-schedule` | Shared reviewer | Safe import receipts / enable or disable persisted Monday 09:00 IST catchup using selected imports |
| `GET /internal/explainers`, `GET /internal/explainers/{id}`, `POST /internal/explainers/{id}/activation` | Shared reviewer | Exact candidate package / version-hash activation with separate source and excerpt review |
| `POST /internal/actions`, `GET /internal/actions/{id}` | Reviewer | Prepare/read immutable exact preview and status |
| `POST /internal/actions/{id}/decisions` | Reviewer | Approve/reject exact payload/version; approval enqueues dispatch |
| `POST /internal/actions/{id}/reconcile` | Reviewer | Read-only provider evidence or recorded manual reconciliation |
| `GET /jobs/{id}` | Owner or reviewer | Stored progress/result; polling never resumes work |

### Hero submission and public pulse boundary

- Public browser routes and interaction/copy live only in [UX](ux-design.md#public-screens-and-navigation).
- The homepage composer calls the same submission service as chat. Privacy-safe intake commits the question/job before navigation; only the returned ID enters the URL.
- Retries retain the key; chat/status/history reads never create new jobs or recurrence records.
- The Next.js document proxy establishes the signed HttpOnly anonymous cookie before client API calls. Public API reads do not create/replace it; direct question submissions can establish a missing cookie. This prevents concurrent knowledge/history responses from replacing the owner of an accepted question.
- Saved-question polling retries temporary read failures within a small bound and offers an explicit read refresh. Missing/denied ownership stops automatic retry; clarification resumes the same saved question through the same polling lifecycle.
- One admitted knowledge store supplies FAQ/KB/home content. Financial facts carry per-field source dates/basis; an excerpt is not automatically a canonical explainer.
- Public pulse views are a typed allowlist of period, coverage, counts/themes, cleared quote text, suggested actions and canonical recurrence labels. Exclude private question/review text, quote IDs, hashes and operational fields.
- Reviewer publication binds the exact version/public payload hash and explicit public-reuse/context checks. No new summary is generated after approval.
- Review records are immutable revisions with a canonical source reference. Runs select the latest revision per reference and pin their evidence IDs; published context does not drift when a later import arrives.
- Retain prior published versions. Listing selects the latest published version per week; a draft never replaces it automatically.
- This publication is independent of source admission, human reply decisions, explainer activation and Docs/Gmail approval.

### Reviewer Mode to public pulse sequence

This sequence connects the private workbench to public reading. The [weekly workflow](#6-weekly-loop-and-support-connection) owns generation; this boundary owns access and exact-version publication.

```mermaid
sequenceDiagram
  actor H as Human reviewer
  participant R as Reviewer Mode
  participant N as Next.js server
  participant API as FastAPI
  participant DB as App database
  participant P as Public Pulse screen
  H->>R: Log in with shared credentials
  R->>N: POST /api/reviewer/session
  N-->>R: Server-validated signed reviewer session
  R->>N: Read private draft and evidence
  N->>API: Authenticated reviewer request
  API->>DB: Read selected draft and pinned evidence
  DB-->>API: Exact version, preview and evidence
  API-->>N: Reviewer-only result
  N-->>R: Private review view
  H->>R: Approve and publish inspected version
  R->>N: Version/hash and quote/public-use checks
  N->>API: POST /internal/pulses/{id}/publication
  API->>API: Check authority, version, content and quote evidence
  API->>DB: Save exact publication and reviewer event
  API-->>N: Stored publication confirmation
  N-->>R: Published status
  P->>N: Read published week without reviewer login
  N->>API: GET /pulses or /pulses/{id}
  API->>DB: Read published public view only
  DB-->>API: Cleared report; no private records
  API-->>N: Public result
  N-->>P: Published pulse
```

If the draft/version changed, reject publication with a conflict and reload the preview. A pending or rejected draft leaves the prior published week available. Public reads do not regenerate content, expose private evidence, or authorize an MCP action.

### Identity and error contract

- Public ownership uses a signed Secure HttpOnly anonymous session cookie. IDs alone do not grant access.
- The proxy validates sessions, overwrites client-supplied owner/role headers, and authenticates to FastAPI with a server-only credential.
- FastAPI trusts forwarded identity only on an authenticated proxy request; every repository operation still scopes ownership/role.
- Reviewer login uses one configured username/password in the Next.js server, a signed HttpOnly session and logout. No individual team accounts or investor login are required. The BFF `/api/reviewer/session` handles login/status/logout; Architecture does not add a second backend password store.
- Cookie writes require origin/CSRF checks. Avoid question text in URLs, access logs, or analytics.
- Idempotency is scoped to owner/operation. Compare canonical sanitized input; changed input under the same key returns 409.
- Edits/decisions require expected version; stale writes return 409. Invalid input returns 422; quota/rate denial returns 429.
- Errors use `{code, message, retryable, request_id}`, with safe messages and no raw SDK exception.
- Stable outcome/error families: `CLARIFICATION_REQUIRED`, `POLICY_LIMITATION`, `EVIDENCE_GAP`, `SOURCE_STALE`, `SERVICE_UNAVAILABLE`, `BUDGET_EXHAUSTED`, `VERSION_CONFLICT`, `ACCESS_DENIED`, `OUTCOME_UNKNOWN`.
- Rejected sensitive input is not saved to an error record. Review imports must be bounded/transient before sanitization; configure upload handling to avoid raw disk spill.

## 10. MCP integration: reuse and refinement

### What we reuse

| Reference | Reusable lesson/component | Capstone refinement |
| --- | --- | --- |
| [MCP application](../../mcp-server-learning/src/app.ts) and [write coordinator](../../mcp-server-learning/src/policy/write-coordinator.ts) | Shared policy gates, preview/live separation, durable claims, safe result mapping | Keep separate service; invoke only capstone-allowlisted capabilities |
| [MCP schemas](../../mcp-server-learning/src/schemas/docs.ts) | Exact document/append contracts | Validate advertised deployed schemas; no invented revision/status arguments |
| [MCP email schemas](../../mcp-server-learning/src/schemas/email.ts) | Draft confirmation and operation status | Weekly internal draft only; no investor email flow or send tool |
| [M3 MCP client](../../m3-weekly-pulse-groww/src/groww_pulse/integrations/mcp_client.py) | SDK session, discovery, request/result bounds, transport allowlist, safe evidence | Narrow allowed calls and exact per-action arguments; no unneeded preview/send |
| [M3 delivery coordinator](../../m3-weekly-pulse-groww/src/groww_pulse/delivery.py) | Immutable reviewed packages, identity checks, persisted effects | Use versioned app artifacts rather than file-path approval; independent append/draft actions |
| [M3 Gmail reconciliation](../../m3-weekly-pulse-groww/src/groww_pulse/integrations/gmail.py) | Match stored operation key/hash/reference before accepting confirmation | Support draft status only; preserve unknown outcomes without new-key retry |
| [Shared lessons](../../common-folder/SOP/project-learnings.md) | Code-owned metrics, bounded calls, state ownership, hosted checks | Apply to the new corpus and two graphs; no domain-policy copy |

Reuse is selective adaptation, not importing the entire M3 application. Its document create/replace workflow, saved-draft send, visitor-email pipeline, old source sets, and earlier approval policy are outside this Release 1 integration.

### Client, protocol, and authorization

- Use the official Python MCP SDK over authenticated Streamable HTTP, following M3's session/transport pattern and the actually installed SDK interfaces. The narrow adapter denies redirects, external schema references, unapproved tools/arguments, compressed or oversized responses and automatic HTTP write retries.
- Configure a credential-free HTTPS `/mcp` endpoint; do not embed credentials in its URL.
- P0 initializes a session, discovers tools/paginated schemas, validates planned arguments, checks Google authorization, and runs forced previews.
- Record selected structural schemas/capabilities and safe errors; omit account email, access/session tokens, raw bodies, and secrets.
- Separate **MCP resource authorization** from **Google OAuth authorization**:
  - MCP client needs read plus Docs/Gmail write permissions for approved dispatch.
  - Google needs `documents` and `gmail.compose` for this workflow.
  - The broad compose scope is constrained by client/server tool gates; it is not permission for the application to send.
- Prefer exact document IDs and exact configured internal recipient addresses. Agents/public users cannot choose these destinations.
- Global/server feature gates and allowlists remain independent enforcement layers.
- Client confirmation flags reflect a persisted application approval; a model-provided boolean is never authorization.

### Release 1 tool surface

| Tool | Required capstone arguments | Accepted result / use |
| --- | --- | --- |
| `google_auth_status` | Empty object | Validate current authorization/capabilities; not proof of target access |
| `google_docs_get_document_info` | `document_id`, optional explicit `tab_id` | `status=ok`, target metadata; check exact configured target |
| `google_docs_read_document` | Same target fields | Bounded paragraph text/tab/revision for inspection/reconciliation; not complete rich-document verification |
| `google_docs_append_text` | `document_id`, `text`, `separator`, stable `idempotency_key`; optional `tab_id`; live `confirm_append=true` | `status=appended`, matching document reference and character count |
| `gmail_create_draft` | Configured `to`, exact `subject/body`, stable `idempotency_key`; live `confirm_create_draft=true` | `status=draft_created`, valid `draft_id`; explicitly not sent |
| `gmail_get_operation_status` | `tool=gmail_create_draft`, exact `idempotency_key` | Local durable state/hash/confirmed references; read-only reconciliation |

- Force `dry_run=true` and false confirmations for previews at the transport boundary.
- Preview results are `status=dry_run`; they neither prove Google target access nor create an effect.
- Append separators are `none | newline | blank_line`; the exact prefix is part of the inserted payload and Unicode character count.
- The append input has **no client-supplied required revision field**. The server's metadata/batch path owns its supported revision guard.
- No generic Docs-operation-status tool exists in this source. Do not call Gmail status for a Docs action.
- Disable/deny `gmail_send_email`, `gmail_send_draft`, `google_docs_create_document`, and `google_docs_replace_text` in the capstone client. The app does not require their live gates.

### Exact artifact and effect preparation

1. Render the approved pulse/explainer content deterministically from stored versions.
2. Prepare **two independent** effect specifications: Docs target/tab/separator/text; Gmail recipients/subject/body.
3. Include source artifact versions, renderer version, normalized destination, payload hash, and stable action key.
4. Show the exact inserted Docs text, including separator, and exact Gmail body/recipients. Do not regenerate after approval.
5. A Gmail draft may reference the configured Doc without claiming that an append already succeeded. If the reviewer requests confirmed-publication wording, require confirmed append before that specification can be prepared.
6. Any changed content/destination creates a new preview/action version and needs its own approval.

### Approved external-action sequence

```mermaid
sequenceDiagram
  actor H as Human reviewer
  participant API as Action service
  participant DB as App ledger
  participant D as Dispatcher
  participant MCP as Workspace MCP
  participant G as Google
  H->>API: Prepare exact effect preview
  API->>MCP: Forced dry-run call
  MCP-->>API: Preview only
  API->>DB: Save immutable specification and preview
  H->>API: Approve exact action and version
  API->>DB: Save approval and enqueue dispatch
  D->>DB: Claim, recheck approval, persist dispatch intent
  D->>MCP: Exact live call with stable key and confirmation
  MCP->>MCP: Check auth, gates, allowlists and durable claim
  MCP->>G: One Google write attempt
  alt Confirmed result
    G-->>MCP: Provider reference
    MCP-->>D: Confirmed normalized result
    D->>DB: Save confirmed reference and outcome
  else Response lost or outcome uncertain
    MCP-->>D: Error, timeout or uncertain state
    D->>DB: Record unknown outcome
    H->>API: Request reconciliation
    API->>MCP: Read-only evidence where supported
    MCP-->>API: Status or bounded document content
    API->>DB: Record evidence and confirm only when established
  end
```

### Effect state and uncertainty

```mermaid
stateDiagram-v2
  [*] --> Prepared
  Prepared --> Rejected: exact action rejected
  Prepared --> Approved: exact action approved
  Approved --> Dispatching: intent saved before call
  Dispatching --> Confirmed: validated provider result
  Dispatching --> Failed: definitive no-effect result
  Dispatching --> Unknown: possible effect or lost response
  Unknown --> Confirmed: reconciliation establishes effect
  Unknown --> ReconciliationRequired: evidence insufficient
```

- Persist intent before calling MCP; the MCP server separately persists its own claim before Google dispatch.
- Same key + same normalized payload can replay a recorded confirmation; changed payload conflicts.
- After a possible dispatch, neither lease expiry nor a restored database proves that no effect occurred.
- Disable automatic write retries, including client/SDK/auth replay. Retry safe reads only within bounded deadlines.
- The application effects ledger has its own prepared/approved/dispatching/confirmed/failed/unknown states and fence. Expired dispatch intent becomes unknown; it is never claimed as a fresh write job. An uncertain action blocks another action of the same kind to the same target, including changed artifacts or keys.
- Pre-dispatch authorization/feature checks are read-only. Unavailable capability keeps an existing exact approval pending with a bounded backoff and no write attempt; a changed/withdrawn source blocks the action. Successful reply/pulse/explainer decisions never populate this approval ledger.
- Gmail reconciliation matches `operation_state=succeeded`, the server’s normalized email hash (including empty cc/bcc) and a valid draft reference. Docs matches one exact separator/marker/block in the configured tab; missing or duplicate markers cannot establish absence or success.
- For Gmail, match returned operation payload hash to the server's normalized email representation and verify the draft reference. `not_found`, `dispatching`, or `uncertain` does not permit another creation.
- For Docs, use an exact visible action marker in the approved appended block plus bounded readback/manual inspection of the configured target. The marker is operational metadata outside the pulse body.
- Finding one exact marker/block can establish observed presence; absence from a bounded read is not proof of no append. Ambiguous/duplicate matches remain unresolved.
- Docs paragraph readback does not verify layout, all rich content, or recipient access. Record those checks separately.
- A definitive refusal can support a newly authorized corrected attempt. An unknown result cannot be bypassed with a new key.
- A confirmed Gmail draft proves draft creation, not email delivery. No automatic send follows.

## 11. Durable work, consistency, and recovery

| Boundary | Persistence / recovery rule |
| --- | --- |
| Submission | Save safe question, unique signal placeholder, and job in one transaction |
| Job claim | Atomic state/lease/fencing token; expired old worker cannot commit a new result |
| Model/tool attempt | Persist budget reservation before call; successful safe stage result uses a stable attempt identity |
| Artifact completion | App DB stores artifact/checks and completion; eligible reply publication/decision/pointer commit in the same transaction |
| Graph checkpoint | Safe control-flow state only; App DB owns results, publication, human approval, and effects |
| Human decision | Compare expected target version and commit only that transition |
| External dispatch | Recheck version/eligibility, save intent, then call outside the transaction |
| Restore | Preserve app/checkpoint/MCP history and mark a recovery epoch; fence unconfirmed external actions until reconciled |

- App/checkpoint databases do not share one atomic transaction. On resume, reconcile against committed app results/publication records; an already published version wins over a stale checkpoint. Polling/replay cannot republish or reopen review.
- Persist cumulative active time and budget usage; retries/restarts cannot reset limits. Queue and human waiting time are measured separately.
- Unknown provider usage receives a conservative reservation, not zero. A crash can repeat a paid model attempt; do not claim exactly-once paid generation.
- Keep short SQL transactions, WAL/busy timeout/foreign keys, parameterized queries, and no network calls while holding a transaction.
- A graceful shutdown stops new claims, lets bounded work settle, and leaves recoverable leases/intents.
- Backup with SQLite's supported backup mechanism and coordinated worker pause; do not copy a live database while ignoring its WAL. The offline recovery CLI restores all three stores into a new directory, preserves confirmed/rejected/stale effect history, fences unfinished saved effects and writes a recovery epoch. Configuration refuses live effects while that marker exists; post-backup MCP effects require independent reconciliation.
- Keep ownership/version/effect records through migrations. Restore/retention choices must not erase duplicate-prevention history silently.

## 12. Modular code and operations

### Proposed package boundaries

```text
backend/src/investorpulse/
  domain/       # typed identities, evidence, artifacts, states, rules
  ports/        # narrow provider, repository, Workspace contracts
  services/     # intake, corpus, response/release, weekly, review, actions
  workflows/    # LangGraph nodes, state, bounded transitions
  adapters/     # SQLite, provider, BM25, MCP transport
  entrypoints/  # FastAPI, worker, scheduler, controlled CLI
  bootstrap.py  # settings, dependency construction, app lifespan
frontend/
  app/          # public/reviewer routes and server proxy
  components/   # accessible UI and evidence/status views
  contracts/    # generated API types
```

- Domain/services do not import FastAPI, vendor SDKs, environment variables, or create clients.
- Ports cover actual variation and useful fakes: model gateway, evidence/repositories, Workspace gateway. Avoid one abstract class per function.
- Provider/MCP adapters translate contracts/errors; approval/source policy stays in services/domain.
- Use pure functions for normalization, count aggregation, quote checks, rendering, and canonical hashing.
- Composition root creates clients/settings once and injects them. No speculative plugin framework or deep agent inheritance.

### Operational design

| Area | Essential behaviour |
| --- | --- |
| Readiness | DB migrations/volume and worker startup; provider/MCP capability shown separately |
| Health checks | No paid generation, imports, or external effects |
| Monitoring | Time to displayed answer, automatic/escalated delivery, review wait, stage usage/reuse, coverage, blocked/stale/unknown outcomes |
| Logs | Safe IDs/stage/error codes only; inspect framework, provider SDK, proxy, and hosted logging defaults |
| Rate/resource controls | Owner/IP intake controls, reviewer import bounds, global quotas, job concurrency; limits owned in App Efficiency |
| Configuration | Validate runtimes/provider IDs, volume paths, credentials, budgets, MCP targets, versioned automatic-response families and disable switch |
| Retention | Minimal sanitized inputs/events; protect private imports/backups; unresolved effects retained for reconciliation |
| Rollout | Fixture release gate → qualified live response families → authenticated preview → controlled approved effects → hosted automatic/exception journeys |

No latency, cost, reliability, compliance, or model-quality promise follows from this design. Record measured evidence in Evaluation.

## 13. Architecture verification and next work

| Boundary | Required scenario | Work package / evidence owner |
| --- | --- | --- |
| Agent routing/RAG | Named fund vs generic Help, ambiguous identity, stale evidence, useful alternate tool/query | P2; Evaluation |
| Output/checkpoint privacy | Sensitive input/output/edit cannot reach DB, traces, or checkpoints | P1/P2; Evaluation and Safety/security |
| State ownership | Repair findings match candidate; replay creates no duplicate event/result | P1/P2; Evaluation |
| Reply release/human review | Eligible answer needs no human wait; uncertainty escalates; human edits cannot auto-publish; target-only decisions and stale/blocked withholding | P2; Evaluation |
| Weekly analytics | Thin quotes, failed batch, separate headline/context and question recurrence | P3; Research and Evaluation |
| Saved question recovery | Existing answer/evidence retained; removed handoff route cannot create a ticket | P1/P4; Evaluation |
| Public screens | Homepage opens one saved question; shared KB/FAQ content; reload/mobile tab changes do not submit again; public pulse exposes only cleared published content | P1/P3; Evaluation, R16/R17 |
| Reviewer Mode | Shared login enforced at proxy/backend; private evidence stays protected; stale publication fails; prior published week survives a pending draft; MCP approval remains independent | P1/P3/P4; Evaluation, R17 |
| MCP | Exact schemas, forced preview, independent approvals, lost result, replay, restoration | P0/P4; Evaluation |
| Hosting | Real origin/session access, private import, persistent restart, managed worker/scheduler | P0/P4; README and Evaluation |

**Next action:** execute [P0](implementation-plan.md#work-packages) against these contracts, then implement P1's durable, privacy-safe fixture journey. Build agents on that foundation; keep authenticated preview readiness, actual writes, and hosted acceptance as separate evidence.
