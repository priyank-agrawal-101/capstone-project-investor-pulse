# InvestorPulse — final problem statement

Release 1 · Updated 20 December 2026

This document owns the problem, objective, and connected product journey. The [product brief](product-brief.md) owns detailed scope, requirement IDs, output limits, and deliverables.

## Objective

Build an independent web application that answers supported investor questions using official mutual-fund and Groww support information, and turns recorded questions and app feedback into useful weekly product insights.

Eligible answers appear after automated checks without waiting for a human. Uncertain cases receive clarification or human review. Every accepted question and its outcome remain traceable through privacy-safe records.

## The problem

- Investors must interpret information spread across fund documents, disclosures, and support pages. Expense labels, exit-load conditions, and procedures can be confusing.
- Support teams repeatedly explain the same facts, while product teams see recurring complaints without a clear connection to the official explanation.
- Routine factual questions need prompt answers. Questions with missing evidence or complex interpretation need an explicit limitation or a reviewer.
- Feedback becomes more useful when the system connects **what investors ask**, **what app users report**, and **what official sources actually support**.

## The connected solution

```mermaid
flowchart TD
  Q[Investor question] --> P[Privacy checks]
  P -->|Accepted safe input| DB[(Safe question record)]
  DB --> R[Agentic RAG and answer checks]
  R --> G{Release eligible?}
  G -->|Yes| A[Source-checked answer]
  G -->|Needs review| H[Human review]
  H --> A
  R -->|Missing evidence or detail| L[Clarification or explicit limitation]
  G -->|Blocked| L
  A --> O[Stored answer and evidence]
  L --> O
  DB --> C[Recurring question signals]
  V[Reviewed app feedback] --> W[Weekly product pulse]
  C --> W
  W --> E[Human-approved explainer]
  E --> R
  W --> F[Separate human-approved Docs and Gmail actions]
```

### 1. Answer investors and retain useful records

1. Accept a general factual question and check privacy before storage, logs, or model calls.
2. Save the accepted, privacy-safe question with an identifier and timestamp before expensive processing.
3. Use the Orchestrator and Agentic RAG specialist to resolve intent and retrieve exact facts, official passages, or an approved explanation.
4. Apply code-owned source, scope, privacy, and formatting checks. Newly generated factual text also needs AI semantic review for automatic release.
5. Display an eligible answer with its official citation and source date; store the answer, evidence references, delivery method, and outcome on the same question.
6. Ask for clarification or queue a safe exception when needed. An independently supported portion can appear with an explicit limitation while the remaining part is reviewed.

“Confident” means the [release conditions](architecture.md#reply-release-gate) pass. A model's confidence score does not authorize publication. Reviewed snapshots are labelled with their dates; the app makes no live-price promise.

**Connect with Human is deferred by user decision.** Investors retain their saved questions, answers and evidence; uncertainty still enters the protected reviewer workflow. Release 1 provides official Groww help links, with no investor-requested handoff or email-ticket pipeline.

The homepage question bar starts this same saved-chat flow directly. The [six public interfaces](ux-design.md#public-screens-and-navigation) also include learning, published pulse reports, official support resources, and About.

### 2. Turn feedback into weekly product insight

- Process reviewed, sanitized Groww app feedback for a specified completed week.
- Identify evidence-backed themes, relevant verbatim quotes, and actionable product ideas.
- Compute counts in code and retain review references behind every theme.
- Add recurring investor-question signals as a separate input; do not present them as app-review counts.
- Produce a factual explainer for supported recurring confusion, using official evidence.
- Require human review of weekly content and explicit approval before activating the explainer.
- Public visitors can read cleared published pulse reports. One shared Reviewer Mode login protects drafts, private evidence, generation, imports and publication.
- Prepare separate exact previews for a Google Docs append and Gmail draft creation through MCP. Each action needs its own approval; no automatic email send follows.

Wider app-experience feedback can inform the pulse. It must not be represented as mutual-fund complaints without supporting evidence.

### 3. Close the knowledge loop

- Count each accepted question once; retries, reloads, and edits do not inflate recurrence.
- Surface equivalent questions under the recurrence rule in R07.
- Reuse a current, human-approved explainer for a later matching question while retaining its underlying official sources.
- Record actual reuse and invalidate dependent content when its evidence becomes ineligible.
- Keep automatic answers out of the reusable knowledge library until they undergo explicit knowledge review and activation.

## Data and system foundation

- Build a new investment corpus from official AMC, Groww, AMFI, and SEBI material. Start with the curated HDFC/Groww schemes and support topics in the [Release 1 scope](product-brief.md#release-scope).
- Preserve scheme/plan identity, BER/TER basis, dates, units, availability, and fee conditions. Missing or ambiguous data remains explicit.
- Keep official facts, app-review experiences, approved knowledge, and optional learning/contact links distinct.
- Reuse earlier projects' system-design, retrieval, and MCP lessons; do not reuse their unrelated domain data.
- Use four logical AI roles: Orchestrator, Agentic RAG specialist, Reviewer, and Weekly specialist. Code owns counts, eligibility, authorization, and limits.
- Keep processing durable, modular, and bounded. Reads return stored results; they do not restart generation or external actions.

[Research](research.md) owns data quality and admission. [Architecture](architecture.md) owns components, sequences, storage, APIs, and recovery. [App efficiency](app-efficiency.md) owns coding principles and execution budgets.

## Product boundaries

- Facts-only: no investment recommendations, fund rankings/performance comparisons, return or fee-amount calculations, transactions, or account diagnosis.
- Sensitive investor information must not reach stored records, logs, prompts, or checkpoints.
- Human edits require explicit human publication approval. A reviewer cannot bypass hard safety/source controls.
- Missing evidence produces an honest limitation and names sources actually searched; it does not produce a fabricated answer.
- Official learning/contact links are separate resources. Our reviewer queue does not claim to contact Groww staff.
- Email-based support, a Google-SERP news feed, and broader capabilities remain in the [future scope](feature-request.md).

[Safety/security](safety-and-security.md) owns enforcement; [UX/design](ux-design.md) owns screens, states, and copy.

## Intended outcome

- Investors receive traceable supported answers without unnecessary human waiting.
- Support handles exceptions and improves reusable explanations.
- Product teams see genuine recurring confusion connected to feedback and official knowledge.
- Both loops demonstrate correct storage, grounding, release/review behaviour, and independent external approvals.

Acceptance scenarios, actual scores, and verification belong in [Evaluation](evaluation.md). The [brief](product-brief.md#requirements) owns submission deliverables; [Implementation](implementation-plan.md) owns work order; [README](../README.md#current-status) owns current delivery state.

## Relationship to the original inputs

This is the final project-facing problem definition, incorporating the data-first plan and user-approved Release 1 decisions. R15 replaces the original per-answer human gate for eligible investor replies; weekly content and external-action approvals remain required.

The [original assignment](problemStatement.txt), trainer transcript, and initial thoughts remain preserved inputs. Material adaptations are recorded in [Decisions](decisions.md).
