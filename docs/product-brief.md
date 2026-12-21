# Release 1 product brief

Brand/voice are defined in [Positioning](product-positioning.md); screens are defined in [UX/design](ux-design.md).

This document owns audiences/value, release scope, and detailed requirements. The [final problem statement](problemStatement.md) owns the problem, objective, and overview journey. Data evidence lives in [Research](research.md); current delivery state lives in [README](../README.md).

## Users and value

- **Investors:** understandable, cited answers about mutual funds and general Groww support procedures.
- **Support/CX:** handle exceptions, inspect answer evidence, and improve reusable explanations.
- **Product/Growth/Engineering/Leadership:** understand recurring confusion through actual feedback and support-question signals.
- **Distinctive benefit:** a useful support explanation becomes reusable knowledge and a product insight.

See the [connected solution](problemStatement.md#the-connected-solution) for the overview flow.

This is an independent capstone application using public sources. It does not access a real investor account. Positioning is a hypothesis to validate.

## Release scope

| Release 1 | Release 2 candidates |
| --- | --- |
| 30 unique Direct Growth schemes: 15 HDFC / 15 Groww | Additional AMCs and independently evaluated semantic retrieval |
| Dated fund facts, explicit BER/TER labels, conditional exit loads | Broader source-refresh automation |
| General KYC, SIP/AutoPay, payments, withdrawals, login, statements | Multilingual answers, voice, richer integrations |
| Public question/status and protected reviewer workbench | Connect with Human and email-based support tickets/replies after privacy and integration design |
| Weekly feedback pulse and approved explanation reuse | Deeper analytics and operational workflows |
| Curated official tutorials/contact references; later UX polish | Cached Google-SERP news feed and wider video content |

- Use reviewed snapshots; make no live-price promise.
- Eligible factual answers appear as soon as automated source/safety checks finish, without waiting for a human. Existing approved explanations remain immediately readable.
- Uncertain or complex cases enter human review; hard-blocked content stays withheld. Human edits, weekly artifacts, and external actions keep their required approval.
- If one part is independently supported, show that checked portion with an explicit limitation and track review of the remaining part on the same question.
- Exclude recommendations, rankings/performance comparisons, return/fee-amount calculations, transactions, credential collection, account diagnosis, and stock-specific investigation.
- The weekly pulse may report wider **app-experience feedback**. It must not present all app reviews as mutual-fund complaints.

## Requirements

| ID | Required behaviour |
| --- | --- |
| R01 | New official corpus within the agreed 20–40 scheme range; unique scheme/plan identity, source versions/dates, verified fields, explicit gaps |
| R02 | Orchestrator, Agentic RAG specialist, reviewer; useful tool choice, evidence sufficiency, bounded repair, inspectable outcomes |
| R03 | Reply at most three sentences; exactly one official citation link; last-updated/source-date footer; separate internal routing note |
| R04 | Facts-only and privacy-safe; decline advice/comparisons/calculations; refuse/redact sensitive input before storage/logs/state; ordinary questions after refusal remain answerable |
| R05 | Pulse at most 250 words; maximum five themes with top three shown; three eligible verbatim quotes total; three action ideas; deterministic counts and review traces |
| R06 | Factual explainer at most six bullets with two official source links; approval before activation; unsupported conditions withheld |
| R07 | Five equivalent accepted questions in an IST week surface in the pulse; later responses reuse an approved explainer with its official evidence |
| R08 | Edit/reject/approve affects only its target; edits invalidate old-version approval; blocked content cannot publish |
| R09 | Separate exact-payload/destination approval for Docs append and Gmail draft creation through MCP; confirmed status, replay protection, unknown-outcome handling |
| R10 | Public question/status, reviewed learning views, and published pulse; protected reviewer queue, source review, draft pulse and action controls |
| R11 | Distinct policy limitation, evidence gap, service failure, stale data, exhausted-budget states; list sources actually searched |
| R12 | Golden/adversarial/edge cases; feasibility, edit-correctness and grounding/compliance checks; state diffs and fifteen-claim audit; submitted Markdown evals report with datasets and actual model/system scores; hosted journey, repository/app/source links, PPT and five-minute demo video |
| R13 | **Deferred by user decision:** Connect with Human is unavailable in Release 1; saved questions/evidence and protected reviewer exception handling remain |
| R14 | Scope-checked official guidance/tutorial/contact resources open separately from reply citations; institutional contacts are sourced; no claim of contacting Groww staff through this app |
| R15 | Automatically publish eligible factual replies from admitted evidence after code-owned checks; automatic release of newly generated text also needs passing AI semantic review. Escalate uncertain/complex cases, label automatic vs human-reviewed delivery, preserve version/evidence audit, and never auto-publish human edits or bypass R04/R08/R09. |
| R16 | Six public interfaces: homepage, investor chat/KB, Weekly Pulse, FAQs/learning, official Groww support, About; hero question input submits once and opens the saved question without retyping |
| R17 | Public pulse reads expose only cleared published content; one shared reviewer username/password protects generation, private evidence, edits/imports and exact version publication; no individual team accounts; public publishing does not authorize MCP |

**User-approved adaptations:** R15 replaces per-answer human review for eligible investor replies; R13 is deferred, removing investor-requested handoff while retaining protected reviewer exceptions. The [original assignment](problemStatement.txt) is preserved as reference; weekly content approval and action-specific MCP approval remain required.

Question counts represent submissions, not unique investors. They remain separate from review counts. Thin evidence produces a partial result; trailing context must not fill gaps in the headline week silently.

## Release 1 submission deliverables

The initial notes specify the submission artifacts; the [original assignment](problemStatement.txt) supplies the minimum assembled-system evaluation checks. Keep those historical inputs unchanged and apply the accepted R15 adaptation to eligible investor answers.

| Required artifact | Final content / acceptance |
| --- | --- |
| GitHub repository link | Submitted code, setup, architecture and evidence on an identifiable revision; exclude credentials, private reviews, databases and unsafe logs |
| Deployed application link | Locally tested and improved app on Railway/Vercel with verified public/reviewer journeys and persistence |
| Markdown evals report link | [Evaluation](evaluation.md#submitted-evals-report), including golden/adversarial/edge datasets, methods, actual individual-agent/model and assembled-system scores, three required checks, state diffs, fifteen-claim audit and limitations |
| Source-manifest README link | [Source inventory](source-manifest/README.md) with 30+ distinct official URLs actually used, dates/roles/provenance and clear separation from unadmitted candidates or failed attempts |
| Project PPT | Problem/users, official data, system/Agentic RAG design, connected loops, UX, eval results, deployment and limitations |
| Five-minute demo video | Final deployed app demonstrating a sourced answer, exception/review, weekly evidence and recurrence/approved reuse; distinguish previews from confirmed effects |

UI improvements follow assembled local testing and receive regression checks before deployment. The implementation sequence lives in [P4](implementation-plan.md#p4--local-acceptance-ui-improvements-deployment-and-submission); Git/publication authorization remains governed by AGENTS.md. Final submission links must refer to the same verified release.

## Experience priorities and success

- Show the answer as soon as it is eligible, then citation/source dates. Explain the wait only for actual review or execution.
- Make BER/TER understandable without comparisons or cost calculations.
- Show recurrence and actual reuse; never use illustrative numbers as live metrics.
- Offer relevant educational links for limitations. Use SCORES only for appropriate grievances, not every refusal.
- Keep external-action labels explicit and independent.
- [Feature Requests](feature-request.md) records new ideas and deferred scope without repeating this brief.

[Evaluation](evaluation.md) owns measures and acceptance cases. Completion requires R12 evidence and passing privacy, source, shape, ownership, publication, and applicable approval checks. No savings, latency, or reliability claim is accepted without a measured workload.
