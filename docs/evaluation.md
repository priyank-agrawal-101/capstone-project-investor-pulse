# Evaluation report

This report covers the admitted mutual-fund/support scope and the connected weekly workflow. [Requirements](product-brief.md#requirements) define acceptance; machine-readable evidence retains exact datasets, code/provider/source identities and original failures.

## Submitted evals report

The evaluated application passes the scoped software, answer, weekly publication and recovery checks below. This is not a traffic-wide accuracy or reliability claim. The presentation and five-minute video remain submission deliverables.

### Datasets and methods

- Preserve the original frozen retrieval and golden/adversarial/edge datasets. Reviewed eligibility/source-label annotations are reported separately.
- Use isolated stores and labelled fixtures for software tests and state diffs.
- Measure live generation, independent AI review and hosted journeys separately from fixture tests.
- Sample fifteen claims across response and weekly outputs, retaining exact official proofs or cleared anonymous review references.
- Do not add overlapping tests/runs into a larger accuracy denominator. A source match is not general answer accuracy, and AI review is not independent human annotation.

### Measured results

| Check | Result | Evidence / interpretation |
| --- | --- | --- |
| Backend regression | 263 passed | [Software receipt](../data/evals/pd02-20261221-submission-app/software.json) |
| Golden / adversarial / edge | 12/12, 12/12, 16/18; two external skips | Same receipt; 40 case references overlap backend tests |
| Research / frontend | 38 research checks; typecheck/build pass; 37 browser passes, one optional skip | Browser fixtures and actual hosted checks remain separate |
| Frozen retrieval | 12/18 raw; 12/14 original eligible; 12/12 currently applicable | [Retrieval receipt](../data/evals/pd02-20261221-qualified-v4/receipt.json): four trading expectations outside accepted MF scope and two user-excluded HDFC primary cases |
| Held-out development cases | 61/64 strict; 64/64 with reviewed labels | Same receipt; original cases unchanged, project-authored annotations |
| Used official sources | 38 distinct URLs selected locally | [Source manifest](source-manifest/README.md); deployed corpus has [matching source hashes](../data/evals/pd02-20261221-hosted-verified/corpus-parity.json), not 38 hosted answer URLs |
| Generated family qualification | 16/16 supported automatic releases; 30/30 audited claims; 16 seeded negatives caught | [Live receipt](../data/evals/pd02-20261221-qualified-v4/live.json); source withdrawal withheld the dependent answer |
| Connected state journey | Five accepted questions; edit/reject/approve, privacy and ownership controls pass; no new model calls | [State diffs](../data/evals/pd02-20261221-submission-app/actual-journey.json) |
| Real weekly cycle | 729 reviews, 19 batches, zero failed batches; 136 words and three quotes | [Cycle](../data/evals/pd02-20261221-hosted-verified/monday-cycle.json); exact-file import and [publication](../data/evals/pd02-20261221-hosted-verified/weekly-publication.json) separately approved |
| Approved knowledge reuse | Corrected BER/TER package activated; later question used zero model calls | [Activation/reuse](../data/evals/pd02-20261221-hosted-verified/expense-reactivation.json) |
| Hosted generated display | Single submission, source/date, reload, owner/private/origin denial and mobile checks pass | [Browser receipt](../data/evals/pd02-20261221-browser-recheck/receipt.json) |
| Broader hosted probes | 12/18 source matches; 4/4 controls; 2/3 generated probes initially | [Original run](../data/evals/pd02-20261221-hosted-verified/api-verification-current.json); the withheld redemption probe's [targeted recheck](../data/evals/pd02-20261221-hosted-redemption-recheck/api-results-current.json) passed 1/1 |
| NAV scheduler | Thirty schemes checked; no newer values, prior facts retained | [Live tick](../data/evals/pd02-20261221-hosted-verified/nav_refresh-scheduled.json); actual advancement remains unobserved |
| Recovery / operations | Restore and compatible current/prior/current images preserve saved state; actual restart and IaC checks pass | [Recovery](../data/evals/pd02-20261221-recovery/receipt.json), [operations](../data/evals/pd02-20261221-final-ops/README.md) |
| Public dashboard | Published review count and current knowledge visible; no overflow or writes | [Actual display](../data/evals/pd02-20261221-final-ops/public-display.json) |
| Google effects | Two separately approved configured-target actions confirmed; no email sent | [Target qualification](../data/evals/p43-20261221-google-qualified/README.md); current live effects are disabled |

### Individual-agent/model results

| Role | Measured evidence | Limit |
| --- | --- | --- |
| Orchestrator | Sixteen supported live paths plus scope/identity/control regressions | No standalone independently labelled routing score |
| Agentic RAG | Frozen/held-out outcomes, 38 used URLs, qualified generated and approved-reuse paths | No representative-traffic precision/recall |
| Reviewer | Thirty supported audited claims and sixteen caught seeded negatives | Separate AI requests, not independent human labels |
| Weekly specialist | Real completed-week classification/synthesis and separately approved publication | Counts are code-owned; human theme-agreement/usefulness is unmeasured |
| Assembled application | Forty applicable system cases, state isolation, hosted display and recovery | External fixture skips and target-specific integration limits remain explicit |

Live response qualification used Azure OpenAI `gpt-6.2-sol`: 56 physical calls, 32,890 reported tokens and zero unknown-usage attempts. The new weekly cycle used 21 calls with no repair. Groq fallback is disabled/unqualified. No monetary savings or general latency/reliability claim follows from these samples.

### Required assembled-system checks

| Assignment check | Verdict |
| --- | --- |
| Feasibility | Passed for the tested admitted scope: sourced answers, explicit limitations, durable records, approved reuse, weekly processing/publication and recovery |
| Correctness of edits | Passed target/version state diffs and atomic import/decision tests; each publication/activation/effect approval remains independent |
| Grounding/compliance | Passed hard source/privacy/shape/ownership controls and the cross-loop fifteen-claim sample |

The [fifteen-claim audit](../data/evals/pd02-20261221-submission-report/claim-audit.json) includes twelve exact fund/count/quote checks and three separately audited generated claims. Each keeps its supporting source/date/location or anonymous feedback reference and reviewer provenance. [Detailed metrics](../data/evals/pd02-20261221-submission-report/metrics.json) retain the full denominators.

### Limits and remaining work

- Raw frozen scores and the initial hosted failure remain recorded; passing rechecks do not erase them.
- Cases and annotations are project-authored. No independent-human semantic accuracy, theme agreement or representative-traffic score is available.
- Fresh AMC catalogs were blocked. Conflicting Multicap duration, Liquid Day 7+, other unknown lock-ins/mode availability and MF-specific tax-report location remain [source limitations](../data/evals/pd02-20261221-source-dispositions/README.md).
- HDFC primary crawling is excluded; verified AMFI HDFC facts remain usable. Snapshots do not make a live-price/availability promise.
- A real newer-date NAV activation still needs observation; positive advancement fixtures are not live evidence.
- Complete the presentation, five-minute video and [six-link submission check](../data/evals/pd02-20261221-final-ops/submission-links.json). Connect with Human and Gmail sending remain outside Release 1.

### Reproduce

Run backend/frontend checks from [README](../README.md#verify). [evaluate_pd01.py](../scripts/evaluate_pd01.py) exercises frozen/held-out cases and optional live qualification; [evaluate_system.py](../scripts/evaluate_system.py) combines software, state diffs and separately pinned live/display receipts. Use new output names and explicit live switches for paid calls. Neither evaluation publishes candidates or approves effects.

Original snapshots, runs and failures remain in the linked evidence files; the review report presents the current measured scope rather than the build chronology.
