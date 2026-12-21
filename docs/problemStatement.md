# InvestorPulse — problem statement

## Objective

Build an independent application that gives investors traceable answers from official mutual-fund/Groww information and turns reviewed app feedback into useful weekly product insights.

## The problem

Investors interpret information spread across fund documents, disclosures and support pages. Support teams repeatedly explain the same facts, while product teams see complaints without a clear connection to official guidance. Missing evidence and uncertain interpretation need an honest limitation or review rather than a guessed answer.

The system connects **what investors ask**, **what app users report**, and **what official sources support**.

## The connected solution

```mermaid
flowchart LR
  Q[Investor question] --> P[Privacy and scope checks]
  P --> R[Official evidence and answer checks]
  R --> A[Eligible answer or explicit exception]
  A --> S[Saved question and evidence]
  S --> C[Recurring question signals]
  F[Reviewed app feedback] --> W[Weekly product pulse]
  C --> W
  W --> H[Separate human review]
  H --> E[Approved factual explainer]
  E --> R
  H --> X[Separately approved Docs/Gmail actions]
```

### Answer investors

Save an accepted privacy-safe question before expensive processing. Resolve intent and retrieve exact facts, official passages or an approved explanation. Code checks source identity, scope, privacy and output shape; newly generated claims also need semantic review.

Eligible answers appear without human waiting, with an official citation and source-date label. Uncertain cases receive clarification, a limitation or protected review. Saved reads do not rerun generation. A supported part of a compound question remains explicitly partial.

### Produce weekly insight

Process reviewed feedback for a specified completed week. Classify evidence-backed themes, compute counts in code, retain exact quote spans and propose product actions. Keep investor-question signals separate from review counts and do not represent all app experiences as mutual-fund complaints.

Weekly publication and explainer activation require separate exact review. Google Docs append and Gmail draft creation require their own destination/payload approvals; there is no email sending.

### Close the knowledge loop

Count each accepted question once. Surface equivalent questions under the recurrence rule and reuse current approved explainers for later matching questions. Retain underlying official proofs and withhold dependent content when evidence becomes ineligible. Automatic answers do not become reusable knowledge without explicit activation.

## Boundaries

- Official sources only, with scheme/plan identity, expense basis, units, dates and conditions intact. Missing evidence is unavailable, not zero.
- No recommendations, fund rankings/performance comparisons, return/fee calculations, transactions or account diagnosis.
- Sensitive input must not reach stored records, logs, prompts or checkpoints.
- Human edits and uncertain cases cannot bypass hard controls. Weekly and external-action approvals remain independent.
- Official help links are separate resources; this app does not contact Groww staff. Connect with Human is deferred.
- Reviewed snapshots make no live-price or current-availability promise.

[Product brief](product-brief.md) owns requirements/deliverables, [Architecture](architecture.md) owns implementation contracts, and [Evaluation](evaluation.md) owns acceptance evidence. The original assignment is retained as reference; R15 replaces per-answer human approval for eligible replies.
