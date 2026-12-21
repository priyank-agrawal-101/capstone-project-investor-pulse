# Project decisions

[Claude's notes](claude-review.md) are review-time evidence; their search candidates were verified in this follow-up. Each decision links to its owner.

| ID | Finding / request | Decision / owner |
| --- | --- | --- |
| D01 | Expense basis was unclear | **Adopted.** AMFI verifies BER/TER labels. [Research](research.md#expense-basis-resolved) owns interpretation; Architecture owns the contract. |
| D02 | Weekly evidence is thin | **Adopted with changes.** Separate counts, privacy, and quote suitability. Reject a universal ≤3-star filter and mandatory ten-word cutoff. [Review evidence](research.md#review-evidence). |
| D03 | Ignored reviews cannot seed deployment | **Adopted.** Private full-week candidate and manifest; reviewed authenticated import into persistent backend. [Seed plan](research.md#deployable-seed-and-source-use). |
| D04 | Core charges Help pages were missing | **Adopted.** Added verified investment charges, redemption charges, and exit-load answers. [Manifest](source-manifest/README.md). |
| D05 | README architecture status was stale | **Already resolved at this check.** It said “Documented.” Removed copied status elsewhere. [README](../README.md). |
| D06 | Few suitable videos | **Keep narrow scope.** One optional SIP product-education link, not a library. [UX](ux-design.md). |
| D07 | SCORES on every refusal | **Modified.** Educational links for limits; SCORES only for relevant grievances after the entity's process. [Brief](product-brief.md). |
| D08 | Four weeks and three quotes per theme | **Modified.** Separately labelled context; headline week unchanged; R05's total quota governs quotes. [Requirements](product-brief.md#requirements). |
| D09 | Start risky checks earlier | **Adopted.** Provider, authenticated MCP, persistence, and seed checks precede live integration. [P0](implementation-plan.md#work-packages). |
| D10 | Data-derived features | **Selected.** Labelled expense card, exact exit-load ladder, useful starter questions, recurrence/reuse indicators. [UX](ux-design.md). |
| D11 | Corpus growth displaced a fund answer | **Scoped retrieval retained.** Failure and improved prototype preserved; no live-agent score inferred. [Evaluation](evaluation.md#retrieval-experiments). |
| D12 | Email-based support requested | **Release 2 — explicit user steering.** No R1 private contact store or email-ticket/send pipeline. [Feature Requests](feature-request.md). |
| D13 | Connect with Human | **Deferred by user decision, 21 December 2026.** Remove investor handoff; retain saved questions and reviewer exception handling. [R13](product-brief.md#requirements). |
| D14 | Additional PDFs/channel/contacts | **Scope-tagged references.** SID applies to Groww Money Market only; equity guidance supports security background; phone references conflict. [Research](research.md#additional-resources). |
| D15 | Recent Groww Google-SERP news | **Release 2.** Permitted search API, cached metadata, separate from official grounding. [Feature Requests](feature-request.md). |
| D16 | Additional documentation owners | **Selected.** Efficiency, safety, feature intake, positioning, and project history have distinct owners. [README](../README.md). |
| D17 | Modular/engaging design | **OO guidance now; UX polish later in R1.** Local oodesign-coder applied; verified GitHub references saved for later. [Efficiency](app-efficiency.md), [UX](ux-design.md#later-release-1-design-stage). |
| D18 | Detailed architecture requested | **Expanded.** Four logical roles, Agentic RAG, sequence/state diagrams, durable work, and versioned approval contracts. MCP/M3 reuse is selective: approved append/draft only, with separate recovery rules. [Architecture](architecture.md). |
| D19 | Investor should not wait for confident answers | **User-approved adaptation.** R15 replaces per-reply human approval with eligible automatic release and exception review. The original assignment is preserved; human edits, weekly artifacts, and MCP retain approval. [Brief](product-brief.md#requirements), [release gate](architecture.md#reply-release-gate). |
| D20 | Final problem statement requested | **Created.** Owns the current problem/objective and overview journey; moved the conceptual flow out of the brief and retained detailed requirements in their owner. [Final statement](problemStatement.md). |
| D21 | Screen/access plan approved | **Implemented in the UI foundation.** Public published pulse with shared Reviewer Mode; direct hero submission; six interfaces using shared content. Live model/MCP acceptance stays separate. [UX](ux-design.md), [README](../README.md). |

Deprecated AMFI definition/category URLs returned 404 and were not admitted. Current AMFI disclosures, SEBI circular, and relevant Groww/SCORES pages were fetched. A separate HDFC-file probe is unnecessary for the verified expense snapshot.

Source counts and scores are not repeated here. Names belong in Positioning; stack/contracts in Architecture; limits in App Efficiency.

## P2 configuration and scope decisions

- User selected Azure OpenAI as primary and Groq as explicit fallback. Azure deployment names select requests; optional underlying model labels serve only provenance. [Architecture](architecture.md#response-implementation-and-provider-configuration) owns the adapters and release contracts.
- User explicitly requested unlimited daily call/token ceilings. Retained parent response/tool/repair/deadline limits, independent provider checks and shared usage accounting. [App Efficiency](app-efficiency.md#initial-execution-budgets) owns those controls.
- User deferred debugging the real saved-chat answer display. Keep it unresolved in [Evaluation](evaluation.md#p2-evidence-response-execution-and-provider-qualification) and the local G05/P4 gate; backend/model success cannot stand in for browser delivery.


## PD01 source and retrieval decisions

- Preserved the original frozen expectations and reported source eligibility separately. Official stocks/F&O reports and trading-balance timelines do not establish MF support coverage.
- Kept scoped lexical retrieval and added shared action aliases rather than another retrieval provider. A larger corpus exposed excessive context consumption, so support reads select at most two passages before a bounded alternate read.
- Used exact AMC term excerpts to retain multiples and all applicable conditions. HDFC access failures and Liquid Day 7 conflicts remain explicit gaps. Corrected one supplementary PDF page reference through a new immutable candidate.
- Broader generated checks exposed the missing reply-shape instruction and rupee-abbreviation sentence-count defect. Repaired those without changing the three-sentence/700-character cap or numeric grounding. [Evaluation evidence](evaluation.md#pd01-source-coverage-and-broader-answer-validation) preserves the failed and successful runs.


## PD01 deployment and qualification decisions

- Deployed a tested package from the published baseline plus PD01 overlays. Unrelated local features and private stores stayed outside platform uploads; Git publication remains separate.
- Bound generated activation to exact current code/provider/source hashes after live audit, automatic release and withdrawal controls. The initial withdrawal-harness enum failure did not produce a qualification.
- Preserved existing volume state and verified saved replies after restart. Browser-harness failures remain separate from actual application results; no new Google action or weekly publication occurred. [Measured evidence](evaluation.md#pd01-deployed-qualification-and-recovery).

## R24 — Scheduled ingestion and dated document proofs

Use the existing deterministic worker loop for daily AMFI NAV and weekly review staging. No scheduler model or external cron credential is added. NAV auto-admission is restricted to exact roster/plan/ISIN/date/value checks; activation and retirement are fenced and atomic. Each NAV advance withdraws replies dependent on the retired fact under the existing source-change contract. Other fields remain reviewer-owned.

Review source use and exact-file approval remain separate: fetching creates a private, privacy-filtered staged file, never an approved import. Full-file SHA/count and explicit source-use review are required; public quotes default off. Partial adapter coverage is propagated, not represented as complete store feedback. The unofficial adapter runs in a bounded isolated child with verified TLS and no provider credentials.

Label AMC document dates as document dates. Preserve old approvals and let corrected source eligibility withhold stale packages; do not silently rewrite or reapprove them. The user excludes HDFC primary-document work because the site blocks AI crawlers. AMFI HDFC facts remain in scope; unavailable or conflicting Groww terms stay honest gaps. PPT/video follow technical acceptance.


## Reviewer workflow simplification

- User selected a guided workspace for occasional reviewers, with Google previews remaining a main task and schedules under Advanced tools.
- Use one staged feedback upload path and three weekly steps. Keep source admission, library activation, reusable-answer activation, answer publication, weekly publication, and Google action approval independent.
- Show the exact saved answer separately from the editor; unsaved changes block publication of an older saved draft. Resume saved jobs through reads, never navigation-triggered generation.
- [UX/design](ux-design.md#reviewer-mode-and-public-pulse) owns task labels and guidance; [Architecture](architecture.md#reviewer-mode-and-shared-access) owns navigation and access contracts.
