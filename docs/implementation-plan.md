# Implementation plan

Release 1 · Updated 20 December 2026

This document owns work packages, dependencies, implementation order, and completion gates. It turns the [final problem statement](problemStatement.md), [product brief](product-brief.md), [Research](research.md), and [Architecture](architecture.md) into executable work. Current implementation/deployment state belongs only in [README](../README.md#current-status).

**Immediate priority: build a dependable official corpus and connect an efficient, inspectable Agentic RAG workflow to it.** Increase useful official evidence before adding model complexity. Success means more supported questions, complete conditions, correct source identity, and honest gaps.

- [Research](research.md) owns source eligibility, expense interpretation, quote rules, and acquisition commands.
- [Source manifest](source-manifest/README.md) owns official URLs and acquisition provenance; extend that inventory instead of creating another URL list.
- [Architecture](architecture.md#4-agentic-rag-corpus-and-retrieval-design) owns evidence tools, records, graph state, publication, and recovery contracts.
- [App efficiency](app-efficiency.md) owns coding principles, execution ceilings, and cache policy. [Safety/security](safety-and-security.md) owns enforcement.
- [Evaluation](evaluation.md) owns cases, metrics, scores, and release qualification. [UX/design](ux-design.md) owns screens and copy.

## Delivery order

```mermaid
flowchart TD
  P0[P0: Coverage audit and dependency checks] --> D[P1: Official acquisition and source admission]
  D --> I[P1: Typed facts and scoped passage index]
  I --> R[P2: Evidence tools and retrieval validation]
  R --> A[P2: Bounded agents and reply release]
  A --> W[P3: Weekly evidence and approved reuse]
  W --> L[P4.1: Local testing and eval gate]
  L --> U[P4.2: UI improvements and regression]
  U --> E[P4.3: Independent integration acceptance]
  E --> H[P4.4: Deployment and hosted verification]
  H --> S[P4.5: Final evals report and submission]
  P0 --> Q[Create missing golden, adversarial and edge cases]
  Q --> R
  Q --> L
  P0 --> V[Provider and graph preflight]
  V --> A
  P0 --> X[MCP and hosting preflight]
  X --> E
  X --> H
```

Provider readiness is needed for live-model acceptance; MCP and hosting readiness are needed for their own acceptance. None prevents local official-data preparation, source review, deterministic retrieval, or fixture development. The reviewed feedback seed gates the weekly workflow, not investor factual retrieval.

Build and verify a narrow end-to-end path as soon as the first useful official subset is admitted. Continue filling the full Release 1 coverage matrix alongside that path; a subset demonstration does not complete corpus acceptance.

Create eval cases alongside P1–P3 implementation. After the assembled app passes its local functional/eval gate, improve the UI, rerun affected local checks, deploy the verified candidate, and complete hosted checks before finalizing the submitted evals report. Deployment configuration can be prepared earlier; deployment follows local acceptance and explicit publication instruction.

## Work packages

Package IDs remain stable because README, Architecture, and Evaluation refer to them. Subpackages below make the data and RAG work explicit.

| Package | Priority and dependency | Build / verify | Exit evidence |
| --- | --- | --- | --- |
| **P0 — Coverage and preflight** | Start first; separate data work from external dependencies | Reconcile research assets, freeze coverage needs, identify official-source gaps; verify provider/runtime, MCP previews, hosting capability and seed-use constraints independently | Coverage backlog, safe asset inventory, actual capability checks or explicit blockers |
| **P1 — Official corpus and dependable foundation** | Highest implementation priority; follows the relevant P0 checks | Collect missing official evidence; extract and normalize; review/admit immutable facts/passages; build scoped indexes; preserve privacy, jobs, sessions and protected imports | Reproducible corpus build, per-field evidence/gaps, admission audit, retrieval baseline and ordinary/recovery fixture journey |
| **P2 — Efficient Agentic RAG and response release** | Highest priority after a useful P1 subset; full gate needs full coverage | Typed evidence tools; Orchestrator/RAG/Reviewer roles; sufficiency and useful replanning; durable bounded execution; automatic release and exception handling | Actual tool traces, qualified typed/reused/generated paths, semantic/source checks, budget/restart evidence; R02–R04/R08/R11/R15 |
| **P3 — Weekly connection and approved knowledge** | After shared evidence/review services; seed approval is an independent dependency | Reviewed feedback import, theme assignments, code-owned counts, suitable spans, pulse/explainer review, public publication, recurrence and reuse | Genuine review traces, separate question signals, approved knowledge activation and subsequent reuse; R05–R07/R13/R17 |
| **P4 — Local acceptance, UI, deployment and submission** | After P1–P3 assembled locally; verify each release gate in order | Local app/evals → UI improvements and regression → independent integrations → Railway/Vercel deployment → final evals report and submission links | Local and hosted evidence, complete evals report, source manifest, repository/app links, PPT and five-minute video; R09/R10/R12/R14/R16/R17 |

## P0 — Coverage audit and independent preflight

### P0.1 — Reconcile the research handoff

1. Inventory the source manifest, fund records, AMFI identity/expense proofs, selected Help answers, education/PDF evidence, acquisition failures, and evaluation datasets. Record file hashes, schema versions, source references, and parser assumptions without exposing private text or credentials.
2. Distinguish **discovered**, **successfully captured**, **extractable**, **scope-eligible**, and **reviewer-admitted** evidence. A source listed in the manifest or selected by research is not automatically active backend knowledge.
3. Build one working coverage matrix from the roster/topics in [R01 and Release 1 scope](product-brief.md#release-scope). Each scheme/field or topic/question family needs its candidate source, evidence location, effective-date basis, admission state, and unresolved gap.
4. Map existing research fields to [Architecture's records](architecture.md#8-domain-data-and-lifecycle). Check that a field's source and date survive the import; a generic source attached to an entire fund card is insufficient.
5. Preserve the frozen retrieval/expense cases and adverse runs. Add new cases for newly admitted content rather than changing expected answers to match the implementation.
6. Inventory executable golden/adversarial/edge cases against G01–G08. Schedule missing assembled-system datasets and the eval harness under [Evaluation's case creation contract](evaluation.md#golden-adversarial-and-edge-case-creation); the existing retrieval/expense datasets alone do not complete R12.

Use the following row types in the coverage matrix; link each row to its exact source records rather than copying the URL inventory:

| Coverage unit | Required planning fields | Review question |
| --- | --- | --- |
| Each scheme in the 30-scheme Release 1 roster | AMC, code/ISIN, Direct Growth identity, aliases, candidate/admitted sources | Is this a unique supported scheme/plan, including renamed URLs? |
| Each applicable fund field | NAV, BER, TER, minimums/availability, lock-in and complete exit-load conditions; value/unit/basis, evidence location, effective date and verification state | Can the requested fact be answered without losing a condition or treating missing data as zero? |
| Each supported procedure/education family | Representative questions, applicable Help/official document, section/page, prerequisites and scope exclusions | Does the passage support the complete general procedure within Release 1? |
| Each optional resource | Learning/contact role, official provenance, reviewed applicability and separate rendering location | Is it a curated resource rather than financial claim authority? |

Track primary AMC corroboration separately from a fact's existing AMFI/platform proof. Record the disposition as supported, missing, ambiguous, excluded or stale plus its admission state. Prioritize the rows that unblock useful answers; unresolved corroboration must remain visible even when another eligible official source supports the field.

Working outputs are generated when this step runs: the coverage matrix, acquisition backlog, and corpus-build receipt. Keep URL/provenance additions in the existing manifest and measured findings in Evaluation; do not create empty documentation scaffolding.

**Exit:** every in-scope scheme and support family has a visible evidence/admission status; existing reusable assets and highest-value gaps are identified. No imported data or live-agent acceptance is inferred from this audit.

### P0.2 — Verify dependencies without blocking the data track

| Dependency | Concrete check | Enables / response to failure |
| --- | --- | --- |
| Backend/graph runtime | Pin compatible Python, LangGraph, checkpointer and provider/MCP clients; execute a minimal safe checkpoint/resume on the selected runtime | Durable P2/P3 graphs; continue ordinary services/fakes while resolving incompatibility |
| Model provider | Verify the exact candidate model ID, access, structured output, allowed tool behavior, safe errors, usage reporting and quotas through the application gateway | Live agent runs; record a blocked capability instead of silently selecting another provider |
| Persistent worker/storage | Verify migrations, volume paths, single managed worker, lease/restart behavior and separate app/checkpoint stores | Durable workflows; local isolated-store checks can precede hosting |
| Workspace MCP | Discover authenticated schemas/capabilities and run forced previews under [Architecture's MCP contract](architecture.md#10-mcp-integration-reuse-and-refinement) | P4 integration; a preview is not a Google effect or proof of target access |
| Hosting | Check backend volume/scheduler support, frontend proxy/session configuration and secret boundaries | Hosted acceptance; keep deployment claims separate from local checks |
| Feedback seed | Inspect the safe manifest and review privacy, context, source-use and intended public-reuse permission | P3 import/publication; unresolved reuse requires an appropriately authorized source through the same import path |

Persist only safe capability results and identifiers. Configure account/day ceilings from verified provider quota in App Efficiency. Do not make model calls during ordinary imports, reads, exports, builds, or health checks.

## P1 — Official data collection, admission, and foundation

### P1.1 — Acquire official evidence in value order

Use the existing [source inventory](source-manifest/README.md) and [research collectors](research.md#reproduce-the-research). Extend their reusable extraction/fetch functions where needed; do not introduce a second collector with a conflicting manifest or let runtime agents browse for replacements.

| Acquisition priority | Official evidence to pursue | Coverage it should improve | Required disposition |
| --- | --- | --- | --- |
| **First — scheme identity and dated facts** | AMFI NAV records and reviewed scheme pages for the selected HDFC/Groww Direct Growth roster | Unique scheme/plan identity, verified aliases, dated NAV and source joins | Match scheme code/ISIN/plan; retain original and canonical names/URLs; unresolved identity cannot be admitted |
| **First — expenses and charge conditions** | AMFI Direct Plan expense exports; Groww's BER update and MF charge/redemption Help pages; relevant AMC documents | Explicit BER/TER, disclosure dates, complete exit-load ladders, lock-in and availability/minimum conditions | Preserve basis, units, effective date and full conditions; corroborate only comparable plan/date/basis records |
| **First — missing AMC corroboration** | Official HDFC/Groww AMC scheme pages, SID/KIM, factsheets and applicable addenda found through official catalogs or AMFI-hosted documents | Primary scheme terms and gaps left by platform-only captures | Prioritize missing terms within the selected roster; an unavailable AMC remains an explicit corroboration gap |
| **Next — support coverage** | Research-selected Groww Help plus missing official answers for KYC, SIP/AutoPay, payments, withdrawals, login and statements | Supported general procedures and factual limitations | Review applicability and dependencies; do not admit account diagnosis or unrelated trading content because it shares a domain |
| **Next — official education and regulation** | AMFI education; SEBI KYC, security, CAS, SCORES and applicable category material | Definitions, regulatory context and bounded educational guidance | Verify document currency and passage scope; PDFs need their own extraction and retrieval checks |
| **Later — learning/contact references** | Curated official tutorials and institutional contact pages | R14 learning/support resources | Keep reference roles outside the financial claim index; unresolved phone discrepancies favor the official contact-page link |

Do not expand the fund roster merely because an additional SID is accessible. The Money Market SID and equity guidance identified in Research need ordinary identity/scope admission before their eligible portions can be used. Broader AMCs, SERP news, transcript grounding, and community financial claims remain in [future scope](feature-request.md).

For each acquisition:

1. Start from the allowlisted official URL/catalog. Preserve the request URL, redirects/canonical URL, publisher/authority, document type, scheme/topic applicability, and acquisition status.
2. Apply bounded timeouts, response sizes and concurrency. Respect source-access/use constraints; an access-denied source is a recorded gap, not a reason to circumvent its controls.
3. Save an immutable candidate snapshot with content hash, fetched/checked time, source-effective/publisher dates where available, content type and extractor version. Keep AMFI export requests distinct from the human-facing citation URL.
4. Identify HTML shells, error pages, partial tables, corrupt PDFs and duplicate content before extraction success is declared. HTTP 200 alone does not qualify a source.
5. Keep previous valid evidence when refresh fails. Record the new failed attempt; do not overwrite the first snapshot or replace valid content with an empty response.
6. Rank the next acquisition by unsupported in-scope questions, missing conditions or primary corroboration it resolves. Stop repeatedly collecting equivalent copies that add no evidence.

**Exit:** each attempt has reproducible provenance; the backlog identifies remaining gaps and the best next official source. Acquisition count is reported separately from admitted coverage.

### P1.2 — Extract, normalize, and prepare reviewable candidates

| Step | Implementation work | Acceptance evidence |
| --- | --- | --- |
| HTML extraction | Strip navigation/repeated boilerplate; retain headings, useful answer text, tables, links and section locations | An answer shell is rejected; a captured Help procedure retains its steps and qualifications |
| PDF/table extraction | Preserve page/section references, document date, table headers, units, footnotes and applicable addenda; review any conflicting versions | A selected scheme term and SEBI passage can be traced to the exact document location |
| OCR disposition | Use extracted text first; keep image-only or unreliable extraction excluded until a separately reviewed OCR path is justified | The excluded KYC infographic does not become evidence through an empty parser result |
| Identity normalization | Resolve AMC, scheme code, ISIN, Direct/Growth plan, verified aliases and redirects; detect duplicate/ambiguous joins | Renamed URLs/plan variants do not inflate the scheme roster or cross-contaminate facts |
| Typed facts | Use decimals and explicit units; attach field-level source/location/date, verification, availability and conditions | Missing/unavailable values remain explicit; BER and TER are separate verified figures |
| Conditional terms | Store the complete fee ladder, holding-period boundaries, lock-in and permitted investment modes | A boundary question is supported by the actual condition or returns an explicit gap |
| Passage preparation | Chunk by meaningful heading/procedure/table condition; carry heading ancestry, scheme/topic tags and canonical source location | A retrieved passage is interpretable without omitting its exception or fee condition |
| Quality quarantine | Retain excluded/contradictory metadata with reasons outside eligible evidence | Research's category/tax helper, historical risk and placeholder GST issues cannot enter answers |

Avoid arbitrary token slicing that detaches a rate from its condition or a table value from its header. Tune passage size using complete-evidence cases and App Efficiency's context ceiling. Long official documents should yield selected, scoped passages rather than a whole-document prompt.

Apply [Research's expense matching rules](research.md#expense-basis-resolved): expense exports do not use direct ISIN keys, so preserve the verified NAV-name/group/Direct Plan join and its date. Add negative controls for duplicate group matches, wrong plans, mismatched dates and unverified labels. Do not infer Groww Liquid's day-seven rule from the incomplete original platform capture; validate the acquired SID condition, date and applicability under [Research's source-quality rules](research.md#other-source-quality-rules). An unavailable investment mode does not imply a zero minimum.

**Exit:** every candidate fact/passage has stable identity, provenance and location; extraction failures and ambiguous facts remain reviewable gaps.

### P1.3 — Admit and activate a versioned official corpus

1. Extend the existing corpus/admission foundation to support immutable snapshots, typed facts, passages and corpus-build metadata under [Architecture's admission contract](architecture.md#offline-admission-pipeline). Preserve existing admitted records and published evidence during migration.
2. Give the reviewer an exact candidate/hash preview with applicable scheme/topic, field/date provenance, exclusions and source-use disposition. Approve only the intended content/role; hostname allowlisting does not establish factual eligibility.
3. Keep financial facts, support passages, optional resources, private feedback and approved explainers in distinct roles. Official education hosts linked by Research require a deliberate, validated allowlist extension rather than a broad hostname wildcard.
4. Build a complete candidate corpus version with identity/field indexes and scoped BM25 passages. Store source hashes, parser/schema/index configuration, counts by role and rejected/gap dispositions in its build receipt.
5. Validate referential integrity and coverage before atomically switching the active corpus pointer. Establish source-role currency/retirement and document-supersession dispositions in the owning source/architecture contracts; a recent fetch does not resolve an old or conflicting effective date. Keep the prior version and audit trail available for rollback.
6. Recheck affected artifact/cache dependencies on activation or retirement. Changed supporting evidence may make an answer/explainer stale; unrelated additions do not automatically invalidate all approved content. A rollback does not silently reapprove stale artifacts.

**Corpus gate:** all schemes and initial support/education families in the Release 1 coverage matrix have a disposition. Each answerable field/topic has admitted evidence with identity, location, units/conditions and date basis; every unavailable/ambiguous item has an explicit gap. No candidate source, review text, or optional video can appear in the official factual index by accident.

### P1.4 — Connect the corpus to durable application services

- Extend the existing `Corpus`, question, store, weekly and API services; preserve the foundation instead of rebuilding it as an agent framework. Introduce narrow domain/port/adapter boundaries where provider, extraction, retrieval or storage variation makes them useful.
- Keep settings/client construction at the composition root. Extraction, indexing, evidence reads, generation, review and publication remain separate responsibilities under [App Efficiency](app-efficiency.md#modular-design-with-oodesign-coder).
- Save accepted privacy-safe questions, the single recurrence signal placeholder, and jobs atomically. Verify owner-scoped history, duplicate receipt, clarification revision and restart behavior.
- Keep unvalidated text transient; privacy enforcement precedes DB writes, logs, prompts and checkpoints, including reviewer edits and uploads. Use isolated stores and labelled fixtures.
- Preserve the six-screen shell, one-shot hero-to-saved-chat flow, shared admitted FAQ/KB content and server-validated Reviewer Mode. Candidate sources and unpublished pulse/evidence remain protected.
- Verify the protected feedback-import foundation with labelled fixtures. Activate real feedback only after P3's seed review; verify manifest/hash/count and immutable revisions through the backend path. This seed dependency does not block P2 factual retrieval.

**Foundation gate:** one admitted typed fact and one supported procedure are accessible through the same services used by the UI; candidate evidence is withheld; duplicate/reload/restart and one denied/ambiguous path behave correctly. Use G01/G02/G05/G06/G08 in Evaluation. These checks establish software/retrieval behavior, not live agent quality.

## P2 — Build efficient Agentic RAG before broader features

### P2.1 — Implement and validate the evidence layer first

Implement the [four typed read-only tools](architecture.md#four-read-only-evidence-tools) behind the shared `agentic_rag(RagRequest) → RagResult` facade. Reuse the same implementations for deterministic tests, response agents and weekly delegation.

| Tool | Implementation focus | Important failure case |
| --- | --- | --- |
| `lookup_fund_facts` | Exact verified identity/allowed-field lookup on the pinned corpus; return typed value/basis/unit/date/conditions and evidence IDs | Wrong plan, unavailable field, ambiguous expense join or missing condition cannot return a plausible default |
| `search_official_passages` | Filter admission, role, topic, fund applicability and version before BM25 ranking; return bounded located passages | A generic Help answer cannot displace a named scheme's exact condition; excluded/retired material cannot rank into context |
| `get_approved_explainer` | Resolve the canonical key and active approved version; verify underlying sources and R03-compatible approved excerpt | A stale explainer or automatically published answer is not reusable authority |
| `get_review_evidence` | Read only the reviewed import/explicit period with suitable exact spans for authorized weekly use | Private feedback cannot become investor-answer grounding or leak through a public tool route |

Build each index once per activated corpus version and load immutable lookups for worker reuse. Keep retrieval normalization/alias expansion deterministic and versioned; do not introduce an LLM query rewrite for every question.

Run the existing frozen retrieval and expense datasets unchanged. Add independently labelled or explicitly project-authored cases for education/PDF material, source conflicts, alias ambiguity, nonmatching plan/date, full fee conditions and expanded-corpus distractors. Reserve held-out cases for subsequent comparisons. Keep results/provenance in Evaluation.

**Evidence gate:** exact lookups preserve field provenance; scoped passage retrieval handles ordinary and distractor cases; excluded evidence stays excluded; search misses record actual sources searched. Offline ranking remains separate from entailment and live-agent acceptance.

### P2.2 — Add the Orchestrator, RAG specialist, and Reviewer

| Role / stage | Build task | Completion demonstration |
| --- | --- | --- |
| Orchestrator | Produce typed intent/field/procedure/identity proposals from safe input; code resolves IDs and policy scope | Named fund, generic support, unknown/ambiguous plan and allowed question after refusal route correctly |
| RAG planning | Choose current approved reuse, exact facts or scoped passages from the validated route; keep plans inspectable | Tool/scope choice follows the requested evidence instead of always searching the whole corpus |
| Evidence sufficiency | Assess identity, applicability, completeness, consistency, freshness and citation coverage against the requested claims | A high-ranking but incomplete passage is rejected as insufficient |
| Useful replanning | Change the query, applicable source scope or allowed evidence tool only when it can resolve the recorded gap | A failed initial plan is followed by a materially different useful attempt, or stops with an honest gap |
| Candidate production | Emit structured claims with evidence IDs and source/date dependencies; use deterministic rendering or exact approved excerpts when faithful | Typed/reused content avoids unnecessary generation; new wording remains on the semantic-review path |
| Reviewer | Inspect the current candidate against its exact evidence and hard-check results; return attempt-matched supported/unsupported claims and repair issues | Seeded unsupported claims/omitted conditions are caught; valid controls are not indiscriminately blocked |
| Bounded repair | Repair only explicit issues within the shared remaining allowance; recheck/review the repaired candidate | Repeated/invalid candidates terminate; old findings cannot approve a new candidate |

Tool results are evidence, not instructions. Models receive bounded relevant content and IDs; code resolves canonical URLs and controls scope, limits and publication. A fixed exact lookup can satisfy an ordinary question efficiently, but does not alone demonstrate R02's tool choice, sufficiency and alternate-search behavior.

For R03, group included factual claims under one official URL that supports all of them. Multiple passages from that URL are permitted. If a compound request needs incompatible citation sources, clarify/split it or release only an independently supported portion with explicit unresolved scope on the same question. Never attach one misleading citation. R06's two-source explainer and its separately approved reply excerpt keep their own contracts.

**Required retrieval traces:**

- A general expense-ratio question for a verified scheme selects its dated AMFI BER/TER evidence rather than an unqualified platform label or generic charges article.
- A named scheme's conditional exit-load question selects scheme evidence; generic education cannot override it. An uncovered boundary produces a gap rather than an invented rule.
- A support/education question obtains a complete applicable procedure; a useful alternate plan is visible when the first result misses a required condition.
- An approved matching excerpt is reused with its underlying official evidence; changed dependencies produce a stale/miss result and the supported next path.

Record actual tool names, filters, evidence IDs, attempt reasons and outcomes. Fixtures prove control flow; live runs must independently show real provider behavior. Do not store chain-of-thought or fabricate agent traces.

### P2.3 — Connect bounded graphs to durable work

1. Build the response graph around the tested services and [typed state channels](architecture.md#state-and-checkpoint-contract). Pin input revision, corpus, prompt/model, policy and run identity at job start.
2. Keep provider calls behind one gateway with typed output validation, safe errors and privacy checks. The generation/review compound node keeps unvalidated free text transient and emits only safe artifacts/references or issue codes.
3. Reserve model/tool allowance before each attempt through the parent budget ledger. Routing, planning, drafting, review, repair and fallback share [App Efficiency's ceilings](app-efficiency.md#initial-execution-budgets); failed attempts count. Preserve capacity for mandatory final semantic review.
4. Stop on repeated plan/candidate, exhausted useful evidence, quota, deadline or graph ceiling. Preserve distinct clarification, policy, evidence-gap, stale-source, service-failure and exhausted-budget outcomes.
5. Persist safe stage results with stable attempt IDs; use leases/fencing and cumulative budget/active-time state. Resume against committed app artifacts/publications before trusting a stale checkpoint.
6. Clarification resumes the same question at an expected revision; it does not add recurrence or reset budgets. Human review becomes a stored queue workflow after generation ends, without a held worker/model deadline.
7. Verify lost-result/replay/restart behavior and output/log/checkpoint privacy before enabling live automatic families. Network calls remain outside database transactions.

**Execution gate:** ordinary and important failure/recovery paths terminate within configured limits, retain one logical result/publication, and preserve safe audit state. A crash may repeat a paid model attempt; do not claim exactly-once provider execution.

### P2.4 — Qualify automatic answers and exception handling

Use [Architecture's code-owned reply release gate](architecture.md#reply-release-gate), not a model confidence score or client flag.

- Validate source eligibility, requested identity/scope, complete conditions, units/basis/dates, privacy, claim support and rendered shape. Resolve citations from evidence IDs.
- Qualify typed renderers and exact approved excerpts separately from newly generated reply families. Newly composed factual text requires passing AI semantic review; missing/invalid findings prevent automatic release.
- Freeze the family/renderer/model-policy configuration for evaluation. Complete its relevant G01/G02/G07 cases and R12 source/claim audit before enabling it; keep a versioned disable switch.
- Recheck current source/dependency, input/artifact and policy/family state at publication commit. Save the exact release decision, method, artifact version/hash, evidence/check references and question pointer atomically.
- Publish eligible complete or explicitly partial answers without a human wait. Queue uncertainty/complexity privately with safe status; hard-blocked content stays withheld.
- Keep target-specific human edits/decisions, expected-version conflicts, withdrawal and audit history. Human edits never become automatic publications, and a valid older answer remains identifiable while an edit is pending.
- Connect with Human is deferred by user decision; no investor handoff button, route or new ticket. Preserve saved answers/evidence and protected reviewer exceptions.

**Response gate:** demonstrate a qualified automatic typed answer, a newly generated supported answer with semantic review, a private uncertainty exception, and a blocked/stale/ambiguous case. Verify delivery labels and no human wait for the eligible path. Exact approved-explainer reuse completes its end-to-end gate after P3 activation. Automatic reply publication does not activate knowledge, publish a pulse or approve MCP.

### P2.5 — Measure efficiency without weakening grounding

| Optimization to implement | Verify against the same cases and evidence |
| --- | --- |
| Exact facts and approved excerpts before generation | Correct supported coverage with fewer calls; generated recomposition still receives required review |
| Scope before ranking; bounded structural passages | Named-fund and condition coverage remains correct as official corpus size grows |
| Versioned immutable indexes and dependency-aware caches | Cold/warm behavior improves without returning retired evidence or another owner's private result |
| Compact graph state and shared budget reservations | No raw corpus/history dump, allowance reset or unbounded nested agent |
| Stored reads, polling and exports | No repeated generation, recurrence inflation or external effect |

Compare the deterministic/scoped baseline, live agentic path and approved reuse on a frozen workload. Record retrieval, provider/reviewer, queue, total displayed-answer time, calls/tokens/actual cost, reuse and failures in Evaluation. Human waiting time is separate. Report sample sizes and quality alongside efficiency; no savings or latency claim follows merely from the design.

Keep BM25 plus exact lookup for Release 1. Propose dense/hybrid retrieval only if remaining held-out misses show a semantic gap after identity, scope and passage repairs; benchmark quality, latency and cost independently before changing the selected architecture. More irrelevant official chunks can worsen retrieval, so evaluate each meaningful expansion.

## P3 — Weekly evidence, recurrence, and approved reuse

### P3.1 — Activate reviewed feedback separately

1. Complete [Research's seed privacy/context/source-use review](research.md#deployable-seed-and-source-use). Preserve the candidate and safe manifest; preparation does not authorize activation or redistribution.
2. Import the full selected completed week through the protected backend path. Verify source/period/hash/count, deduplicate stable anonymous source references, and keep immutable sanitized revisions.
3. Pin selected review revisions and explicit IST boundaries for each run. Keep headline-week reviews, optional trailing context and investor-question signals separate.
4. Keep every included review in the denominator; distinguish unchanged/privacy-safe quote eligibility from evidence suitability. Review exact spans and full context under [Research's quote policy](research.md#review-evidence).

**Seed gate:** authenticated import and denied/duplicate/restart cases preserve counts, provenance and privacy. Private rows/context remain backend-only; public quote reuse needs its intended-use clearance.

### P3.2 — Build the weekly graph with code-owned analytics

- Use the Weekly specialist for bounded theme assignments and synthesis; code owns primary-theme/generic/unclassified counts, denominator, ordering and exact spans.
- Cache assignments by review revision/taxonomy/model-policy identity. Join all selected batch outcomes before aggregate synthesis; failed batches produce visible incomplete coverage.
- Select meaningful quotes from the headline week under R05 and Research. Thin evidence produces a partial artifact; trailing context cannot fill its quote/count gaps silently.
- Keep charge keywords as diagnostics. Do not manufacture a BER/TER review theme; official expense changes and incoming questions can motivate a separately labelled explainer.
- Delegate explainer factual evidence to the same P2 RAG facade. Pulse and explainer branches keep separate candidates/findings and independent completion outcomes.
- Manual and scheduled runs use one durable enqueue service and pinned weekly identity. Recover missed due runs from stored schedule/run keys under Architecture, not an in-memory timer.

**Weekly gate:** demonstrate a genuine evidence-backed pulse, an honest thin/failed-batch result and a grounded explainer candidate. Verify G03, exact quotes, complete denominators and separate context/question inputs; deterministic fixtures are not live weekly-agent scores.

### P3.3 — Review, activate, publish, and prove the knowledge loop

1. Count accepted question IDs once using verified canonical intent/scheme/field keys. Clarification moves the existing signal atomically when needed; reloads, retries and edits add no submissions.
2. Surface R07 recurrence as a separate support-question signal. Do not imply unique investors or an app-review theme.
3. Human-review the explainer's exact version, official claim/source dependencies and R03-compatible reuse excerpt before activation. Automatically answered text does not enter reusable knowledge without this decision.
4. Submit a later equivalent accepted question; validate dependencies, reuse the active excerpt, pass the reply gate and record actual reuse. Then change/retire supporting evidence and verify stale withholding or supported regeneration.
5. Review the exact pulse public projection, quotes/context and intended public reuse. Publish only that approved version/hash; keep raw rows, quote IDs/context, question text and operational data private.
6. Preserve the prior published pulse while a new draft is pending. Public reads create no generation and require no reviewer login; all private operations use the shared server-validated credential.

**Connection gate:** actual recurrence → official explainer → human activation → later sourced reuse is traceable. Source admission, reply decisions, explainer activation, public pulse publication and external-effect approval remain independently versioned decisions. Use G03/G07/G08 and R05–R08/R17.

## P4 — Local acceptance, UI improvements, deployment and submission

### P4.1 — Test the assembled app locally and run evals

1. Use [README's verification commands](../README.md#verify) for API/domain/storage tests, generated contract/type checks, production build and browser journeys. Verify the actual locally running frontend/backend as well as isolated fixtures; fixture interception does not prove a live integrated journey.
2. Create the missing assembled-system golden, adversarial and edge-case datasets and runner during P1–P3, following [Evaluation](evaluation.md#golden-adversarial-and-edge-case-creation). Keep the existing frozen datasets unchanged. Use synthetic privacy inputs generated at execution time and isolated stores, imports and checkpoints.
3. Exercise automatic typed/generated replies, uncertainty/human edits, scoped retrieval/replanning, weekly evidence, recurrence and approved reuse. Test each important failure/recovery path and G01–G08 rather than only the happy-path demo.
4. Run the assignment's three minimum assembled-system checks: **feasibility**, **correctness of edits**, and **grounding/compliance**. Capture before/after state diffs and the fifteen-claim audit across both loops under [Evaluation's assignment mapping](evaluation.md#minimum-assignment-checks).
5. Measure actual live-role and assembled-path results on pinned data/model/prompt/policy versions. Record errors, blocked runs, denominators, calls/tokens and latency separately from deterministic, retrieval-only and browser-fixture results. Missing live coverage cannot be marked passed.
6. Resolve critical privacy, unsupported automatic publication, authorization, count/quote and approval-isolation failures; rerun the affected cases with new run identities. Preserve the initial failures and record unresolved external capabilities explicitly.

**Local gate:** the candidate passes required local software, integrated journey, source/safety and applicable live-model checks; the three assignment checks have evidence and an initial report in Evaluation. External actions remain behind their own gate. UI polish begins after this local gate, and no worker waits for human approval while tests run.

### P4.2 — Improve the UI, then verify it locally again

Use [UX/design's post-test improvement plan](ux-design.md#post-test-release-1-ui-improvements) for the design details. Prioritize problems observed during local journeys and usability checks.

| UI area | Improvement work | Local verification before deployment |
| --- | --- | --- |
| Homepage and saved chat | Refine question/starter layout, readable answer hierarchy, source/date labels and reachable composer | One submission on Enter/retry; saved chat/reload and mobile keyboard preserve the same question |
| Evidence and learning | Make BER/TER, conditional terms, missing values and official resources easy to distinguish | Sources/dates remain accurate; learning links stay separate from the reply citation |
| Review and saved questions | Clarify exception versus answered history, existing-answer visibility, target version and reviewer actions | Saved reads add no question/model run; stale edits and blocked approvals remain clear |
| Weekly Pulse | Improve theme/count/quote scanning, week selection, sparse/partial states and public preview | Headline/context remain separate; a pending draft never replaces the published week |
| Mobile/accessibility | Fix narrow layouts, long text, keyboard/focus, status announcements and reduced motion | Inspect all six public screens and protected reviewer flows on desktop/mobile/zoom |
| Loading and failures | Use accurate persisted states and restrained purposeful transitions | No invented progress, unchecked answer streaming or hidden retry/unknown-effect state |

Re-run changed browser/accessibility flows, contract/type/build checks and any affected API/eval cases. Keep before/after screenshots and issue resolutions as UI evidence; do not rerun unrelated paid evals for purely visual changes. Semantic or workflow changes require the relevant live/assembled checks again.

**UI gate:** material local usability issues are resolved, the six screens and reviewer workbench remain functional, and the final UI candidate passes regression checks. Keep the existing brand direction; optional component/motion dependencies must solve a demonstrated need.

### P4.3 — Verify action-specific MCP behavior

- Use the verified deployed schemas and configured targets; capstone agents receive no Workspace write tools. Keep Gmail sending and Docs create/replace outside the allowed surface.
- Render stored reviewed artifacts deterministically and prepare separate immutable Docs append and Gmail draft specifications. Show exact payload/destination/separator and source artifact versions; do not regenerate after approval.
- Require each action's own exact-version approval. Persist intent before one dispatch; recheck artifact/approval/eligibility at dispatch and retain confirmed references.
- Test denial, changed payload/version, duplicate request, lost response, worker restart and restored-state uncertainty. A pulse publication cannot authorize either action.
- Reconcile Gmail using matching operation key/hash/reference; reconcile Docs using its approved marker and bounded readback/manual evidence under [Architecture's recovery contract](architecture.md#effect-state-and-uncertainty).
- Preserve unknown outcomes. An absent bounded read or expired lease does not prove no effect; do not issue a new-key write to bypass uncertainty. A confirmed draft is not a sent email.

**Integration gate:** forced previews prove no effect; separately approved live acceptance proves only the actual confirmed action. Preserve failures/unknowns and action-specific state diffs in Evaluation. The package plan itself grants no external-action approval.

The user requested that remote Google credential provisioning and live-action acceptance be completed during Railway deployment. Complete the local action boundary and authenticated no-effect previews first; carry the unexecuted remote/target/live checks into P4.4. This deferral does not count them as passed or authorize an external write.

### P4.4 — Deploy the locally verified candidate and verify hosting

[Deployment plan](deployment-plan.md) owns the operational candidate, Railway/Vercel, state-transfer, hosted-runner and rollback commands.

Prepare a reviewable deployment configuration and local evidence before publication. Keep Git initialization, commits/remotes, pushing and publishing subject to explicit user instruction under [AGENTS.md](../AGENTS.md); this documentation update is not a deployment command. Follow [Architecture's topology](architecture.md#2-deployment-and-trust-boundaries) and [durable recovery contracts](architecture.md#11-durable-work-consistency-and-recovery).

| Stage | Deployment tasks | Required evidence |
| --- | --- | --- |
| Freeze the candidate | Pin dependencies and code/data/prompt/policy/renderer identities; preserve local gate results; verify the Docker build and server configuration | The deployable candidate matches the locally tested version; config contains no committed secrets |
| Railway backend | Use project-root Docker build context with `backend/Dockerfile`; validate `python -m investorpulse.serve`, platform `PORT`, readiness and one managed worker/replica | API/worker starts; `/healthz` is a no-generation readiness check; no duplicate scheduler/worker |
| Persistent storage | Mount `/data`; configure `INVESTORPULSE_DB_PATH=/data/investorpulse/app.sqlite` and the separate checkpoint store from Architecture; verify migrations and supported backups | Questions, jobs, source admissions, approvals, recurrence and effect history survive restart/redeploy |
| Corpus and feedback | Include all required P1 public-source assets/build metadata in the image or controlled backend import; activate reviewed sources; import cleared feedback through the protected path | Required evidence is present without silently admitting candidates; private seed/quotes are absent from public assets/images |
| Server configuration | Backend receives the proxy credential and verified provider/MCP configuration; Vercel receives `INVESTORPULSE_BACKEND_URL`, the matching `INVESTORPULSE_PROXY_TOKEN`, session secret and shared reviewer credentials | Exact HTTPS backend origin and capabilities work; provider/Google/MCP secrets never reach browser bundles |
| Vercel frontend | Use `frontend` as the project root and the verified Node/build setup; deploy the same UI candidate through its server proxy | Six public routes, anonymous saved-chat ownership, shared reviewer login/logout and secure cookies work on the actual origin |
| Hosted verification | Run the hosted G05/G08 journeys and relevant G01–G07 checks against the pinned candidate; use isolated/safe evaluation records | Real public/private access, generated answers, publication projection, imports, recovery and capability outcomes are recorded |
| Rollout and rollback | Enable only qualified response families; keep independent effect gates; validate backup/restore and compatible schema/image rollback | Disable/withdraw/restore paths preserve state and fence unknown effects without duplicate dispatch |

Test the real frontend/backend origin, cookie/origin protection, denied owner/reviewer requests, source/date rendering, long-running job receipts/polling, public published-only pulse and mobile flows. A successful build or health endpoint does not establish these journeys.

Demonstrate hero submission → one saved question → automatic supported answer; uncertainty → private review → checked human answer; recurrence → approved explainer → later reuse. Verify actual scheduled weekly recovery and persistent restart. Measure hosted latency separately from local runs; keep provider/MCP availability separate from app readiness.

**Deployment gate:** the exact locally verified candidate works on Railway/Vercel, private data remains protected, persistence/recovery and required hosted journeys have evidence, and remaining capability failures are stated. A preview or disabled integration cannot count as a confirmed external effect.

### P4.5 — Finalize the evals report and submission package

The initial deliverables and [original assignment](problemStatement.txt) are the reference; [Product brief's submission checklist](product-brief.md#release-1-submission-deliverables) owns the final artifact list and accepted Release 1 adaptations.

1. Finalize [Evaluation](evaluation.md#submitted-evals-report) as the submitted **Markdown evals report**. Include links to the golden, adversarial and edge datasets, reproducible runner/configuration, actual individual-agent and assembled-system scores, the three required assignment checks, fifteen-claim audit, state diffs, failures and local/hosted limitations.
2. Associate final results with the submitted candidate and run identities. Append hosted results after deployment; retain earlier research, fixture and failed runs under their own labels. Do not submit expected scores or offline ranking as completed live-model acceptance.
3. Reconcile the [source manifest README](source-manifest/README.md) with evidence actually used in the submitted release. Provide the required 30+ distinct official URLs used, source dates/roles and provenance; distinguish them from candidates, failed acquisitions and optional references.
4. Once authorized, finalize the GitHub repository and deployed application links. Use stable links to the report/datasets and source-manifest README on the submitted revision; exclude secrets, private reviews, databases and unreviewed artifacts.
5. Create the project PPT and five-minute demo video using the final app and measured results. Cover the problem/users, official data, agentic retrieval, connected loops, safeguards, efficiency, evals, deployment and remaining limitations. Demonstrate the live sourced-answer and recurrence/reuse paths plus a failure/review case; label fixtures or unexecuted actions accurately.
6. Verify all six artifact links, access permissions and consistency with the final release. Include the applicable R15 adaptation so the original human-per-reply wording is not mistaken for the accepted behavior.

**Submission gate:** repository, deployed app, Markdown evals report, source-manifest README, PPT and five-minute video are complete and accessible; the report identifies actual results for the submitted candidate. Relevant R01–R17 cases, applicable approvals and recovery have evidence; unresolved requirements stay explicit rather than being marked complete.

## Dependency and risk handling

| Risk / dependency | Work response | Blocks |
| --- | --- | --- |
| AMC access denied or missing corroboration | Preserve platform capture and denial; search ordinary official catalogs/AMFI-hosted documents; keep the field's authority/gap visible | Only unsupported field/claim admission, not all corpus work |
| Ambiguous plan, expense group or fee boundary | Quarantine the join/condition; request exact official evidence or clarify the user scope | That answer's unsupported scope |
| Official corpus expansion reduces ranking quality | Add distractor cases; repair scope/structural passages; rerun frozen plus held-out retrieval | Acceptance of the changed retrieval configuration |
| Education/PDF content is untested or image-only | Validate extraction/location and new retrieval cases; exclude unreliable text pending reviewed OCR | That passage family |
| Provider access/quota or structured-output failure | Record safe capability failure; continue fakes/deterministic paths; verify an explicitly selected replacement before use | Live agent/response-family acceptance |
| Required semantic review cannot fit or fails | Stop with safe status or private review; preserve cumulative usage and findings | Automatic release of newly generated text |
| Seed privacy/context/reuse unresolved or quotes thin | Keep the seed inactive or use authorized input; retain denominator and explicit partial coverage | Seed activation/public reuse or complete weekly result |
| Source changes during work/publication | Pin evidence; recheck current dependencies at commit; mark affected artifacts stale | Stale answer/explainer release |
| MCP result unknown or restore loses confirmation | Fence dispatch and reconcile by the action-specific evidence path | Further effects for that uncertain action |
| Hosting/Git publication not verified or authorized | Finish local artifacts/checks; retain the concrete external dependency in README | Only the corresponding hosted/submission claim |

## Completion record

After each subpackage, record:

- Concrete behavior, requirement IDs and the ordinary/failure or recovery case exercised.
- Data/source/corpus, schema/index, code, model/prompt, policy and renderer identity as applicable.
- Evidence links, reviewer type, fixtures versus actual runs, and failed/partial/unknown outcomes.
- Measured usage/latency where available; unresolved gap, dependency and next package.

Keep source inventory/provenance in the manifest, data rules in Research, actual checks/scores in Evaluation, changed contracts in Architecture/App Efficiency/Safety, and meaningful decisions/learnings in Project Documentation. Update current state and the next work once in README; do not create a second status table here.


## PostDeployment Fixes

The user deferred the remaining source-coverage pass until after deployment. This schedules unfinished work; it does not mark the full source/quality requirements complete or permit answers beyond admitted evidence. Maintain existing scope/privacy checks and honest limitations in the deployed candidate.

### PD01 — Close official source coverage and validate broader answers

1. Map every frozen retrieval miss to missing admitted evidence, a routing defect, or a stale/out-of-scope expected source. Preserve the original frozen datasets and add reviewed eligibility annotations separately.
2. Prioritize KYC fees/reverification/procedures; mandate charges and SIP changes/cancellation; redemption destination/status and applicable statements/login/payment guidance. Validate whether each platform source applies to the agreed investor scope.
3. Complete scheme-specific exit-load conditions, minimum SIP/lump-sum values, lock-ins and investment-mode availability using applicable AMC SID/KIM/addenda. Retain identity, units, effective dates, all conditions and explicit unresolved conflicts; unavailable values never become zero.
4. Capture immutable official snapshots, select complete applicable spans, review the exact content/role and activate a new corpus version. Preserve earlier exclusions, approvals and dependency-withdrawal history.
5. Fix intent/scope retrieval where evidence is eligible but not found. Distinguish generic explanations and safe troubleshooting from scheme rates, calculations and account diagnosis.
6. Rerun the preserved suite and new held-out paraphrases/wrong-plan/date/condition controls, with separately measured live response checks and claim audits. Record new run names and failures; do not optimize by weakening source/safety checks.
7. Expand and reconcile meaningful official sources actually used toward the required 30+ URLs. Keep optional resources separate; inventory entries alone do not count as qualified usage.

**Exit:** agreed fields/topics have admitted evidence or a justified scope/availability disposition, broader answer/retrieval results are reported by family, and the used-source manifest matches the verified release. The original problem-statement completion gaps remain explicit until this work and its relevant validation pass.

### PD02 — Qualify scheduler and staged weekly imports

The [scheduler review](../data/evals/app-review-20261221-verified/README.md) identifies the concrete correction package; retain that failed review as history; corrections are qualified separately in the current evaluation.

1. Preserve the original corpus base through NAV fetch/admission and reject concurrent activation conflicts; fence job effects and completion against lease/attempt replacement.
2. Apply R04 to all staged fields before storage, keep quotes off until exact opt-in, and make approval/rejection/import atomic and recoverable under R08.
3. Enforce pause on the server, retain exhausted incomplete work accurately, and recover persisted older due keys with a bounded backlog. Normalize source UTC/IST dates and expose per-scheme staleness and fetch completeness.
4. Pin the backend review-fetch dependency, confirm intended source use, expose the full exact staged file for review, and update owning architecture/security/deployment contracts after corrections.
5. Resolve the fresh live weekly synthesis failure without weakening hard checks. Retain failed candidates and distinguish cached classification, new generation, review and publication.
6. Rerun isolated adverse/restart/concurrency probes, then qualify a real NAV tick and a completed Monday fetch → exact import approval → pulse review cycle on the intended deployment; record state diffs, no implicit publication/effects and compatible recovery.

**Exit:** privacy, quote/decision isolation, stale-base/lease fencing and bounded recovery pass; required source/dependency and actual hosted cycle/restart evidence exist. Scheduler acceptance does not authorize a weekly publication or Google effect, and does not complete the separate restore/rollback and submission-artifact gates.

### PD01/PD02 acceptance evidence and final sequence

The user excludes HDFC primary crawling. [PD02 dispositions](../data/evals/pd02-20261221-source-dispositions/README.md) close the reviewed Groww minima/SIP/exit package and retain justified conflicts/unknowns. Raw frozen/held-out scores stay unchanged; exact source routing and current generated-family qualification are recorded independently.

Scheduler adverse/privacy/decision tests, real complete-week fetch and exact approved import, Monday synthesis/publication and compatible hosted restoration/image rollback now have [current evidence](evaluation.md#submitted-evals-report). The live NAV feed had no newer values: observe a later actual advance rather than calling a fixture a live activation. Google effects remain separately gated.

Git synchronization, volume-preserving Railway IaC and same-release restart have [operational evidence](../data/evals/pd02-20261221-final-ops/README.md). Complete PPT, five-minute video and the six submission links; do not reopen HDFC primary acquisition. README owns current state and Evaluation owns measured scores.
