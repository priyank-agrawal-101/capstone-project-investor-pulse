# Architecture

InvestorPulse connects sourced investor answers with reviewed weekly feedback and reusable knowledge. [Product requirements](product-brief.md#requirements) define scope, [Safety](safety-and-security.md) defines enforcement, and [Evaluation](evaluation.md) records measured results.

## System overview

```mermaid
flowchart LR
  U[Investor or reviewer] --> F[Next.js frontend and session proxy]
  F --> API[FastAPI application]
  API --> DB[(SQLite application store)]
  DB --> W[Durable worker and scheduler]
  W --> R[Response and weekly workflows]
  R --> E[Read-only evidence tools]
  E --> C[Admitted official corpus]
  R --> M[Model gateway]
  API --> X[Approved effect service]
  X --> MCP[Separate Workspace MCP service]
  MCP --> G[Google Docs and Gmail drafts]
```

| Component | Responsibility |
| --- | --- |
| Next.js | Public screens, saved chat, reviewer workbench, cookie sessions and server-side proxy |
| FastAPI | Validate requests, enforce ownership/reviewer access, enqueue work and return stored results |
| SQLite | Questions, corpus versions, imports, artifacts, approvals, jobs and effect history |
| LangGraph workflows | Durable response/weekly stages with compact checkpoints and shared budgets |
| Model gateway | Verified provider adapters, structured outputs, usage reservations and bounded errors |
| Scheduler | Persisted due keys, leases, retries and pause switches in the existing worker loop |
| Workspace MCP | Separately authorized Google operations; no model-owned write tools |

The backend runs one API process and its managed workers on one Railway replica. Application, checkpoint and quota stores live on the persistent `/data` volume. Vercel hosts the frontend. [Deployment](deployment-plan.md) owns configuration and recovery procedures.

## Agent responsibilities

| Role | Responsibility | Boundary |
| --- | --- | --- |
| Orchestrator | Resolve intent, scheme and requested fields; choose clarification or a supported route | Cannot approve sources, counts or publication |
| Agentic RAG specialist | Select evidence tools, assess sufficiency and prepare supported claims | Uses admitted evidence IDs and bounded context |
| Reviewer | Check semantic support of newly generated claims | Cannot override hard source, privacy, scope or shape checks |
| Weekly specialist | Classify reviewed feedback and propose evidence-backed summaries/actions | Counts, quote spans and authorization remain code-owned |

Roles do not imply one provider call each. Typed facts, exact approved reuse and deterministic limitations can use zero model calls. Azure OpenAI is primary; Groq is an explicitly configured fallback requiring its own qualification. Provider settings and secrets stay server-side.

## Corpus and retrieval

### Admission

1. Capture immutable official snapshots and record URL, hash, scope, dates and extraction location.
2. Normalize scheme identity, Direct Growth plan, value/unit, expense basis and conditions.
3. Review exact candidate content, applicability and supersession. Missing or conflicting fields remain unavailable.
4. Build an immutable corpus and atomically activate it against the expected active pointer.
5. Recheck dependent answers and knowledge when a source changes or becomes ineligible.

Source dates are explicit: `effective` for disclosed facts, `document` for publication/issue dates, and `snapshot` for retrieval dates. A retrieval timestamp never establishes a financial effective date. [Research](research.md) owns eligibility and field rules.

### Evidence tools

| Read-only tool | Purpose |
| --- | --- |
| `lookup_fund_facts` | Exact scheme/field values with units, dates and source proofs |
| `search_official_passages` | Scoped support, education or scheme-term passages |
| `get_approved_explainer` | Current approved excerpt for an equivalent question |
| `get_review_evidence` | Protected weekly/reviewer feedback references and eligibility; never investor financial authority |

Filter by corpus version, scheme, role, field and conditions before lexical ranking. Shared action aliases support paraphrases without widening source eligibility. Evidence must answer the requested action/period; matching words alone are insufficient. Missing evidence returns actual searched-source references and an honest limitation.

## Response workflow

```mermaid
sequenceDiagram
  actor U as Investor
  participant API as Intake API
  participant DB as Store
  participant W as Worker
  participant R as Orchestrator and RAG
  participant V as Validators and Reviewer
  U->>API: Safe question and idempotency key
  API->>DB: Save question, job and one signal atomically
  API-->>U: Saved question receipt
  W->>DB: Claim job and pin input/corpus versions
  W->>R: Route and retrieve evidence
  R->>V: Transient candidate and proofs
  V-->>W: Checked result or safe issues
  W->>DB: Publish eligible reply or store exception atomically
  U->>API: Poll saved question
  API-->>U: Stored reply, clarification or limitation
```

### Reply release gate

Automatic release requires all of the following:

- Safe input and facts-only scope.
- Exact current scheme, source, conditions, units and date basis.
- Claims supported by the selected evidence under the one-citation contract.
- Passing privacy, numeric grounding, rendering and output limits.
- Passing semantic review for newly generated text, or the qualified typed/approved-excerpt path.
- An enabled response family with matching code, provider, policy and source qualification.
- The current input/artifact version and a valid worker fence.

A safe uncertain candidate stays private for review. Missing identity asks for clarification; unsupported scope/evidence produces a limitation. Hard failures remain withheld. A supported part of a compound question can be released only with explicit partial coverage and unresolved scope.

Publish the complete checked answer rather than unchecked streamed tokens. Record automatic versus human delivery, evidence and release checks. An automatic answer does not activate reusable knowledge or approve a weekly artifact or external action.

### State and checkpoints

Questions retain input revision, evidence, reply, delivery method and terminal outcome. Checkpoints hold pinned identities, selected evidence IDs, safe stage results and budget references. Unvalidated generation/review text stays transient inside the compound graph node; raw provider histories and chain-of-thought are not stored.

Clarification resumes the same question with a checked revision. Polling and reloads do not create new questions, model runs or recurrence counts. Human review happens after worker execution, without holding a job lease while waiting for approval.

## Weekly workflow and approved knowledge

```mermaid
flowchart LR
  F[Fetch or manual CSV] --> S[Private sanitized staging]
  S --> A[Exact file approval]
  A --> I[Immutable reviewed import]
  I --> C[Batch classification and code counts]
  Q[Accepted question signals] --> P[Weekly pulse and explainer candidates]
  C --> P
  P --> H[Separate human review]
  H --> PUB[Public pulse]
  H --> K[Activated two-source explainer]
  K --> R[Later equivalent investor question]
```

- Select an explicitly bounded completed IST week. Trailing context and question signals remain separate inputs.
- Deduplicate by anonymous source reference. Use one primary assignment per review and retain generic/unclassified coverage.
- Code computes counts, denominators, ordering and exact quote spans. Classification failures remain visible.
- The pulse and explainer branches have independent findings and completion outcomes.
- Publish the exact reviewed pulse version/hash. Activate the exact explainer package and reusable excerpt separately.
- Reuse only current approved knowledge with its underlying official proofs. Source changes withhold stale knowledge and replies while retaining audit history.
- Count each accepted question once. Equivalent questions surface under R07; reviewer-validation traffic is distinguished from investor demand.

## Scheduler and staged imports

The existing worker loop owns scheduling; there is no second cron service or scheduler model.

| Job | Behaviour |
| --- | --- |
| NAV refresh | Daily 08:00 IST; bounded AMFI read, roster/ISIN/plan/date/value checks, atomic replacement and retirement |
| Review fetch | Monday 06:00 IST for the completed week; bounded isolated adapter, sanitized private staging |
| Weekly pulse | Monday 09:00 IST catch-up; require the exact week's approved import when configured |

Persist kind/due key, attempt, lease, result and next retry. Fence every mutation and completion; paused or expired claims cannot act. Recover a bounded older-key backlog and retain exhausted incomplete work as failed.

NAV refresh captures the active base before network I/O and checks it again during activation. Older/equal values and failed schemes keep their prior facts with per-scheme freshness reporting. Only dated NAV facts qualify for `scheduled_nav_policy`; other fields remain reviewer-owned.

Review fetching projects date/rating/text/opaque ID in a subprocess with verified TLS and a fixed deadline. Validate privacy, period, rating, size and uniqueness before staging. Expose the entire exact CSV with hash/count and completeness metadata. Approval, import and decision/event storage share one transaction. Quotes default off and require explicit opt-in. A missing approved import waits; partial source coverage stays explicit.

## Review and API boundaries

Anonymous visitors own only their saved questions. A shared server-validated reviewer session protects private evidence, edits, imports, generation, publication and effects. The frontend proxy overwrites caller-supplied owner/role headers and enforces origin checks. Public reads never replace ownership cookies.

| API group | Contract |
| --- | --- |
| `/questions` and `/questions/{id}` | Owner-scoped intake, saved reads and checked clarification |
| `/knowledge`, `/explainers`, `/resources`, `/pulses` | Public approved/published projections only |
| `/internal/drafts/{id}` | Reviewer edits and exact-version decisions |
| `/internal/corpus/*` | Candidate review, immutable build, activation and retirement |
| `/internal/review-imports/staged/*` | Private staging, full-file review, exact approval/rejection |
| `/internal/schedules/*`, `/internal/weekly-schedule` | Protected status, pause/run controls and weekly configuration |
| `/internal/weekly-runs/*`, `/internal/pulses/*` | Saved weekly jobs, private evidence and exact publication |
| `/internal/explainers/*` | Candidate inspection and exact activation |
| `/internal/effects/*` | Independent previews, approvals, dispatch and reconciliation |

[Generated API types](../frontend/src/contracts/api.d.ts) and backend OpenAPI are the exact endpoint/schema reference. Distinguish validation errors, denied access, not-found records and version conflicts; return safe error codes without raw payloads.

## External actions and recovery

The effect service prepares one exact normalized payload/destination from an eligible artifact. MCP previews force dry-run and false confirmation at the transport boundary. Approval binds tool, destination, artifact version/hash and operation key. Dispatch rechecks all gates and records intent before a single external call.

Confirmed replays return the stored reference. Unknown outcomes require reconciliation without another write; another key cannot bypass uncertainty on the same target. Release 1 supports Docs append and Gmail draft creation, with no email sending or document create/replace.

Jobs, source activation, publication and decisions use transactional version/fence checks. Network calls stay outside database transactions. Back up application, checkpoint and quota stores consistently. Restore into unused paths, preserve confirmed/rejected/stale effects, fence unfinished effects and block dispatch with a recovery marker until the separate MCP history is reconciled. Never overwrite newer production history with an older backup.

## Code organization

`api.py` composes services and adapters. Domain contracts, corpus/retrieval, response workflows, weekly analytics, scheduling, provider usage and Workspace effects have separate modules under [backend/src/investorpulse](../backend/src/investorpulse). [Efficiency](app-efficiency.md) owns execution limits; [Safety](safety-and-security.md) owns hard controls.
