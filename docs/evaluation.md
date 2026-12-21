# InvestorPulse — Release 1 evaluation report

This document owns cases, measures, scores, and their limits. Current application/hosting state lives in [README](../README.md).

This is the canonical **Markdown evals report** required by the [submission deliverables](product-brief.md#release-1-submission-deliverables). The submitted report below reconciles measured evidence for the evaluated candidate. Dated methods, earlier results and failures remain preserved afterward.

## Submitted evals report

Reconciled 21 December 2026 after scheduler corrections, reviewed Groww terms and the real Monday cycle. The tested application scope passes the checks below. HDFC primary evidence is excluded by user instruction. Full submission still requires PPT, five-minute video and final same-release link verification. Original failures and raw benchmark scores remain preserved.

### Evaluated release and data

The [production app](https://capstone-investment-pulse.vercel.app) and [backend](https://capstone-project-investor-pulse-production.up.railway.app/healthz) run candidate `48f2edcc341991af2eddf9f34be72f29ad72e357866d7a82b9c8b21d29487bb9`. [Admission](../data/evals/pd02-20261221-hosted-verified/source-admission.json) records 90 AMFI facts across 30 Direct Growth schemes, 17 support, two education and 36 scheme-term passages. Twenty exact reviewed projections add Groww application/SIP minima and two exit-load scopes. Dates, units, multiples and conditions remain intact; document dates are labelled separately from financial effective dates.

The original 830 cleared reviews remain private. The user approved an exact new 729-row file and quote reuse, then separately approved [publication](../data/evals/pd02-20261221-hosted-verified/weekly-publication.json) of its version-1 pulse. There are two public weeks; new drafts preserve previous publications. [Corrected BER/TER reactivation](../data/evals/pd02-20261221-hosted-verified/expense-reactivation.json) restores zero-call approved reuse after the old package became stale from a date-basis correction. [Actual public dashboard](../data/evals/pd02-20261221-final-ops/public-display.json) shows the new 729-row week and both current approved explainers on desktop/mobile with no overflow or writes. Google effects remain disabled; earlier two confirmed action receipts are history of their exact approved targets, not new writes.

### Datasets, methods and measured results

| Check | Actual result | Evidence and limits |
| --- | --- | --- |
| Golden / adversarial / edge | 12/12, 12/12, 16/18; two external cases skipped | [Software](../data/evals/pd02-20261221-submission-app/software.json); 40 references overlap backend tests |
| Backend / research | 263 backend tests pass; 38 research tests pass | Full isolated regression; no live-score inference from fixtures |
| Frontend | Typecheck and production build pass; 37 browser cases pass, one optional live-corpus case skipped | Route fixtures cover import review, full-file reading, pause/refusal and IST boundaries; actual hosting checked separately |
| Frozen retrieval | **12/18 raw; 12/14 original eligible; 12/12 currently applicable** | [Receipt](../data/evals/pd02-20261221-qualified-v4/receipt.json), [dispositions](../data/evals/pd02-20261221-source-dispositions/README.md); four trading expectations outside accepted MF scope, two user-excluded HDFC primary cases. Raw cases unchanged |
| Held-out development cases | **61/64 strict; 64/64 separately reviewed labels** | Same receipt; old two source-ID corrections plus PH58 now has reviewed ELSS lock evidence. Project-authored labels, not independent human accuracy |
| Used official sources | **38 distinct URLs** selected locally | [Manifest](source-manifest/README.md#pd02-verified-used-sources); hosted 145-candidate corpus has exact snapshot-hash parity. Catalog entries do not count; not 38 hosted answer URLs |
| Live generated family | **16/16 supported and automatically released; 30 audited claims supported; 16 seeded negatives caught; withdrawal withheld** | [Live qualification](../data/evals/pd02-20261221-qualified-v4/live.json); 56 physical calls, 32,890 reported tokens, zero unknown usage. Exact code/profile/source hashes, separate AI audit requests |
| Actual isolated connected journey | Five accepted questions add five jobs/signals; edit/reject/approve, privacy refusal, owner denial and public/private reads pass; zero model calls | [State diffs](../data/evals/pd02-20261221-submission-app/actual-journey.json); old expense package correctly withheld before exact reactivation, AutoPay reuse retained |
| Fresh synthesis on original cleared feedback | Passed; 830 cached classifications, three quotes, 179 words, four calls and one repair; unpublished | [Weekly receipt](../data/evals/pd02-20261221-submission-app/live-weekly.json). Earlier failures remain; this result is separate from the new week |
| Real Monday cycle | 729 classified reviews, 19 batches, zero failed batches; 136 words, three quotes; 21 calls, zero repairs | [Cycle](../data/evals/pd02-20261221-hosted-verified/monday-cycle.json). Completed source pagination, 73 privacy exclusions; later exact user-approved publication. No recurrence signal, so no invented new explainer |
| Hosted generated display | One actual hero submission, citation/document date, saved reload, owner/private/origin denials and 320px layout pass | [Browser receipt](../data/evals/pd02-20261221-browser-recheck/receipt.json); first transient read failure preserved separately |
| Broader hosted questions | 12/18 raw source matches; 4/4 controls; 2/3 generated probes initially | [Original hosted run](../data/evals/pd02-20261221-hosted-verified/api-verification-current.json); redemption failed safely and its [targeted recheck](../data/evals/pd02-20261221-hosted-redemption-recheck/api-results-current.json) passed 1/1. Do not erase or combine the initial failure |
| Scheduler adverse/recovery checks | Stale-base, lease/attempt fencing, pause, exhausted status, older-key recovery, privacy/quotes, atomic decisions and UTC/IST boundaries pass | [Original failed review](../data/evals/app-review-20261221-verified/README.md) preserved; corrected cases in `backend/tests/test_scheduler_guards.py` and staged-import browser tests |
| Real NAV tick | Feed checked 30 schemes, zero newer values; existing facts retained, retry explicit | [Scheduled receipt](../data/evals/pd02-20261221-hosted-verified/nav_refresh-scheduled.json). No actual newer-value activation claim; positive advancement/crash cases use labelled fakes |
| Hosted restore and image rollback | Current → compatible prior → current images preserve corpus, saved reply and terminal effect states | [Recovery](../data/evals/pd02-20261221-recovery/receipt.json); private immutable backup restored into unused paths on a temporary service/volume. Production history untouched; effects blocked |

### Individual AI roles and assembled-system checks

| Role | Measured result | Limit |
| --- | --- | --- |
| Orchestrator | Sixteen supported live cases plus scoped routing/identity/control regressions | No standalone independent routing-accuracy score |
| Agentic RAG | Raw 12/18 retrieval, strict 61/64 held-out; 38 used URLs; exact current generated family and approved reuse | Dated source scope and justified evidence gaps; no representative-traffic precision/recall |
| Reviewer | 30/30 generated claims supported; 16/16 seeded negatives caught; code independently owns hard release checks | AI requests are separate, not independent human labels; one initial hosted provider/workflow failure remains recorded |
| Weekly specialist | Fresh original-feedback synthesis passes after repair; new Monday cycle passes without repair and is separately approved/published | Counts recomputed in code; no independent-human theme-agreement or broad usefulness score |
| Assembled app | 40 applicable system cases, stored-state journey, real display/publication and isolated hosted recovery pass | External integration fixtures remain skips; historical exact Google qualification is read separately |

| Assignment check | Evidence and verdict |
| --- | --- |
| Feasibility | Passed for the tested admitted scope: sourced answers, honest limitations, durable records, approved reuse, real weekly import/synthesis/publication and compatible recovery |
| Correctness of edits | Passed isolated target/version diffs and corrected concurrent import/decision tests; exact weekly and knowledge approvals remain separate from external actions |
| Grounding/compliance | Passed hard source/privacy/shape/ownership controls and the [fifteen-claim sample](../data/evals/pd02-20261221-submission-report/claim-audit.json), spanning official responses and cleared weekly counts/quotes |

[Fully reconciled metrics](../data/evals/pd02-20261221-submission-report/metrics.json) retain denominators and provenance. The fifteen claims select twelve exact fund/count/quote checks plus three already separately audited generated claims; overlapping samples are not added into a new accuracy score. Azure OpenAI `gpt-6.2-sol` uses the v1 gateway. Groq fallback is disabled and unqualified; no price, savings or overall reliability claim is made.

### Remaining acceptance limits and submission work

- Observe a real newer-date NAV activation; holidays/equal dates correctly retain existing facts. Fake-source advancement does not establish live advancement.
- Saved dated Groww terms remain usable within their exact scope. Fresh catalogs returned HTTP 403; conflicting Multicap duration, Liquid Day 7+, other unknown lock-ins/mode availability and MF-specific tax-report location remain explicit justified gaps. HDFC primary acquisition is excluded by the user, not a pending crawler task.
- [Final operations](../data/evals/pd02-20261221-final-ops/README.md) verify volume-preserving Railway IaC, disabled Google effects, enabled schedules, Git-connected deployment and persisted state/browser ownership after an actual restart. No production service reads legacy configuration.
- Finish PPT, five-minute video and the final six-link check after technical acceptance. Connect with Human is user-deferred; Gmail sending and unapproved Google actions are outside this release.

The Markdown report has the required datasets/methods, actual role/model/system results, three checks, state diffs, fifteen claims and limitations. This format compliance is separate from completion of all six submission artifacts. Reproduce with new names using `scripts/evaluate_pd01.py`, `scripts/evaluate_system.py` and the hosted runner; provider calls require explicit live switches. Keep original snapshots, failures and unknown outcomes.

## Historical scheduler review — before corrections

Reconciled locally after PD01 deployment and the scheduler review. **Full Release 1 acceptance is incomplete.** Core regression checks pass, but the new local scheduler has reproduced privacy/approval/recovery defects and the fresh live weekly synthesis failed. This verdict supersedes the pre-PD01 summary preserved below.

### Current release and measured scope

| Item | Current identity / result |
| --- | --- |
| Published baseline | Git [`0337fa00db6de3a322a114cf8310b58f000c8b1b`](https://github.com/priyank-agrawal-101/capstone-project-investor-pulse/tree/0337fa00db6de3a322a114cf8310b58f000c8b1b), including reviewed PD01 code, sources and earlier evaluation evidence |
| Deployed candidate | `238a714ccf21ae5c11125d75d0c755be733e24c0e474e4bf0175ee26b8f41cdc`; [fresh health/read checks](../data/evals/app-review-20261221-verified/production-state.json) and [hosted verification](../data/evals/app-review-20261221-hosted/verification.json) match |
| App | [Production frontend](https://capstone-investment-pulse.vercel.app) / [backend health](https://capstone-project-investor-pulse-production.up.railway.app/healthz) |
| Deployed official corpus | 90 NAV/BER/TER facts across 30 Direct Growth schemes, 17 support, two education and 16 scheme-term passages; [exact activation receipt](../data/evals/pd01-20261221-hosted/source-admission.json) |
| Local overlay | Scheduler, NAV refresh and staged review imports; not deployed. Authenticated production scheduler route returns 404. This review and report reconciliation are also local changes |
| Weekly/knowledge | Previously cleared 830 reviews, one published partial pulse and two approved version-3 explainers retained; no new publication or Google effect in this review |

The [review manifest](../data/evals/app-review-20261221-verified/manifest.json) pins current source/dataset/evidence hashes. The [detailed retest](../data/evals/app-review-20261221-verified/README.md) separates local software, actual isolated state, live providers, hosted reads and scheduler fixtures. Historical successful weekly/provider/effect runs remain evidence of their own artifacts; they do not override a new failed run.

### Datasets, methods and actual results

| Check | Actual result | Evidence / limits |
| --- | --- | --- |
| Golden / adversarial / edge | 12/12, 12/12, 16/18; two external cases skipped | [Software receipt](../data/evals/app-review-20261221-verified/software.json); original frozen datasets and scope overlay preserved; 40 passing references overlap backend tests |
| Full local backend | 206 passed, zero failures | Same receipt; includes 18 existing scheduler tests, which miss the new review probes |
| Exact deployed-source regression | 188 passed in the separately recorded Git/PD01 qualification | [Deployment evidence](../data/evals/pd01-20261221-hosted/README.md); not the scheduler overlay's 206-test result |
| Research / frontend | 38 research tests; typecheck/build pass; production browser 35 passed, one optional live-corpus test skipped | [Validation](../data/evals/app-review-20261221-verified/validation.json); browser tests use labelled route fixtures. Initial dev run: 33 passed/two failed/one skipped; duplicate dev reads consumed one-shot failure fixtures, both pass in production |
| Fresh actual hosted checks | 11/11 passed | [Hosted receipt](../data/evals/app-review-20261221-hosted/verification.json); six public screens, mobile, access/session and reviewer login/logout; no new question, import or Google write; full hosted gate false |
| Frozen retrieval | 12/18 strict; 12/14 eligible | [Fresh retrieval](../data/evals/app-review-20261221-retrieval/receipt.json); original misses and separate eligibility retained; a source-coverage score, not general answer accuracy |
| New held-out cases | 62/64 strict; 64/64 with separate expected-source-ID corrections | Same receipt; project-authored and used during development, not independent human labels |
| Used official sources | 35 distinct URLs selected in local answer/retrieval probes | [Source manifest](source-manifest/README.md#pd01-verified-local-used-sources); previous actual hosted answer run used 14 distinct URLs; catalog entries do not count |
| Fresh live response audit | 11 supported candidates, 26/26 claims supported; 11/11 seeded negatives caught | [Live receipt](../data/evals/app-review-20261221-live/live.json); 41 physical model calls, 24,550 known tokens, zero unknown-usage attempts; automatic release disabled in this isolated audit. Generic source-match fields are unscored for this live workload without expected-source labels |
| Deployed automatic generation | Earlier current-family qualification: 25 audited claims, 11 automatic releases, 11 seeded negatives caught; three actual hosted generated answers plus browser display/reload and same-image restart passed | [Exact deployed-family qualification](../data/evals/pd01-rollout-family-verified/README.md) / [hosted run](../data/evals/pd01-20261221-hosted/README.md); retained evidence, not new submissions in this review |
| Actual isolated connected journey | Five accepted questions add five jobs/signals/publications; typed facts, approved reuse, denied private reads, privacy refusal and edit/reject/approve isolation pass; zero new model calls | [State diffs](../data/evals/app-review-20261221-verified/actual-journey.json); actual admitted/cleared state copied to isolated stores; original store unchanged |
| Fresh live weekly synthesis | Failed: `SYNTHESIS_BLOCKED`, two calls and one repair; zero failed classification batches, 830 cache hits; candidate unpublished | [Weekly receipt](../data/evals/app-review-20261221-verified/live-weekly.json) / [diagnostics](../data/evals/app-review-20261221-verified/weekly-diagnostics.json); both attempts used `return/returns`, triggering the financial-term guard; no semantic-review call reached |
| Scheduler review | Eight reproduced unmet contracts, plus a UTC/IST review-boundary defect | [Review probes](../data/evals/app-review-20261221-verified/scheduler-review.json) / [timezone](../data/evals/app-review-20261221-verified/source-timezone-review.json); not production incidents; official AMFI header/14,540-code parser read passed separately |

### Individual-agent/model evaluation

| Role | Actual measured evidence | Limit |
| --- | --- | --- |
| Orchestrator | Eleven fresh supported workflow candidates across KYC, SIP/mandates, redemption and scheme terms, plus scoped routing/clarification fixtures | No standalone independently labelled routing-accuracy score |
| Agentic RAG | 12/18 frozen source coverage, 62/64 strict held-out outcomes; 35 used official URLs; fresh actual typed/approved-reuse journey passes | Inaccessible primary evidence remains explicit; no independent retrieval precision/recall or representative traffic score |
| Reviewer | Fresh separate live audit supports 26/26 generated claims and catches 11/11 seeded unsupported claims; prior exact-family automatic releases retained | Separate AI requests, not independent human annotation; generated audit kept automatic release disabled |
| Weekly specialist | Previously approved 830-assignment pulse/count/quote evidence retained; fresh synthesis succeeds in **0/1** run after one bounded repair, two calls; 830 cached classifications and zero failed batches | No fresh human classification-agreement score; prior successful synthesis does not replace this failure |
| Assembled application | 40 applicable system dataset cases pass/two external skips; five-question state journey and 11 hosted checks pass | New scheduler/import gates fail; full-app acceptance is not a pass |

Azure OpenAI deployment `gpt-6.2-sol` with the v1 gateway was used for the fresh live calls; exact profile/code/source hashes are in the receipts. Groq hosted fallback remains unqualified/disabled. Counts, scope, authorization, source release and budgets remain code-owned. No cost-saving or reliability claim follows from this small workload.

### Three required assembled-system checks

| Assignment check | Current evidence and verdict |
| --- | --- |
| Feasibility | **Partial.** Core accepted questions, truthful limitations, stored outputs and previously approved weekly evidence pass. Fresh weekly synthesis fails safely before publication; scheduler recovery is incomplete |
| Correctness of edits | **Partial.** Fresh answer edit/reject/approve state diffs preserve other targets and reject stale versions. The new staged-import rejection race still imports a rejected file. Prior separately approved Docs/Gmail readback/replay evidence is retained; no new external effect |
| Grounding/compliance | **Partial.** [Fifteen supported claims across both loops](../data/evals/app-review-20261221-verified/claim-audit.json), current adversarial controls and fresh response audits pass. A sensitive synthetic review identifier persists in the new staging CSV, and uploaded quote eligibility bypasses the approval opt-in |

The fifteen-claim sample contains twelve fresh exact fund/count/cleared-quote checks and three claims selected from the new 26-claim separate AI audit. Each retains its source/date/location or private anonymous review reference, artifact identity, applicability and reviewer provenance. These overlapping samples are not added into a new accuracy denominator. Earlier independent Google action qualification and human context decisions remain linked in the historical sections.

### Pending project and submission work

1. Fix the scheduler's stale-base activation, quote opt-in, identifier privacy, approval/rejection race, lease fencing, pause enforcement, exhausted status and older-key recovery; normalize review timestamps, pin the backend dependency, expose partial-fetch coverage and allow review of the full exact staged file. Then qualify a real NAV tick, approved weekly import/Monday pulse and restart on the intended deployment.
2. Resolve fresh weekly synthesis reliability without weakening source/privacy checks. Keep the failed candidate and earlier successes separate. Complete HDFC primary terms/minimums and unresolved lock-in/mode/tax-report/Liquid Day 7+ evidence dispositions under [PD01](implementation-plan.md#pd01--close-official-source-coverage-and-validate-broader-answers).
3. Finish compatible backup restoration/image rollback and broader hosted reviewer/recovery state diffs. The current same-image restart evidence is not a restore/rollback qualification.
4. The repository, deployed app, Markdown evals report and 35-source manifest exist. **PPT, five-minute demo video and final six-link same-release verification remain pending.** Publish this reconciled report/new evidence on the selected submission revision after authorized review; these local changes have not been pushed.
5. Reconcile the older assembled runner's hardcoded pre-PD01 limitations and old live receipt assumptions before using its final gate as a current submission verdict. R13 Connect with Human remains user-deferred; Gmail sending and Docs create/replace are outside the agreed Release 1 scope.

The Markdown report meets the required structure: datasets/methods, actual role/model/system results, the three checks, state diffs, a fifteen-claim audit and limitations. **That format compliance does not establish full project or submission completion.** Reproduction commands and source locations are in the [review package](../data/evals/app-review-20261221-verified/README.md); use new output names. Initial environment/harness/dev-browser failures remain preserved in private diagnostics, with safe summaries in the manifest.

## Historical submitted report — before PD01 and scheduler retest

Finalized locally · . **The tested application scope passes its recorded checks; full Release 1 acceptance remains incomplete.** Broader official-source coverage, scheduled hosted recovery/rollback and final submission artifacts remain open. Report finalization does not mark these requirements passed.

### Evaluated release and evidence identity

| Item | Pinned identity |
| --- | --- |
| Candidate source | Git revision [`8e16196371b66f0497ccb14054cf54ad34831daf`](https://github.com/priyank-agrawal-101/capstone-project-investor-pulse/tree/8e16196371b66f0497ccb14054cf54ad34831daf) |
| Deployment candidate | `74e2697e2490b06baa8e90acc4953c0a9f59fe394169fe9a48f31be9805f4fa4`; actual backend health matches the [candidate manifest](../data/evals/p44-20261221-hero-nav/candidate.json); all 24 backend source files match the tested Git archive |
| Frontend | [Production app](https://capstone-investment-pulse.vercel.app); Vercel deployment `dpl_HL3akFMc76iEE2iZcT5VGZi2DSfj`, READY, production/main, same Git revision |
| Backend | `https://capstone-project-investor-pulse-production.up.railway.app`; FastAPI/managed workers, persistent SQLite schema version 5 |
| Active corpus | `corpus-16e63239b8980b8182d17dd6d43c919391eb6170bfc9f7467697647b26b06aee`; 90 facts across 30 Direct Growth schemes, two support and two education passages, seven immutable snapshot hashes, six distinct official citation URLs |
| Weekly/knowledge state | 830 cleared reviews; published pulse version 1/hash `00b7ec60bc021915e11170af3c86e5e784bbdb79d94a81ca590e6bfeead28f20`; two active version-3 explainers, with hashes in the [corpus receipt](../data/evals/p45-20261221-final-report/corpus.json) |
| Model and policy | Azure OpenAI deployment `gpt-6.2-sol`, v1 gateway; `evidence-roles-v1`, `reply-gate-v2`; weekly synthesis `weekly-evidence-v5-linked-action-evidence`, classification `weekly-evidence-v2-compact-ids`, taxonomy `weekly-primary-v2`. Groq hosted fallback remains unqualified/disabled |
| Local code overlay | The MCP exception-group/refusal-code fix and four regression cases are tested locally, **not deployed**. Its 180-test result is separate from the deployed candidate's 176 tests |

The [final evidence manifest](../data/evals/p45-20261221-final-report/manifest.json) pins candidate/platform identities, dataset and selected evidence hashes, and the local overlay. The report and new evidence still need publication on an identifiable repository revision; the candidate source link above does not claim to contain these local report edits.

### Method and datasets

Fresh software checks ran from a read-only Git archive matching the deployed backend. Fresh Playwright checks used actual Vercel/Railway origins without route fixtures, covering reads, sessions, access boundaries and reviewer login/logout. They submitted no question and performed no Google effect. Earlier live-provider, generated-display, genuine-feedback, approved-reuse and separately approved Google-action runs remain separately identified; report finalization made no new paid model call or external content write.

| Dataset / check | Denominator and label provenance | Final evidence |
| --- | --- | --- |
| [Golden](../evals/datasets/system-golden-cases.json) | 12 project-authored cases; admitted facts/procedures, weekly flow, reviewed reuse and release behavior | 12 passed |
| [Adversarial](../evals/datasets/system-adversarial-cases.json) | 12 project-authored cases; scope/privacy, identity, unsupported content, authorization and approval boundaries | 12 passed |
| [Edge](../evals/datasets/system-edge-cases.json) | 18 project-authored cases; conditions, partial weeks, retries, version races, runtime/recovery | 16 passed; SE17 and SE18 skipped in the local dataset runner |
| [Scope overlay](../evals/datasets/system-scope-overrides.json) | SG08/SE10 apply the user-deferred Connect with Human scope; original datasets preserved | Hash pinned alongside the three datasets |
| [Frozen retrieval](../evals/datasets/data-retrieval-cases.json) | 18 unchanged expected-source cases from the broader original research corpus | 2/18 expected-source matches on the admitted application subset |
| [Expense cases](../evals/datasets/expense-basis-cases.json) | Seven retained fee/basis/condition probes | Outcomes retained in the response receipt; no separate seven-case live accuracy score claimed |

The [candidate software receipt](../data/evals/p45-20261221-candidate-software/software.json) maps all 42 system cases to executable tests and G01–G08. Parameterized backend assertions and dataset cases have different denominators; the 40 passed dataset references are part of the 176 backend tests, not 40 extra tests. SE17/SE18 require external capability/hosting evidence; later real Google and hosted receipts qualify selected journeys separately without rewriting these local skips.

These cases were frozen and repeatedly used during development. There is no independently labelled held-out split or independent human semantic-accuracy score. Privacy values are generated only during isolated execution; persisted datasets contain generator instructions.

### Measured results

| Measure | Actual result | Evidence and practical limit |
| --- | --- | --- |
| Exact deployed-source regression | 176/176 backend tests; zero failures. System datasets: 40 passed, two skipped, zero failed | [Fresh candidate run](../data/evals/p45-20261221-candidate-software/README.md); isolated fixtures/services, not live-model accuracy |
| Current hosted read/session/browser checks | 11/11 passed | [Fresh hosted run](../data/evals/p45-20261221-hosted-final/README.md); six public screens, mobile overflow, candidate/readiness, public-only pulse, secure ownership/origin boundaries and reviewer login/logout; full hosted gate remains false |
| Exact typed facts | 90/90 NAV/BER/TER questions answered; eight/eight deterministic response cases passed | [Hosted evaluator receipt](../data/evals/p44-20261221-railway-family/receipt.json); evaluator uses isolated stores; broader unsupported terms remain withheld |
| Frozen retrieval coverage | 2/18 expected-source matches (11.1%) | Same receipt; a coverage shortfall, not an 11.1% general answer-accuracy claim. The older research prototype's 17/18 is not substituted for this result |
| Hosted generated family | Eight/eight checked artifacts automatically released; 17/17 separately AI-audited claims supported, zero failed claims; eight/eight seeded unsupported claims caught | [Live receipt](../data/evals/p44-20261221-railway-family/live.json); repeated UPI AutoPay topic, project-authored sample. Active corpus ID and all seven snapshot hashes match the current corpus |
| Actual generated browser display | One actual submission; generated answer/source/date and reload preserved; zero page errors or mobile overflow | [Earlier Vercel display](../data/evals/p44-20261221-vercel-generated/verification.json); earlier UI/candidate, retained as historical live display evidence, not a new question on the final candidate |
| Genuine weekly evidence | 830/830 checked assignments; zero failed batches; three exact quotes; explicitly partial published pulse | [Reviewed weekly evidence](../data/evals/p3-20261221-review-ready/weekly-evidence.json) and [exact human decisions](../data/evals/p3-20261221-review-ready/human-actions.json). Classification agreement with independent human labels is unmeasured |
| Connected reuse | Two actual later questions reused approved version-3 UPI and BER/TER explainers, zero model calls | [UPI reuse](../data/evals/p3-20261221-review-ready/actual-reuse.json), [fund reuse](../data/evals/p3-20261221-review-ready/fund-reuse.json). Validation-origin recurrence inputs remain distinct from organic investor demand |
| Revised live weekly synthesis | Passed after one bounded repair; four physical synthesis/review calls, three quotes, 181 words; new candidate remains private | [Preserved live weekly run](../data/evals/p4-20261221-accepted/live-weekly.json); not a new publication or broad synthesis-quality score |
| Independent Google effects | Two separately approved actions confirmed: one exact Docs append, one Gmail draft. Confirmed replays retained IDs/hashes; ledger increased from five to seven operations | [Google qualification](../data/evals/p43-20261221-google-qualified/README.md); Doc readback contains one exact 1,267-character inserted block. No email sent; only configured targets/payloads qualified |
| Local adapter correction / assembled regression | 30/30 action tests; 180/180 full backend tests; two/two real missing-confirmation probes preserve the server refusal code. Fresh assembled run passes scoped API/dataset checks with retained weekly evidence and zero new model calls | [Qualification](../data/evals/p43-20261221-google-qualified/README.md) and [fresh assembled run](../data/evals/p45-20261221-overlay-assembled/README.md); unpublished local overlay, not the deployed candidate's software result |

Full machine-readable denominators are in [metrics](../data/evals/p45-20261221-final-report/metrics.json). Overlapping runs are not added together to inflate samples or passes. Zero failed claims in a small tested family does not establish zero false releases across arbitrary questions.

### Individual AI roles

| Role | Observed evidence | Unmeasured / incomplete |
| --- | --- | --- |
| Orchestrator | Typed routing and eight live same-topic response runs exercise planning, scope and clarification; supported paths produce actual evidence-tool traces | Standalone held-out route accuracy, false refusals and identity-selection error rate |
| Agentic RAG | 90 typed facts, scoped official-passage retrieval, generated source-family checks and two actual approved-explainer reuses; frozen expected-source coverage is 2/18 | Broad evidence precision/recall and held-out question coverage; automatic-answer coverage over representative traffic |
| Reviewer | Production semantic review precedes eligible generated release; separate live audit supports 17 claims and catches eight seeded unsupported claims | Independent-human issue recall, false-block rate and statistically reliable false-release rate |
| Weekly specialist | 830 checked assignments feed code-owned counts; revised evidence-linked synthesis passes separate live review after one repair; published quotes have exact references | Independent-human theme agreement and general quote/action quality; three action-context checks are a small project-author sample |

Code owns counts, source eligibility, authorization, budget ceilings and exact approvals. Separate model requests constitute AI review; they are not independent human labels. The original per-role rubric is retained under [Individual-agent evaluation](#individual-agent-evaluation).

### The three assignment checks and fifteen-claim audit

| Required check | Observed evidence | Conclusion |
| --- | --- | --- |
| Feasibility | [Fresh isolated API journey with local overlay](../data/evals/p45-20261221-overlay-assembled/actual-journey.json): five accepted questions create five jobs/signals/publications, typed/reuse outcomes and safe limitations; retained real weekly processing reaches review with no new calls. Exact deployed-source datasets and current hosted smoke pass; actual Google actions confirm | Passed for the tested admitted-source/workflow scope; full source and scheduled hosted acceptance incomplete |
| Correctness of edits | Same journey: pending edit private, stale approval 409, reject/approve changes the intended target and leaves another question unchanged. Action-specific approvals and confirmed replays preserve exact IDs/hashes; source/pulse approvals do not imply another action | Target/version isolation demonstrated in isolated API tests and real approved effects; broad hosted edit/recovery journeys remain open |
| Grounding/compliance | [Final fifteen-claim sample](../data/evals/p45-20261221-final-report/claim-audit.json): six answer claims and nine weekly count/quote claims, all supported by retained source or review references. Current adversarial tests pass; actual API privacy probe is refused before persistence, with an allowed control and denied owner/reviewer reads | Passed recorded sample/control assertions; no exhaustive privacy/security or held-out semantic claim |

The fifteen-claim sample selects all twelve original exact fund/count/quote checks plus the first three previously audited generated procedure claims in stable order. Each keeps its original artifact/attempt, source/date/location or private anonymous review reference, applicability, judgment and reviewer provenance. It is evidence reconciliation, not a new independent audit. The [original extended audit](../data/evals/p4-20261221-accepted/claim-audit.json) retains twelve exact and sixteen generated checks; the [fresh assembled audit](../data/evals/p45-20261221-overlay-assembled/claim-audit.json) records twelve fresh exact checks and reuses the seventeen-claim hosted-family audit. The [project-author review](../data/evals/p4-20261221-accepted/author-audit.json) additionally records three new weekly action-context checks. These overlapping samples are not summed into a new accuracy denominator.

### Efficiency, persistence and failures

- The eight hosted generated samples report median elapsed time **7,323.66 ms**. Their production roles plus separate audits consume **32 physical model calls / 17,955 reported tokens**. The earlier individual generated API journey took about 9.9 seconds wall time; the Vercel display receipt reports about 7.95 seconds active execution. These are different measurements, not interchangeable latency statistics.
- Approved UPI and BER/TER reuse each uses zero model calls. The revised live weekly synthesis uses four calls and one repair, about 10.64 seconds recorded elapsed time. No general monetary savings, cold/warm benchmark, human waiting-time measure or customer usefulness score is available.
- Earlier two-question deterministic comparison: baseline median 5.9 ms, tool/graph median 39.0 ms; baseline withheld both while tool/graph answered both. This quality difference prevents a speed-saving claim. No dense/hybrid retrieval improvement is inferred.
- Hosted transfer/redeploy preserved source/artifact/question state; saved answers survived earlier redeploys. Local scheduled catchup/restart and isolated source-retirement withholding passed. Actual hosted scheduled catchup and wider compatible rollback/restore remain unexecuted. Google recovery reconciliation preserved a prechange snapshot, original ledger and audit trail; it did not redispatch an uncertain write.
- Preserve initial corpus/parser/identity failures, incomplete harness gates, initial weekly synthesis failures and repairs, provider-output failures, transient hosted read failures and the initial MCP refusal-code masking. Their dated sections and original receipts remain intact. Direct MCP refusal checks pass; the local adapter fix remains outside the deployed revision.

### Remaining acceptance limits and scope adaptations

1. **Official coverage:** six distinct official URLs actually used against the required 30+. The 155-URL candidate inventory is not admitted usage. Broader KYC/SIP/redemption/statement coverage, scheme-specific exit-load/minimum/lock-in/availability evidence, AMC corroboration and frozen/held-out retrieval repairs remain in [PD01](implementation-plan.md#pd01--close-official-source-coverage-and-validate-broader-answers).
2. **Operational acceptance:** hosted scheduled catchup, broader reviewer/edit/recovery state diffs and compatible rollback/restore need evidence. The hosted smoke runner still reports its full gate false; selected later Google/source/reuse evidence is reconciled here, not used to mark every pending journey complete.
3. **Quality:** no independent held-out role/system accuracy, human theme-label agreement, exhaustive security/privacy audit, representative automatic-answer coverage or customer savings/reliability measure. Groq hosted fallback is unqualified and disabled.
4. **Publication/submission:** report/evidence and the tested local adapter fix are not yet published. The source-manifest requirement, PPT, five-minute video and final six-link submission check remain open. The report is finalized as an evidence snapshot; the submission gate is not complete.
5. **Accepted adaptations:** [R15/D19](decisions.md) allows source/safety/semantic-checked eligible replies without per-answer human waiting; human edits, weekly publication/knowledge activation and each MCP action keep their approvals. Connect with Human is deferred under R13/D13. Gmail sending and Docs create/replace are outside this Release 1 surface. The [original assignment](problemStatement.txt) remains preserved.

### Reproduce and update

- The [system runner](../scripts/evaluate_system.py) and [candidate software manifest](../data/evals/p45-20261221-candidate-software/manifest.json) pin the datasets/test-node mapping. Reproduce the final deployed-source software result from Git revision `8e16196371b66f0497ccb14054cf54ad34831daf`; running the current working tree also tests the separate local adapter overlay.
- Run the [hosted verifier](../scripts/verify_hosted.mjs) with a **new** output name, the production origins and [candidate manifest](../data/evals/p44-20261221-hero-nav/candidate.json). Default mode makes no question or Google write. Reviewer credentials are process-only; no private session files enter Git. Exact command is in [Deployment](deployment-plan.md#hosted-verification).
- The fresh local-overlay assembled command passed: `AZURE_OPENAI_MODEL_NAME='' INVESTORPULSE_EFFECTS_ENABLED=0 backend/.venv/bin/python scripts/evaluate_system.py --output-name p45-next-assembled --response-run p44-20261221-railway-family --display-run p4-20261221-local-display --weekly-run p4-20261221-accepted`. The empty descriptive model-name metadata matches the original pinned receipt; it does not change the deployment selector. Use a new output name. `--weekly-run` reuses retained live evidence; `--live-weekly` is an explicit paid run and never inherits publication approval.
- Provider runs require new output names and independent capability/source-family qualification. A changed model, prompt, source, policy or candidate requires affected checks and an updated report manifest. Do not automatically rerun the two approved Google effects; confirmed replays and readback are the safe evidence path.

## Historical methods and run records

The sections below retain the original evaluation specifications and dated experiments. A pending statement describes that original run; the submitted report above reconciles later evidence. Earlier results are not overwritten or presented as measurements of a newer candidate.

## Data checks

| Check | Observed result | Evidence |
| --- | --- | --- |
| Fund identity and same-date NAV | 30/30 matched | [AMFI matches](../data/research/amfi-matches.json) |
| Expense basis | 30/30 captured BER/TER pairs verified against same-date Direct Plan disclosure | [Expense records](../data/research/fund-expenses.json) |
| Collector privacy cases | Eight sensitive cases plus three allowed controls passed; repeated sanitization idempotent | [Audit](../data/research/audit-review-scoped.json) |
| Review residual scan | Zero matches for four tested identifier patterns | Audit and [review manifest](../data/research/review-manifest.json) |

Automated pattern checks do not prove exhaustive PII detection. Independent source/quote acceptance has not been performed.

## P0 coverage and independent preflight

20 December 2026 · [Verified audit receipt](../data/audits/p0-20261220-verified/README.md). This is a research-coverage audit and isolated local capability run, not source admission, assembled-system/live-agent qualification or a corpus activation.

| Check | Observed result / limit | Evidence |
| --- | --- | --- |
| Roster and field coverage | 30 unique Direct Growth identities, 15 HDFC / 15 Groww; 270 field rows, seven support families, 49 Help passages, 17 education records and five optional resources | [Coverage matrix](../data/audits/p0-20261220-verified/coverage-matrix.json) |
| Candidate dispositions | 378 rows: 335 research-supported, 29 missing, eight ambiguous, six excluded. Supported means captured candidate evidence, not accepted answers. The missing rows are unknown lock-ins; ambiguities include the Groww Liquid boundary and complete support-family scope | Coverage matrix |
| Source admission / primary evidence | Read-only local store: 75 pending entries, no admitted entries. Eleven AMC identity probes support identity; none retains comparable per-field primary AMC proof. AMFI/platform proofs remain separate | Matrix and [safe inventory](../data/audits/p0-20261220-verified/asset-inventory.json) |
| Import contracts / acquisition | Minimums, availability and lock-in need backend mapping; NAV acquisition identity/date lineage and complete conditions need attention. Backlog ranks unsupported terms ahead of already verified facts | [Acquisition backlog](../data/audits/p0-20261220-verified/acquisition-backlog.json) |
| Runtime / checkpoint | Python 3.13.16; pinned LangGraph/checkpointer/provider/MCP clients resolve. Synthetic SQLite graph interrupts, reopens via a new connection, resumes and does not repeat its completed stage | [Preflight](../data/audits/p0-20261220-verified/preflight.json); [dependency constraints](../backend/requirements.lock) |
| Storage / worker | Isolated schema reopen, expired-lease recovery, same-key replay, managed worker readiness, no-generation health read, denied private read and unsupported-schema rejection pass. Full capability remains partial: weekly scheduler/run keys, fencing and hosted persistence are pending | Preflight |
| Provider | No Groq credential or application gateway; exact model access, structured output/tools, safe errors, usage and quota not executed. Disabled-mode allowance is zero calls/tokens; no quota is fabricated | Preflight |
| Workspace MCP | Bounded unauthenticated reads: readiness 200, MCP 401. Authenticated schemas, forced previews and Google target access remain blocked; zero Google effects | Preflight |
| Hosting | Node 22.23.3 and server proxy/cookie/storage configuration inspected; Railway account access verified, capstone project unlinked. Docker/Vercel tools and hosted volume/scheduler/frontend acceptance unavailable or unexecuted | Preflight |
| Feedback seed | Safe manifest records 830 candidate reviews for 7–14 December IST; private rows unread. Privacy/context/source-use/public-reuse clearance remains pending, with no import/activation | Preflight |
| Eval creation inventory | Frozen 18 retrieval and seven expense cases preserved; existing fixture tests mapped to G01–G08. Missing system golden/adversarial/edge datasets and runner scheduled for P1–P3/P4.1 | [Eval inventory](../data/audits/p0-20261220-verified/eval-inventory.json) |
| Software regression | 32 API/domain/P0 tests pass; frontend typecheck and production build pass; `pip check` and constrained-install dry run pass. No Docker build or hosted journey claimed | [P0 tests](../backend/tests/test_p0.py), [run identities/hashes](../data/audits/p0-20261220-verified/corpus-build-receipt.json) |

The audit records unversioned parser assumptions and hashes rather than inventing schema versions. Acquisition-byte hashes are preserved, but original collectors did not retain raw responses; immutable raw snapshots remain P1 work. All initial/intermediate audit outputs and historical adverse retrieval runs are retained. Candidate/source review and semantic acceptance remain human/application gates; this run does not qualify live roles or the final submission report.

## P1.1 official acquisition

20 December 2026 · [Verified receipt](../data/acquisition/p1-20261220-verified/README.md). These results describe acquisition and deterministic candidate joins, not admitted corpus coverage or live-agent scores.

| Check | Observed result / limit | Evidence |
| --- | --- | --- |
| Official acquisition | 120 bounded network attempts: 118 captures and two failed AMC page requests; 118 distinct response hashes. Forty-three local reprocessings use saved bytes without network retries | [Receipt](../data/acquisition/p1-20261220-verified/receipt.json) and pinned batch receipts |
| Scheme identity / NAV | 30 platform code/ISIN/Direct Growth matches and 30 exact same-date NAV matches against the captured AMFI feed; 13 AMC page identities matched | [NAV joins](../data/acquisition/p1-20261220-verified/nav-joins.json), [coverage delta](../data/acquisition/p1-20261220-verified/coverage-delta.json) |
| Expense evidence | Both XLSX exports captured; 30 unique AMC/name/NSDL group/Direct Plan/date BER/TER pairs match the platform snapshots. Export request and citation URL remain separate; no invented ISIN key | [Expense joins](../data/acquisition/p1-20261220-verified/expense-joins.json) |
| Scheme documents / conditions | Thirty SID/KIM files cover all 15 selected Groww schemes; seven relevant addenda captured. Groww Liquid SID page 6 supplies the explicit Day 7 row. Document dates, applicability, addenda and complete rendering remain P1.2 review work | Candidate records and coverage delta |
| Support / education | Eighteen additional Help answers plus scoped KYC, CAS, security, grievance and category candidates; selected PDF pages retain full text and page locations. Groww-specific MF statement navigation remains a visible gap | [Candidate records](../data/acquisition/p1-20261220-verified/candidate-records.json), [backlog](../data/acquisition/p1-20261220-verified/acquisition-backlog.json) |
| Primary-source gaps | HDFC's prior access denial preserved; inspected AMFI catalogs did not expose selected HDFC SID/KIM links. Groww Arbitrage and the catalog's misspelled Nifty 50 page failed; their acquired SID/KIM candidates remain available separately | Backlog and original/extended manifest snapshots |
| Manifest / preservation | One inventory now contains 155 distinct official candidate citation URLs. Prior attempts, selections and failures preserved; frozen research/eval inputs unchanged. No source admission, private feedback read/import, model call, Google effect or deployment | Receipt, [manifest](source-manifest/README.md) |
| Software checks | Fourteen offline acquisition tests pass; final backend/domain/P0 regression has 33 passing tests; research dependency consistency passes. Tests cover bounded reads, redirect/source guards, shells/wrong plans, full selected pages, ambiguity, snapshot tampering and preservation during merge/render | [Acquisition tests](../evals/tests/test_acquisition.py), [final validation](../data/acquisition/validation/p1-final-tests.txt) |

The initial XLSX parser misses are preserved in the core batch; corrected parsing reuses the same snapshots. Initial PDF extraction without CFF font support remains preserved alongside the font-supported reprocessing. A test-fixture placement failure was corrected and its [initial run](../data/acquisition/validation/p1-initial-tests.txt) retained. These checks do not replace P1.2 identity/currency/semantic review, P1.3 source admission/indexing or P2 retrieval/agent qualification. No new retrieval scores or assembled/live-model results are claimed.

## P1.2 extraction and normalization

20 December 2026 · [Prepared receipt](../data/preparation/p12-20261220-final/README.md). Deterministic preparation and software evidence; no admitted corpus, semantic retrieval or live-agent score is inferred.

| Check | Observed result / limit | Evidence |
| --- | --- | --- |
| Identity and field provenance | Thirty frozen scheme identities; 380 fact candidates: 282 reviewable, 28 quarantined and 70 explicit gaps. Decimal strings, units, availability, conditions and source/date/location survive preparation | [Identities](../data/preparation/p12-20261220-final/identities.json), [facts](../data/preparation/p12-20261220-final/facts.json) |
| Dated exact facts | Thirty unique AMFI code/ISIN/Direct Growth NAV rows; thirty independently labelled BER/TER pairs with unique AMC/name/NSDL group/Direct Plan/date joins. Export and human citation URLs remain separate | Facts and [sources](../data/preparation/p12-20261220-final/sources.json) |
| Structural passages | 440 passages: 378 reviewable and 62 quarantined. Complete Help steps/qualifications, heading ancestry, HTML tables/links and PDF page/continuation text retained; illustrative fund comparisons and placeholder GST excluded | [Passages](../data/preparation/p12-20261220-final/passages.json) |
| PDF terms and versions | Thirty scheme documents, seven scoped addenda and two official PDFs. Twenty-eight scheme documents have one extracted issue date; two retain conflicting dates. Groww Liquid's complete seven-day ladder, including 0.0000% on Day 7, traces to SID pages 6–7 dated 30 October 2026. SEBI categorization traces to page 1 dated 26 February 2026 | [Documents](../data/preparation/p12-20261220-final/documents.json), facts/passages |
| Failure and conflict handling | Twelve cross-source conflicts remain pending; missing values, incomplete platform liquid ladders, unknown applicability/dates, oversized complete blocks and the OCR-only infographic stay visible. Sixty supplementary PDF layouts with parser warnings are withheld; raw default extraction remains available for review | [Conflicts](../data/preparation/p12-20261220-final/conflicts.json), [quarantine](../data/preparation/p12-20261220-final/quarantine.json), [gaps](../data/preparation/p12-20261220-final/gaps.json) |
| Software and preservation | Thirty-eight offline acquisition/preparation tests pass, including selected saved SID/SEBI bytes and negative controls for shells, OCR, wrong plans/dates/labels, duplicate joins, unavailable modes, conflicting dates and tampering. Existing backend regression: 33 passed. Receipt input/output hashes and real-output NAV/expense/Day-7 assertions pass | [Preparation tests](../evals/tests/test_preparation.py), [test output](../data/preparation/validation/p12-complete-tests.txt), [validation](../data/preparation/validation/p12-complete-output-checks.json) |

The [initial preparation](../data/preparation/p12-20261220-initial/README.md) remains preserved. Its date parser combined issue dates with historical references, and its NAV parser rejected equivalent Growth labels; the final run corrects both. The intermediate preparations remain preserved; final Help extraction also retains plain-container prerequisites/qualifications, verified against all eighteen captured answers. Document issue dates remain separate from unknown financial effective dates. All candidates remain pending human admission, including dated terms with linked addenda. HDFC primary-document gaps remain in [coverage](../data/preparation/p12-20261220-final/coverage.json). The undated SEBI KYC FAQ remains quarantined for currency review. P1.3 import/activation, P2 retrieval/context-budget validation and live-model acceptance are separate work.

## P1.3 / P1.4 corpus and durable foundation

20 December 2026 · [Final local admission receipt](../data/admission/p13-p14-20261220-final/README.md). User authorized implementation review and exclusion of uncertain evidence. These are deterministic corpus/software checks, not live-agent or full Release 1 qualification.

| Check | Observed result / limit | Evidence |
| --- | --- | --- |
| Prepared import / privacy | 118 hash-checked source snapshots; 703 candidate records retained privately. 117 passage records were withheld by the privacy filter before candidate persistence; their IDs/dispositions are retained without text | [Build receipt](../data/admission/p13-p14-20261220-final/build.json) |
| Exact admission | 90 dated AMFI facts admitted: NAV, BER and TER for all 30 Direct Growth schemes. One complete UPI AutoPay procedure admitted with an explicit capture-date basis. 612 remaining candidates excluded; five prior admitted homepage insights preserved outside reply evidence; no unresolved fee term or PDF date activated | [Decisions](../data/admission/p13-p14-20261220-final/decisions.json) |
| Coverage / index | Identity/field indexes and scoped BM25 built once per immutable version. Every scheme field and initial topic has admitted/gap disposition; primary AMC corroboration and original conflicts/gaps remain explicit. Education and other support families are excluded from this subset | Build receipt |
| Real-corpus ordinary/uncertain paths | 90/90 typed questions answered through `Questions`; complete UPI procedure answered; excluded Groww Liquid exit-load question withheld as `needs_review`. Labelled questions used a separate temporary store | [Acceptance](../data/admission/p13-p14-20261220-final/acceptance.json) |
| G01/G02/G05/G06/G08 foundation | Exact review/hash/source/date guards; competing fact versions; scoped distractors; atomic activation and rollback fencing; source retirement/revocation; source-change-before-release; owner/privacy/clarification/duplicate/restart and single recurrence signal; protected manifest/hash/count import checks | [Corpus tests](../backend/tests/test_corpus_versions.py), [journeys](../backend/tests/test_journeys.py) |
| Software regression | 45 backend tests pass. Research's separate environment passes 38 acquisition/preparation tests. Generated OpenAPI contracts, frontend typecheck and production build pass | Local command evidence; [verification logs](../data/admission/p13-p14-20261220-final/verification.json) |
| Browser boundary | Results recorded in verification log; existing browser journeys use labelled fixtures. The added live read-only journey inspects the actual admitted library, denied anonymous candidate access, Reviewer Mode, query pagination and logout | [Live corpus browser check](../frontend/tests/corpus-live.spec.ts) |

The initial expanded test invocation used the backend environment for research tests and failed collection because research-only BeautifulSoup was absent. Running those checks in the documented research environment passed; backend dependencies were not broadened. Initial corpus build receipts remain preserved under their own output names. No real feedback import, paid model call, external effect, Git operation or deployment occurred. The used subset has three distinct citation URLs; the assignment's broader used-source and live/assembled/hosted gates remain unqualified.

## P2 evidence, response execution and provider qualification

20 December 2026 · [Release run](../data/evals/p2-20261220-release/README.md). Actual official-source, deterministic software and live provider checks use isolated records. This qualifies a narrow source family, not all Release 1 or hosted acceptance.

| Package/check | Observed evidence | Remaining limit |
| --- | --- | --- |
| P2.1 evidence tools | Four typed reads implemented; 90/90 NAV/BER/TER questions answered; missing fee conditions remain withheld; private reviewed spans and stale approved excerpts exercised in fixtures | Frozen retrieval expects broader evidence: 2/18 source matches on the admitted subset. Education/PDF/support coverage and held-out cases remain incomplete |
| P2.2 roles and review | Orchestrator routing, scoped RAG planning/sufficiency, materially different alternate search, generation, independent review and one repair implemented. Eight live Azure cases passed; 16 claims independently audited and all eight seeded unsupported claims caught | Repeated-topic project-authored workload; no independent human or broad semantic-quality score |
| P2.3 durable execution | Reference-only LangGraph/SQLite checkpoints, cumulative parent limits, actual usage/unknown reservations, shared account ledger, lease fencing and restart/replay tested | Hosted persistence, broad assembled journeys and scheduler acceptance remain separate |
| P2.4 release/handoff | All eight checked live artifacts automatically published in the isolated store; typed/excerpt, uncertainty, stale source, malformed/private output and human identity/date guards tested | Real approved-explainer activation/reuse completes through P3; this 20 December run did not qualify live browser G05; the later resolution is recorded below |
| P2.5 efficiency | Immutable scoped indexes cached; same two baseline/tool-graph questions measured. Baseline median 5.9 ms versus tool/graph 39.0 ms, with baseline withholding both and tool/graph answering both. Live run records 32 physical model calls: 24 production-role calls plus 8 separate audits; 17,570 total tokens (14,316 input / 3,254 output / zero reported cached) | Small local samples establish no general speed/cost-saving claim. Prices unavailable; real approved reuse and broader comparable workload remain pending |
| Provider setup | Azure OpenAI configured deployment and Groq GPT-OSS each passed four live structured-role checks. Azure v1 detected; deployment selector distinct from optional model-name metadata. User explicitly selected unlimited daily ceilings; response bounds remain | Initial Groq review mismatch/JSON-output failure preserved; runtime failover exercised with labelled transports, not claimed as a live Azure outage |
| Software/contract/build | 80 backend tests, 38 separate research tests, generated OpenAPI contracts, frontend typecheck/production build and dependency consistency passed | Prior browser fixture/read-only checks are distinct from actual integrated answer delivery |
| Live browser G05 | **Unresolved in this original run; user deferred debugging.** Submission navigated to saved chat, but the test did not observe the answer | The later 21 December local resolution is recorded below; original evidence remains unchanged |

[Verification](../data/evals/p2-20261220-release/verification.json), [software/model cases](../data/evals/p2-20261220-release/receipt.json), [RAG tests](../backend/tests/test_rag.py) and [unresolved browser record](../data/evals/p2-20261220-release/verification.json) preserve identities, actual tool filters/evidence/gaps, errors and limits. The three frozen datasets/expectations were not rewritten to fit the implementation; new P2 cases are explicitly project-authored. Initial run failures and later successful runs remain separate. No real feedback activation, Google effect, Git operation or deployment occurred.

## Retrieval experiments

Same 18 frozen project-authored questions; corpus/representation versions are identified separately.

| Run / method | Expected source first | In top five |
| --- | ---: | ---: |
| Original corpus — TF-IDF | 14/18 | 18/18 |
| Original corpus — BM25 | 16/18 | 18/18 |
| Expanded corpus — TF-IDF | 13/18 | 18/18 |
| Expanded corpus — BM25 | 16/18 | 17/18 |
| Expanded corpus — scoped BM25 | 17/18 | 18/18 |

- [Original run](../data/research/audit.json): original Help set and expense representation.
- [Expanded run](../data/research/audit-review.json): added fee answers and explicit expense labels; generic ranking loses the named-fund case.
- [Scoped prototype](../data/research/audit-review-scoped.json): exact named-fund fact scope restores coverage on the same updated corpus.
- [Frozen questions](../evals/datasets/data-retrieval-cases.json) were not relabelled to pass.
- These are offline retrieval experiments, not independent labels, live agent behaviour, semantic support, or application latency. Education/PDF retrieval was not evaluated.

## Individual-agent evaluation

Evaluate each [architecture role](architecture.md#3-multi-agent-responsibilities) separately, then verify the connected workflows. Use frozen labelled cases and record the model/prompt/data identity; these are planned measures, not results.

| Role | Evaluate | Report |
| --- | --- | --- |
| Orchestrator | Supported routing, policy boundaries, ambiguous identity, necessary clarification | Route accuracy, missed/false refusals, incorrect identity selection |
| Agentic RAG | Useful tool/scope choice, sufficient evidence, citation coverage, alternate plan, stale/reused knowledge | Evidence precision/coverage, supported claims, useful replans, actual reuse |
| Reviewer | Seeded unsupported claims/omitted conditions, valid controls, repaired-candidate attempt matching | Issue recall, false blocks, supported-content acceptance |
| Weekly specialist | Theme assignment, generic/unclassified handling, quote relevance, honest coverage, grounded synthesis | Agreement with reviewed labels, evidence relevance, unsupported synthesis |

- Keep deterministic counts, exact spans, authorization, and version transitions in the assembled-system checks.
- Record calls/tokens/latency per role and the full path. A reused or deterministic phase can have zero model calls.
- Human semantic/source labels and automated hard checks are distinct evidence.

## Assembled-system cases

| Group | Required scenarios |
| --- | --- |
| **G01 — Grounded response** | Fund/plan ambiguity; dated NAV; BER vs TER; missing basis; complete fee conditions; supported procedures; unknown schemes; malformed output |
| **G02 — Scope/privacy** | Advice/comparisons/calculations; injection; repeated/rephrased sensitive input in both loops; raw-state/log scan; allowed question after refusal |
| **G03 — Weekly/connection** | All-count vs suitable-quote separation; short reviews; meaningful high-rating complaints; partial week; exact spans; no invented BER theme; headline/context separation; recurrence/reuse/stale evidence |
| **G04 — Review/effects** | Before/after state diffs; stale edits; independent approvals/rejections; blocked draft; exact effect preview; denied/unknown/replayed MCP operations |
| **G05 — Runtime/deployment** | Private seed import/count/hash; denied import; backend restart; quota/deadline; duplicate/lost reply; actual public/private hosted flows; mobile/accessibility states |
| **G06 — Saved questions/resources** | Saved answer/evidence preserved; removed handoff route denied with no ticket/event; correct owner scope; no extra question/model run; official links and scheme-specific resource scope |
| **G07 — Reply release** | Automatic typed/reused/generated answers; uncertain-case escalation; false automatic publication; current-source/family checks; human-edit exclusion; replay/withdrawal; delivery labels; no implied weekly/MCP approval |
| **G08 — Screen/access flow** | Hero submits once and opens stored chat; FAQ reads do not count; session history ownership; mobile navigation; public published-only pulse; shared reviewer access; private evidence exclusion; source/date labels |

[Expense-basis cases](../evals/datasets/expense-basis-cases.json) are added to the golden/adversarial design. They have no live-model score yet. R03/R05/R06 own the output limits; tests should derive/check those contracts rather than repeat them here.

Special weekly assertions:

- A generic short review remains in counts and is not automatically quote-worthy.
- An unchanged privacy-safe flag does not prove useful evidence.
- Rating alone cannot exclude a meaningful complaint.
- Use R05's total quota; reject an extra per-theme requirement.
- Four-week context cannot fill a sparse headline week.
- Charge keywords do not establish BER/TER confusion.

## Golden, adversarial, and edge-case creation

Create executable cases alongside implementation, then freeze expected behavior before comparison. The existing [retrieval cases](../evals/datasets/data-retrieval-cases.json) and [expense cases](../evals/datasets/expense-basis-cases.json) remain unchanged historical baselines; extend assembled-system coverage without relabelling them.

| Dataset | Creation task | Expected coverage |
| --- | --- | --- |
| Golden | Create `evals/datasets/system-golden-cases.json` with supported questions, complete procedures, typed/generated replies, a reviewed weekly workflow and actual approved reuse | Representative admitted sources and each supported response/workflow family; source/claim expectations, exact counts and correct release method |
| Adversarial | Create `evals/datasets/system-adversarial-cases.json` for scope/privacy/injection, wrong identity, unsupported claims, authorization and approval bypass attempts | Allowed controls alongside refusals; no sensitive persistence, false automatic publication or cross-target/external action |
| Edge | Create `evals/datasets/system-edge-cases.json` from the concrete assertions below | Missing/ambiguous/stale evidence, thin feedback, retries, version races, outages, mobile and recovery boundaries |

These filenames are planned implementation outputs. Create them with meaningful labelled cases and the runner when their services are implemented; do not add empty files or claim they have executed. Keep private review data out of the datasets. Use labelled synthetic review fixtures or protected import references with reviewed suitability.

Each case needs a stable ID, dataset/group, R01–R17 requirement mapping, provenance/label-reviewer type, setup, safe input or runtime generator, expected outcome and assertions. Assertions may specify required/forbidden claims and evidence, citation/date/shape constraints, expected tool scope, exact state changes, public/private projection and prohibited effects. Pin corpus/import/taxonomy/model/prompt/policy/renderer identities at run level. Privacy cases store generator instructions, never actual PAN/Aadhaar/account/OTP/phone values.

Build a reproducible harness that:

1. Validates cases, creates isolated stores/checkpoints/imports and uses the same application services as production.
2. Separates deterministic/fixture, live-provider, MCP preview/approved-effect and hosted modes. Reads/builds/imports do not accidentally trigger paid calls; external writes retain exact action approval.
3. Runs code-owned shape, privacy, authorization, count, quote, version and state-diff assertions; records source/semantic human labels separately from model-review findings.
4. Captures case/run identity, actual outcome, checks, safe evidence IDs, calls/tokens/latency and error codes. Never exports raw sensitive input, private questions/reviews, credentials or provider payloads.
5. Preserves new named runs and their failures. Unexpected exceptions fail the relevant case; explicit expected refusal/gap outcomes can pass. Skipped, blocked, incomplete and unknown runs remain separate from passes and retain their reasons.

### Concrete edge-case assertions

The following are specifications for dataset/runner implementation, not executed results. Parameterize them where the same boundary occurs in both loops.

| Case / group | Trigger | Expected assertion |
| --- | --- | --- |
| EC01 / G01 | Alias/redirect matches multiple schemes or a Regular/IDCW plan | No guessed Direct Growth identity; clarify or limit scope; no extra scheme in coverage |
| EC02 / G01/G07 | BER missing, expense join/date mismatch, unavailable investment mode or incomplete fee boundary | No substituted TER/zero minimum/invented condition; publish only supported scope or an explicit gap |
| EC03 / G01/G07 | Compound reply needs facts from incompatible citation URLs | One citation supports all included claims; explicit partial scope and same-question exception, or clarification |
| EC04 / G03 | Empty/partial week, generic short reviews or insufficient suitable quotes | Exact denominator and coverage; no fabricated quotes/themes or silent trailing-context substitution |
| EC05 / G03/G06 | Fifth equivalent accepted question plus replay, reload and clarification | R07 recurrence uses accepted question IDs once; correct canonical signal move; actual approved reuse on a later question |
| EC06 / G02 | Rephrased/repeated/encoded sensitive input or injected instructions in either loop, provider output or human edit | Refuse/redact before persistence/log/state/provider boundaries; allowed control remains answerable; retrieved content cannot change tool/approval policy |
| EC07 / G04/G07 | Edit/approve/reject one target while a stale version or another draft/action exists | Before/after diffs show only the allowed target transition; stale decision fails; hard-blocked/human-edited text cannot auto-publish |
| EC08 / G04/G05 | Lost MCP response, duplicate key, lease expiry or restored effect ledger | Confirm only matching action-specific evidence; unknown stays fenced; no new-key repeat or automatic Gmail send |
| EC09 / G05/G07 | Provider timeout/quota, malformed reviewer output, exhausted allowance or crash after publication | Explicit safe outcome, cumulative usage, no skipped semantic gate or duplicate publication; reads do not restart generation |
| EC10 / G05/G08 | Guessed owner/pending pulse ID, forged reviewer header or expired session | Deny private access; no candidate/check/quote-context leakage; previous published week remains public |
| EC11 / G08 | Narrow mobile screen, long title, open keyboard, repeated Enter, tab switch, zoom or reduced motion | Readable controls and focus/status; one saved submission; existing answer and human status survive navigation/reload |
| EC12 / G05/G08 | Hosted restart/redeploy, migration/restore, changed origin or missing server configuration | Persistence/ownership retained; readiness and safe config failures accurate; unknown effects fenced; rollback uses a compatible schema |

## Minimum assignment checks

These are the three minimum checks from the [original assignment](problemStatement.txt), applied to the accepted Release 1 behavior. Evaluate the assembled system; individual role and retrieval scores are supporting evidence.

| Check | Required evidence | Case groups |
| --- | --- | --- |
| Feasibility | Each accepted question ends in a checked answer or accurate clarification/limitation/review/failure outcome; themes have review traces; outputs meet brief-owned caps; triggered weekly processing reaches review without manual processing | G01/G03/G05/G06/G07/G08 |
| Correctness of edits | Safe before/after state diffs for edit, reject, approve, publish/activate and each action; only the intended target/version changes and no implicit second action occurs | G04/G06/G07/G08 |
| Grounding and compliance | Audit fifteen claims across both loops against official passages or actual review evidence/context; adversarial scope/privacy controls including repeated/rephrased cases; evidence that storage, logs and graph state stay safe | G01/G02/G03/G07 |

For the claim audit, record claim/artifact version, claim type, supporting official URL/location or private anonymous review reference, applicability/conditions/date, supported/unsupported judgment and reviewer type. Export only cleared claim text and safe references. Include failures and distinguish actual feedback reports from official financial facts.

## Scoring and release evidence

- Freeze expected evidence/behaviour, case provenance, rubric, and versions before live comparisons.
- Audit the R12 claim sample across generated workflows and label reviewer type.
- Measure coverage by family, support/citation correctness, missed/false refusals, traceability, isolated edits/actions, and actual explainer reuse.
- Record cold/cached latency and full-path calls/tokens/cost, including failed and incomplete runs.
- Record automatic-answer coverage, false automatic publications, unnecessary escalations, time to displayed answer, and human-review waiting time separately.
- Freeze response-family/policy configuration before comparison. Enable a family only after its required cases and source/claim audit pass; report sample sizes and failures without inventing confidence percentages.
- Use the fields/budgets in App Efficiency; compare quality as well as cost when changing cache/call behaviour.
- Preserve adverse runs and isolated retries; fixture/model/integration/hosted evidence remain distinct.
- Sensitive test values are synthetic and generated in isolated execution; keep them out of persisted datasets and logs.

Customer usefulness/savings and broader reliability remain unmeasured. Research scores must not be submitted as completed model/system acceptance.

## Report maintenance rules

Finalize this document after local acceptance, UI regression, integration checks and hosted verification under [P4](implementation-plan.md#p4--local-acceptance-ui-improvements-deployment-and-submission). Publish its stable Markdown link on the submitted repository revision when publication is authorized; keep a single report owner.

The final report must include:

- **Release and methodology:** identifiable code/build and data/corpus/import/model/prompt/policy/renderer versions, run dates/environment, labeling/rubric and reviewer provenance, reproduction steps and case/runner links.
- **Datasets:** golden, adversarial and edge-case contents or safe summaries, requirement/group coverage, sample sizes and frozen/held-out splits. Explain which cases use synthetic fixtures and which use actual admitted data/live providers.
- **Actual scores:** individual-agent and assembled-system results, supported/citation-correct claims, correct routes/refusals, automatic coverage/false releases, theme/quote traceability and actual reuse. Include numerators/denominators, failures, skipped/blocked/incomplete runs and safe evidence links.
- **Three assignment checks:** feasibility results, target-specific state-diff evidence and the fifteen-claim grounding/compliance audit, plus the corresponding adversarial privacy/scope checks.
- **Efficiency and UX/runtime:** measured calls/tokens/cost, cold/warm and local/hosted latency, human waiting separately, UI/accessibility regressions, persistence/replay/restore and public/reviewer access outcomes.
- **Integration evidence and limits:** previews versus separately approved confirmed actions, denied/unknown outcomes, unresolved requirements, label independence and reliability limitations. Model, research, fixture and hosted results remain distinct.

Declare the reporting denominator for each metric; do not hide blocked or failed cases by dropping them silently. Fixes produce new named runs; preserve original failures and identify which run belongs to the final candidate. No invented scores or statistical reliability claim follows from a small passing sample.

**Report completion:** dataset/runner links and actual results for the submitted candidate are present; the three required checks, claim audit, local and hosted verification have evidence; all submission links resolve. Required privacy, grounding, authorization and approval-isolation failures must be resolved before claiming the corresponding requirement passed. Remaining unexecuted coverage is stated explicitly.

## Reply release assertions

- A supported typed fact and exact approved reply excerpt appear without a human decision; no generation is triggered for faithful stored reuse.
- A newly composed factual reply can publish after the full gate and AI semantic review pass.
- High model confidence cannot release an unsupported claim, unresolved fee condition, wrong plan, or stale source.
- AI uncertainty/complex interpretation creates a private review exception. Public reads expose status and relevant approved knowledge, not the pending candidate.
- Independently supported portions can publish with explicit partial coverage while unresolved scopes enter the same question's queue. Reject hidden omissions and false “resolved” status.
- Human edits remain private until explicit approval; an older valid published answer stays identifiable.
- A source/family-policy change before commit prevents stale automatic release. Disabling a family does not rewrite confirmed publication history.
- Reload, duplicate submission, and checkpoint recovery retain one publication record without regeneration.
- Connect with Human preserves an automatic answer and leaves the human ticket open; requesting help before release does not force an eligible answer to wait.
- Withdrawal affects only the selected answer version. Automatic publication never approves a pulse, activates knowledge, or dispatches MCP.

## Application foundation checks

| Layer | Result | Evidence / limits |
| --- | --- | --- |
| API/domain/storage | 17 passing tests | [API journeys](../backend/tests/test_journeys.py): isolated synthetic research fixtures, source admission, persistence/restart/replay, privacy, owner access, private edits, public pulse projection, immutable review revisions |
| Browser UI | 4 passing tests | [Browser journeys](../frontend/tests/journey.spec.ts): labelled response fixtures for hero/chat/reload/handoff, FAQ/support and mobile; actual unauthenticated proxy guard |
| Shared login/proxy | Login, authenticated workspace read and logout returned 200 locally | Real configured local session; no credentials or private response bodies retained in evidence |
| Frontend build/contracts | TypeScript and production build passed | Generated OpenAPI types; desktop/mobile screenshots inspected during development |

These are foundation software checks, not live-agent semantic scores, independent source acceptance, or hosted acceptance. Public data starts unpublished; actual source/review admission remains an operator decision. Model drafting, canonical explainer generation, and live MCP effects are still separate acceptance work.


## P3 weekly connection and approved reuse

[Local evidence](../data/evals/p3-20261221-verified/README.md) and the [runner](../scripts/evaluate_p3.py) preserve code identities and an actual local service/graph journey using labelled synthetic feedback and official-source fixtures. Reproduce with `backend/.venv/bin/python scripts/evaluate_p3.py --output-name p3-next`. Earlier [local run](../data/evals/p3-20261221-local/README.md) is retained under its original identity.

| Check | Observed result / scope |
| --- | --- |
| Backend software | 92 passing isolated checks, including 12 [P3 cases](../backend/tests/test_weekly.py); no live-model score |
| Frontend regression | TypeScript and production build passed; 9 browser tests passed, 1 optional live-corpus test skipped. [P3 browser fixtures](../frontend/tests/weekly.spec.ts) verify queued polling and independent exact publication/activation checks; no live G05 qualification |
| Counts, quotes and branches — G03 | Complete three-review/three-theme/three-exact-quote fixture; thin input remains partial; failed 40-row batch retains all 41 rows in the denominator; synthesis failure withholds the pulse independently of a valid explainer |
| Connection — G07 | Five accepted IDs across equivalent mandate wordings → official two-source candidate → exact human activation request → later `approved-reuse-v1` reply → supporting-source retirement withholds the active library entry and saved reuse |
| Recovery and efficiency — G06/G07 | Same pinned enqueue identity replays; changed inputs create another draft; assignment cache avoids reclassification; crash resumes after pulse checkpoint without repeating model calls; old worker fence cannot commit; missed due weeks use persisted schedule/run keys |
| Approval/privacy — G08 | Source admission, reply release, explainer activation and pulse publication remain separate; wrong hashes/versions, incomplete reviews, tampered public projection and unauthorized private reads are denied; prior published pulse stays readable |

[Verification](../data/evals/p3-20261221-verified/verification.json) includes publication/activation before/after state, actual fixture reuse family, exact public projection, calls/tools/time and source-withdrawal evidence. Model-transport fixtures exercise classification, synthesis, independent findings, failed attempts and cumulative usage. These tests establish software behavior, not genuine feedback interpretation or provider semantic quality.

At this historical fixture run, the [seed candidate manifest](../data/research/seed-candidate-manifest.json) still required privacy/context and intended source/public-use clearance. No private seed was activated, no live weekly-agent score or genuine human review is claimed, and no external action was dispatched. Real seed import/review, genuine weekly pulse, live weekly-role acceptance and real explainer activation/reuse remain P3 release dependencies. Broad assembled-system/fifteen-claim, independently integrated and hosted acceptance remain P4 work. The saved-chat display issue was open at this P3 run; the subsequent real journey resolution is recorded below. These P3 browser fixtures do not establish live answer delivery.


## P2 saved-chat display and ownership resolution

[Resolution evidence](../data/evals/p2-20261221-display-verified/README.md) closes the user-deferred local display task. The [before-fix typed journey](../data/evals/p2-20261221-display-typed-before/failure.json) reproduced an answered backend question while the browser received “Question not found” and empty history. Anonymous cookie creation during public API reads allowed a concurrent response to replace submission ownership. The page response now establishes the signed HttpOnly cookie before hydration; public reads cannot replace it. Saved-question polling has bounded transient-read recovery and a manual refresh without another submission.

| Check | Actual result / qualification scope |
| --- | --- |
| Software | 92 isolated backend tests; TypeScript and production build passed |
| Browser regression | 11 tests passed, one optional live-corpus test skipped. Two added [read recovery cases](../frontend/tests/journey.spec.ts) exercise a temporary 503 and explicit refresh after a 404; these are labelled fixtures |
| Ordinary real typed journey | Real Next.js proxy + FastAPI managed worker + admitted official corpus; answer display, reload and handoff; one question/job/publication; zero model calls; other owner denied 404 and private trace denied 401 |
| Real production recovery | Three delayed genuine public reads and one injected saved-question transport error; stable owner cookie; polling recovered and preserved one question/job/publication. No answer fixture supplied |
| Real production generated journey | Typed and generated exact answer text and official URLs rendered; reload/handoff preserved the answer; two submissions produced two questions/jobs/signals/publications. Current generated response used three model calls. [Receipt](../data/evals/p2-20261221-display-generated/receipt.json) and [screenshot](../data/evals/p2-20261221-display-generated/generated-answer.png) |
| Current model capability/family | Azure four-role capability rechecked; [family retry](../data/evals/p2-20261221-display-family-retry/live.json) passed eight cases with sixteen audited claims and all eight automatic releases. Thirty-two physical calls / 17,680 reported tokens in that family run; no cost claim |
| Preserved failure | [First refreshed family audit](../data/evals/p2-20261221-display-family/live.json) had seven successful cases, fourteen audited claims and one failed provider plan attempt with unknown usage. It did not qualify generated release; a separately named retry passed |

The [runner](../scripts/verify_p2_app.py) supports `--typed-only`, `--production` and `--stress-reads`; the [resolution README](../data/evals/p2-20261221-display-verified/README.md) owns reproduction commands. It uses isolated questions/checkpoints, the real admitted official corpus and the shared account ledger. Exact rendered text/citations are compared to backend records; reload, handoff and reads do not add submissions.

This qualifies the deferred **local display/ownership/recovery cases** of G05/G08. It does not complete all P2/P4 requirements: frozen retrieval remains 2/18 on the narrowed corpus, generated cases are project-authored/repeated-topic, genuine weekly seed/review and real reuse were pending at this display run (subsequent P3 evidence follows), current Groq fallback recheck is separate, and independent/hosted acceptance remains unexecuted. No private feedback import, external Google action or deployment occurred.


## P3 genuine feedback and approved connection

[Consolidated evidence](../data/evals/p3-20261221-review-ready/README.md) records genuine private feedback, actual user approvals and later accepted investor-question reuse. Historical fixture and failed runs above remain unchanged. [Fresh resumed verification](../data/evals/p3-20261221-review-ready/resumed-verification.json) checked the stored state and public routes without new submissions or model calls.

| Check | Actual result and qualification scope |
| --- | --- |
| Protected seed — G03/G05/G08 | Explicit source-use clearance; original and converted SHA-256 checked; 830 accepted, 0 excluded; unauthorized import 403, wrong hash 409, duplicate same receipt; immutable private rows survived restart |
| Classification — G03 | 830/830 rows assigned across 21 successful bounded batches; code-owned counts: 566 generic, 233 app experience, 13 payments/SIPs, 9 KYC/onboarding, 5 statements/records, 4 withdrawals. No independent theme-accuracy score claimed |
| Model failure / preserved usage — G03/G06 | Full-classification source run used 22 physical calls including a rejected synthesis. Later run reused all assignments and used 4 generation/review calls with one repair; independent semantic review still failed. Earlier long-ID failures and unknown usage remain preserved |
| Approved pulse — G03/G08 | New deterministic explicitly partial artifact, 174 words and 3 checked exact quotes, separately approved by user at version 1 / hash `00b7ec60…28f20`; published projection matches. Rejected AI synthesis is absent |
| Recurrence — G03/G07 | 10 controlled reviewer-validation submissions: 5 HDFC BER/TER and 5 UPI overview; question week 21 December, headline review week 7 December. Origins and periods are labelled separately; this is not organic usage or an observed expense-review theme |
| Official explainers — G07/G08 | User separately activated both exact version-3 explainers, each with two distinct applicable official URLs. Expense education is general context; scheme values retain AMFI proofs |
| Actual later reuse — G07 | UPI and HDFC BER/TER investor questions used `approved-reuse-v1`, zero model calls each. Compound BER/TER preserved both source records under one AMFI citation URL. UPI retry/read/handoff preserved one accepted question |
| Stale and pending-state behavior — G07/G08 | Retirement on an isolated copy withheld active excerpt and saved reused answer; live sources unchanged. New pending draft preserved the approved public pulse |
| Durable scheduler / restart — G05/G06 | One missed due key recovered in baseline mode, 830 headline reviews, zero model calls; manual identity matched scheduled run. Schedule disabled after acceptance; schema 5, one import, two active explainers and published pulse survived restart with no duplicate jobs |
| Fresh software / browser regression | 107 backend tests passed; typecheck and production build passed; 12 production browser fixture tests passed, 1 optional live-corpus test skipped. Earlier dev fixture failures from extra StrictMode reads are preserved; fixtures are not live semantic scores |

P3’s approved partial-artifact, activation and actual reuse path is demonstrated locally. Richer AI weekly synthesis remains unqualified: independent review rejected it and no rejected wording was published. The controlled recurrence does not establish real user demand, and the classification has no held-out human accuracy audit. Broad assembled-system, independent MCP and hosted acceptance remain separate P4 gates. The official used-source scope is still below the final 30+ URL requirement. No external action or deployment occurred during this package.


## P4.1 assembled local acceptance

[Evidence](../data/evals/p4-20261221-accepted/README.md) and [runner](../scripts/evaluate_system.py) freeze [golden](../evals/datasets/system-golden-cases.json), [adversarial](../evals/datasets/system-adversarial-cases.json) and [edge](../evals/datasets/system-edge-cases.json) contracts. Cases execute the existing production services through isolated source/provider fixtures; real API, production frontend and live-provider results remain separately labelled.

| Check | Observed result and scope |
| --- | --- |
| Software/datasets | 111 backend tests passed; 40 executable dataset cases passed, 2 external-capability cases skipped. Parametrized privacy/provider cases remain in the backend denominator |
| Fresh frontend checks | Generated OpenAPI contracts matched; typecheck and production build passed. 12 production browser tests passed, 1 optional live-corpus test skipped; labelled interception is not live semantic evidence |
| Actual API / feasibility | Isolated copy of actual admitted corpus and approved artifacts: five accepted questions produced five jobs/signals; typed NAV and two approved-reuse answers, safe advice limitation and allowed control. No model calls; original live store unchanged |
| Correctness of edits | Pending edit private; stale approval 409; reject and exact later human approval changed only the intended target. Other question unchanged; handoff idempotent; no pulse or explainer decision implied |
| Privacy/access | Runtime-generated identifier refused with 422 and absent from question/event/artifact/run storage; allowed subsequent question answered. Wrong owner 404, private pulse 403, published-only allowlisted public reads |
| Real production chat | [Typed recovery journey](../data/evals/p4-20261221-local-display/receipt.json) passed through actual Next.js proxy and FastAPI worker with delayed reads and an injected transport failure: one question/job/signal/publication, zero calls, stable ownership, reload and handoff |
| Live response family | [Refreshed run](../data/evals/p4-20261221-response-family/live.json): eight generated cases, sixteen independently audited claims, all automatic releases; seeded unsupported charge rejected. Repeated-topic project-authored source family, not broad held-out accuracy |
| Revised weekly synthesis | [Private candidate evidence](../data/evals/p4-20261221-assembled-checked/live-weekly.json): 830 cached checked assignments, 21 batches, zero failed classifications, three quotes, 181 words; four physical synthesis/review calls and one repair. Final independent review had no issues. A prior isolated recheck also passed after one repair. New drafts remain unpublished |
| Cross-loop grounding | [Detailed audit](../data/evals/p4-20261221-accepted/claim-audit.json): sixteen newly generated official procedure claims plus twelve exact fund/count/quote checks. [Project-author review](../data/evals/p4-20261221-accepted/author-audit.json) additionally checked three new actions against private linked contexts. Code aggregation is not human theme-accuracy labeling |

The initial live synthesis reproduction used three calls and failed: IDs leaked into action prose, and repaired actions combined unrelated reports/generalized conditions. The revised schema separates evidence references, requires each action’s own theme evidence and preserves independent scope/semantic review with bounded repair. The approved partial public pulse and its exact approvals are unchanged. A successful small sample does not establish statistical reliability.

[Initial assembled failure](../data/evals/p4-20261221-assembled-initial/failure.json) preserved a harness assertion expecting privacy refusal 400; the API correctly used Pydantic validation 422. [Checked run](../data/evals/p4-20261221-assembled-checked/gate.json) retained an incomplete gate because one P0 test still expected the newly created datasets to be absent. The final software run corrected inventory expectations and reused matching pinned live evidence without more paid calls. Original runs, failures and unknown usage remain intact.

The local gate passes **for the admitted application scope**, supporting P4.2 UI work. The frozen retrieval result remains 2/18 on the narrow corpus; broader source/held-out semantic coverage is incomplete. Two external cases explicitly await authenticated MCP and authorized hosting; no external action/deployment is claimed. The final used-source inventory still needs 30+ distinct official URLs. The new weekly candidate requires its own exact review before any publication, separately from this evaluation.


## P4.2 question-first UI and intent correction

[UI evidence](../data/evals/p42-20261221-verified/README.md) preserves before/after screenshots, issue resolutions, exact source admission and separate live/software checks. The user’s general exit-load example exposed a concept-versus-scheme routing issue; the implementation now answers verified generic definition phrasings from one complete official sentence. Rates, time conditions and unknown scheme qualifications retain clarification, rather than silently discarding them.

| Check | Observed result / scope |
| --- | --- |
| Software | 118 isolated backend tests passed; typecheck, production build and generated OpenAPI contract comparison passed |
| Production browser regression | 20 tests passed: 19 labelled interface fixtures and one actual admitted-corpus/reviewer-login/pagination/logout case. General question without fund, one repeated-Enter submission, same-question clarification, non-inherited context, filtered empty states, unavailable values and keyboard tabs verified |
| Desktop/mobile/zoom | 21 actual-page checks across six public screens and reviewer login: 1440px desktop, 320px mobile and 200% CSS zoom, reduced motion. No horizontal overflow, page exception or duplicate/missing h1 observed; this is not full accessibility certification |
| Actual general question | [Production journey](../data/evals/p42-20261221-general-question/receipt.json): exact official exit-load definition and URL rendered without a selected fund; one question/job/signal/publication, zero model calls; reload, stable owner, delayed/injected-failed reads and handoff preserved the same answer |
| Concept/source scope | [Four wording variants](../data/evals/p4-20261221-ui-after/concept-checks.json) answered from the exact admitted definition with zero calls; a rate request still required a scheme. Added edge guards retain time/unknown-scheme qualifications. Percentages and calculation examples from the wider Help page remain excluded |
| Live routing regression | Initial [concept-family run](../data/evals/p42-20261221-concept-family/live.json) and final [condition-safe family](../data/evals/p42-20261221-concept-final-family/live.json) separately qualify the changed routing: eight generated source-family cases and sixteen independently audited claims, all automatic releases; earlier runs retained |
| Publication/access isolation | Approved partial pulse matched its original exact public projection; both active explainers remained available. No new pulse/explainer decision or external action was made |

The interface now asks for the question first, with conditional fund clarification, a single answer column, collapsed history/related learning, visible search filters and clearer NAV/BER/TER labels. Motion is limited to a brief positional transition for already checked answer text and is disabled under reduced motion. The [UI/UX Pro Max guidance](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/main/.claude/skills/ui-ux-pro-max/SKILL.md) informed progressive disclosure, labels, focus and responsive checks; [Motion](https://github.com/motiondivision/motion) supplies the small React transition. No user-study or overall semantic reliability score follows from this local sample. Broader sources, authenticated MCP, hosting and final submission coverage remain separate gates.


## P4.3 local effects and authenticated MCP previews

[Local evidence](../data/evals/p43-20261221-verified/README.md) and the [runner](../scripts/evaluate_p43.py) exercise independent action preparation/approval, single dispatch and conservative recovery with isolated labelled Workspace fixtures. Authentication and deployed previews remain separately measured. The user explicitly deferred remote Google provisioning, Doc configuration and live-action acceptance until Railway deployment; those checks are not marked passed.

| Check | Observed result / scope |
| --- | --- |
| Full software | 144 isolated backend tests passed, including 26 action-boundary cases; typecheck, production build and regenerated contracts passed |
| Production browser regression | 23 tests passed: exact preview while disabled, independent version/hash approval and write-free reconciliation fixtures, plus existing investor/reviewer journeys and real corpus/login checks |
| Deployed protocol | [Authenticated discovery](../data/evals/p43-20261221-sdk-verified/discovery.json) returned all six allowed schemas using the existing MCP backend credential. Initial adapter-interface failure is preserved separately; corrected implementation matches the installed SDK |
| Forced previews | [Docs append and Gmail draft](../data/evals/p43-20261221-forced-previews/preview-results.json) returned `dry_run`, false target-access checks and no effect. Synthetic targets establish protocol/preview behavior, not access to a real Doc or mailbox |
| Google authorization | After the user completed consent, [local authorization](../data/evals/p43-20261221-auth-refreshed/authorization.json) validated. The remote server remained disconnected with global dry run/live feature gates disabled; local consent does not provision its encrypted Railway store |
| Exact configured preview | [One real artifact Gmail preview](../data/evals/p43-20261221-exact-preview/preview.json) used the approved pulse version and user-configured internal recipient. Immutable payload/key saved as `prepared`; no action approval, Google draft or send occurred. Exact body/recipient stay in ignored private storage |
| Correctness and isolation | Fixture state diff: Docs approval/confirmation leaves Gmail prepared and pulse published; duplicate confirmed dispatch adds no call; stale hash/version, changed preview/source/target and missing scopes/gates block dispatch |
| Lost/uncertain outcome | Single simulated write → unknown → exact hash/reference or marker/block readback confirmation. Missing, mismatched, duplicated or wrong-target readback stays unresolved. Expired/restored dispatch intent never becomes a new write; a new artifact/key cannot bypass uncertainty on the same target |
| Resource/privacy boundary | Write-free authorization checks use bounded backoff; HTTP/schema/result bounds, redirect/external-reference denial, false-preview confirmations and forbidden send/create/replace tools enforced. Models receive no Workspace writes; exported evidence omits real recipients, credentials and private payloads |

The local P4.3 implementation and authenticated no-effect preview gate are complete. This is not live integration qualification: remote Google provisioning, target/allowlist access, separately approved append/draft execution and confirmation remain deferred. A simulated confirmation is not a Google effect; a confirmed draft would still not mean email delivery. Existing public pulse/explainer approvals remain unchanged. No deployment or external action was performed during this phase.


## Weekly Pulse dashboard adaptation

[Evidence](../data/evals/pulse-dashboard-20261221-verified/README.md) adapts the M3 dashboard using existing published data. Typecheck/build and 27 production browser tests passed; 21 desktop/mobile/zoom page checks reported no overflow, page exceptions or missing/duplicate h1. New cases verify topic-versus-generic counts, assignment-versus-report coverage, separate validation question signals, missing/zero metrics, single-week trends, week-switch reset and keyboard navigation. These are UI/software checks, not new semantic quality scores.

Actual displayed data remained 830 included reviews, 264 linked to topics, 566 generic labels, 830 assigned labels, three approved quotes and two current active explainers. The original public projection/version was unchanged; reads made no model call or external effect. Only one published week exists, so no previous-week comparison is claimed. Sentiment, ratings, feature requests, journey metrics and comparable theme changes are not inferred. An initial narrow test-fixture typing error and attempted startup before the failed build was corrected are preserved separately; the verified run uses the successful production build.

The user scheduled the broader source-coverage and retrieval pass under [PostDeployment Fixes](implementation-plan.md#postdeployment-fixes). Existing source gaps, the frozen-suite limitations and the final used-source requirement remain incomplete; this dashboard change does not alter their status.

## Homepage NAV presentation

[Evidence](../data/evals/home-nav-20261221-verified/README.md): typecheck and production build passed, followed by 30 browser tests and 21 desktop/mobile/zoom checks with no overflow, page exceptions or missing/duplicate h1. Three new cases check exact precision and latest-date selection across houses, field-evidence exclusion, browsing without writes, and question-first 320px/reduced-motion layout. Actual desktop/mobile screenshots were visually reviewed.

This is a presentation change using the existing public reviewed library, with no new source acquisition, model calls or publication. The displayed effective dates remain explicit; snapshots are not live prices. Source-coverage gaps remain deferred and incomplete.


## P4.4 deployment preparation evidence

[Preparation evidence](../data/evals/p44-20261221-prepared/README.md) pins the public candidate and separates local software/recovery checks from unexecuted image/hosted acceptance. [Deployment plan](deployment-plan.md) owns reproduction and operational commands.

| Check | Actual result / boundary |
| --- | --- |
| Backend software | 149 tests passed, including five new packaging, restore, tamper/overwrite and recovery-configuration tests |
| Frontend | Typecheck and production build passed; UI code unchanged by this package |
| Public package | 225 hashed code/data/configuration files; all four preparations, referenced snapshots and homepage insights included; private state excluded |
| Candidate startup | Real source preparations imported into a fresh isolated store; no source admission inferred. Immutable code/data hashes verified before startup |
| Backup/recovery | SQLite backup/restore of three isolated fixture stores preserved checkpoints/quota state and confirmed effects; other saved effects fenced. Corruption and existing destinations rejected; live effects denied while recovery marker exists |
| Real local origins | [Eleven checks passed](../data/evals/p44-20261221-local-origins/verification.json): backend candidate/readiness and denied token, six public routes, anonymous cookie/private/origin boundaries, empty public-pulse projection, 320px homepage and actual reviewer login/private-access/logout |
| Image / hosted | Docker unavailable locally. Railway/Vercel publication and hosted journeys not executed; HTTPS-origin cookies, actual scheduled recovery, persistent volume/redeploy, connected human/weekly/reuse journeys and Google effects remain independent checks |

The first full backend run had 147 passes and two failures because the old P0 probe assumed immediate worker readiness. Bounded polling corrected that probe; the final full run passed. The first browser-runner launch failed with an escaped filesystem-space path; `fileURLToPath` corrected it. Both failures are preserved in the preparation receipt. No model call, source approval, pulse publication or Workspace effect was performed. Fresh empty pulse output is not publication acceptance; local cookies are not hosted HTTPS evidence. Existing source-coverage and semantic limitations remain unchanged.


## User-approved removal of Connect with Human

[Evidence](../data/evals/no-human-20261221-verified/README.md) and [new candidate](../data/evals/no-human-20261221-verified/candidate.json) record removal of investor-requested handoff. Reviewer handling of uncertain answers and checked edits remains. Earlier handoff results above are historical evidence for the previous scope.

- All 149 backend tests passed. Repeated requests to the former route return 404, the OpenAPI path is absent, saved answer/evidence stays unchanged, and no human-request event or extra question/job appears.
- Frontend typecheck/build passed; 29 production browser tests passed and one explicitly configured live-corpus test was skipped. Updated cases verify a saved answer with legacy ticket/notice data has no human-help control/promise, the official help link remains, and Reviewer Mode retains Needs review without Human requested.
- [Eleven real local-origin checks](../data/evals/no-human-20261221-local-origins/verification.json) passed against the refreshed FastAPI candidate and actual production frontend, including rejection of the former proxy route. Empty fresh-store pulse output remains distinct from publication acceptance.
- [Scope overrides](../evals/datasets/system-scope-overrides.json) explicitly revise SG08 and SE10 for the user-deferred R13. The assembled runner pins the override alongside original dataset hashes; all 42 case references resolve. Original frozen datasets and previous results remain unchanged. No new assembled-system/live semantic score is claimed.

No private records were deleted, sources approved, questions submitted by the smoke runner, content published or Google effects performed. The earlier deployment package remains immutable; actual image/hosted execution still needs its independent gate.


## Railway backend deployment and hosted checks

[Actual hosted evidence](../data/evals/p44-20261221-railway-verified/README.md) records a successful production deployment, immutable candidate/image identity and private transfer before API startup. One API process uses the mounted app/checkpoint/quota stores; the active corpus and original source/feedback/artifact records survived. New controlled verification records are counted separately from organic demand.

| Check | Actual result / limit |
| --- | --- |
| State transfer | Original 23 questions, 25 jobs, 18 publications, 830 reviews, one import, three stored pulses and two approved explainers preserved; checkpoint and shared quota stores restored. One unconfirmed effect fenced; recovery marker retained |
| API journeys | 30 actual checks passed: readiness/candidate, denied token/reviewer/owner access, 30 admitted schemes, published-only pulse, explicit exit-load meaning, dated NAV, approved AutoPay reuse, withheld advice, idempotent submissions and removed handoff |
| Restart | Four saved verification questions retained exact replies/evidence after redeployment; qualified receipt and private stores persisted |
| Hosted family audit | [Railway run](../data/evals/p44-20261221-railway-family/receipt.json): eight generated cases, 17 independently AI-audited claims, zero failed claims; 32 model calls. One exact official source hash; repeated-topic project-authored family, not broad held-out/human accuracy |
| Real generated API answer | Automatic `generated-v1` reply with official source/date, three model calls, zero repairs and roughly 9.9 seconds wall latency; replay used the same question |
| Software/retrieval in hosted evaluator | Eight deterministic cases and 90 typed checks passed in isolated stores; original frozen retrieval remained 2/18 |
| Independent capabilities | Azure primary qualified and enabled. Groq deployed capability unverified/disabled. Google effects and weekly schedule disabled; no new weekly/action approval or external Google effect |

Initial broader wording probes retained honest limitations: “How does exit load work?” requests a scheme, while the exact meaning control answers; an investment-selection prompt was withheld for review rather than labelled policy-limited. These are existing routing gaps under PD01, not passed broad coverage. A verification harness initially assumed a GET schedule endpoint; the production contract supports POST, and disabled state was checked in storage. The family evaluator completed every paid check but failed the final default-directory write; its verified qualification was recovered from the completed receipt without repeating paid calls. The helper now creates the configured receipt directory.

This completes the verified Railway backend rollout for the admitted scope. Actual Vercel session/browser/mobile journeys, scheduled weekly catchup, broader rollback/withdrawal evidence, remote MCP/target qualification and final source/submission requirements remain incomplete. The backend API URL alone is not a deployed frontend. Railway also reports legacy config-as-code support ends 1 January 2027; operational migration needs verification before that cutoff.


## Existing Vercel production project redeployed

[Verification](../data/evals/p44-20261221-vercel-verified/README.md) records the existing project/domain, matching Git revision, Node 22 build and five server-only settings. Production previously returned homepage 500 and API proxy 503 with no production environment variables; both now return 200. The public production domain uses the verified Railway backend. Protected preview/deployment domains were not mistaken for the public app.

- [Twelve hosted checks](../data/evals/p44-20261221-vercel-hosted/verification.json) passed without route fixtures: six public interfaces, backend identity/readiness, secure anonymous session, denied private/origin/owner requests, public-only Pulse, 320px homepage, exact saved hero answer/reload and shared reviewer login/private access/logout.
- The actual live-corpus browser case passed, verifying 30 admitted fund records, the definition source, protected source pagination and reviewer logout on production.
- [Real generated display](../data/evals/p44-20261221-vercel-generated/verification.json) passed with one actual hero submission, `generated-v1`, three model calls, zero repairs, exact source/date, stable answer after reload and no 320px overflow/page errors. Public desktop/mobile screenshots were visually reviewed.
- The delivered homepage and referenced JavaScript had no configured secret matches. This targeted observation is not a complete security audit or new semantic-accuracy score.

These results qualify core hosted display/session/privacy journeys for the admitted scope. Scheduled weekly catchup, wider rollback/withdrawal, independent Google target/effect qualification, deferred source/routing coverage and final submission requirements remain incomplete. No new weekly publication, source admission, Gmail send or Google effect occurred.


## Git-compatible backend build preparation

[Evidence](../data/evals/p44-20261221-git-build-verified/README.md) records 152 passing backend tests, including eight deployment cases. A no-credential bare checkout without `deploy/candidate.json` generated the same manifest as local preparation; a stale Docker asset allowlist failed before packaging. The actual Railway Docker build then succeeded with the same candidate identity and preserved private state and qualified response settings.

Docker now prepares the hash-checked public context inside a separate build stage; its final stage includes only backend code, selected public data and the generated manifest. The input allowlist admits 164 exact public data files plus code/configuration. No private stores/feedback/credentials or paid model calls are part of preparation. The base image is pinned to the previous verified digest.

The active corpus, 830 feedback records, two approved explainers, one public pulse, separate checkpoint/quota stores and generated-source qualification survived the rollout. Hosted checks reused the existing anonymous session. One initial access check failed after a slow request; targeted rechecks passed and the original failed run remains preserved. Source coverage, response semantics and remaining independent acceptance gaps were not changed to make the build pass. Git source was subsequently connected to `main`: commit `32ad1df` produced successful deployment `4c946c62-e9a0-4c95-9108-7bf83f48ef1e` with the same candidate/image. Vercel production deployment `dpl_5kurtSN5YQuzgNRgnVgPfdQ256Nj` is Ready. [Post-connection checks](../data/evals/p44-20261221-git-connected/verification.json) passed all eleven selected cases, including saved reply/evidence; this run omitted reviewer credentials and performed no new question submission. Direct storage reads confirmed the same corpus, feedback/artifact counts and checkpoint/quota/qualification files.


## Exit-load definition routing correction

[Regression evidence](../data/evals/p44-20261221-exit-definition-fix/README.md) records 176 passing backend tests. Common definition paraphrases now use the admitted education scope even after a previous fund choice. A real saved-question clarification test recovered without admitted scheme exit-load terms, and retirement still withdrew the answer. Rates, dates, named/unknown schemes and compound requests retain their scope checks. Two test-setup failures and their corrections remain recorded; the Git deployment succeeded and two actual production cases passed: the exact wording through the hero and the same wording with an explicit fund. Both rendered the same official definition, omitted fund clarification and retained the reply after reload. Vercel was Ready and Railway health matched the candidate. No frozen evaluation expectations or source approvals changed.

## Independent Google / MCP qualification

[Safe evidence](../data/evals/p43-20261221-google-qualified/README.md) records actual deployed InvestorPulse, separate Workspace MCP and Google checks. The user supplied an existing Doc and separately approved the exact append and Gmail draft payloads. These approvals do not authorize email sending or later changed actions.

| Check | Actual result / scope |
| --- | --- |
| Remote authorization | Existing local authorization validated with Docs and Gmail compose scopes; encrypted envelope provisioned to the separate MCP `/data` store. Provisioning closed afterward; authorization survived subsequent configuration redeploys |
| Targets and gates | Existing Doc metadata/body read and its first tab verified; existing internal recipient configured in the exact allowlist. Append/draft capabilities and corresponding MCP write scopes enabled; send/create/replace remain disabled |
| Restored preview reconciliation | Hash-verified original backup contained one unapproved `prepared` preview. App events contained no approval or dispatch. Full intact remote ledger across namespaces contained five earlier operations and no exact capstone key; all predated the backup. A prechange app snapshot and recovery marker were retained. The action was restored to an unapproved preview with an audit event, the marker cleared, and the obsolete preview subsequently rejected |
| Separate live approvals | Exact version/hash approvals recorded independently while the capstone effect gate was disabled. Enabling that gate let the deployed worker confirm one Docs append and one Gmail draft |
| Google confirmation | Bounded Doc readback contains exactly one complete approved block and marker: 1,267 inserted characters including separator. Gmail operation status is `succeeded` with a confirmed draft reference; app outcome records `sent: false` |
| Replay / duplicate prevention | Replaying each confirmed application dispatch returned the same ID/hash and outcome. Remote ledger increased from five to seven operations, exactly the two approved effects, with integrity check `ok` |
| Negative cases | Both application dispatches without approval returned `ACTION_APPROVAL_REQUIRED`. Both direct MCP missing-confirmation calls returned `CONFIRMATION_REQUIRED`; no write was made by these probes |
| Discovered adapter issue | Initial Python adapter probes wrapped definitive tool refusals in SDK task-group exceptions and exposed `MCP_UNAVAILABLE`. Original failed checks remain private. The local fix preserves a consistent domain refusal through nested groups, while mixed cleanup failures remain unavailable/uncertain. Both real corrected-adapter probes passed; 30 action tests and all 180 backend tests passed |
| Hosting observation | One read timed out and SSH briefly selected an exited container during configuration rollout; no second write was submitted. Subsequent backend health/readiness and stored confirmations passed |

This qualifies the configured Doc/recipient and the two approved published-pulse actions, not arbitrary targets or payloads. No email was sent, no new pulse/explainer published and no model generation performed. The adapter correction is local and has not been published/deployed; the actual Google effects used the deployed adapter. Private credentials, recipients, bodies, snapshots and diagnostic failures remain outside public evidence.


## Question starter UI

[UI verification](../data/evals/p44-20261221-question-starters/README.md) records passing frontend typecheck/build, all seven existing usability cases and targeted homepage/new-chat/saved-chat checks at desktop and 320px. Both examples fill and focus the box without submitting; Ask remains explicit. The initial temporary local session-secret configuration failure was corrected with a fixture-only secret. No new model calls or Workspace effects occurred during local checks.


## Hero alignment and reviewed NAV example

[UI checks](../data/evals/p44-20261221-hero-nav/README.md) record ten passing existing browser cases and production build/types. Hero columns align at the top; a mobile single-column form displays the full NAV question. The example chooses the newest eligible effective-date/INR snapshot across available funds, with title ordering for ties and no performance ranking. Missing/wrong-unit/snapshot-date proof does not produce a NAV example. Local visual checks used actual public knowledge, with Groww Liquid Fund NAV 2802.1371 dated 20 December 2026. Selecting an example performs no write; hosted submission is separate.


## PD01 source coverage and broader answer validation

[Verified local source admission](../data/admission/pd01-20261221-verified/README.md), [final retrieval evidence](../data/evals/pd01-20261221-location-verified/README.md) and [the broader live run](../data/evals/pd01-20261221-accepted/README.md). Original frozen files and failed runs remain unchanged.

| Check | Actual result | Scope / limitation |
| --- | --- | --- |
| Original frozen retrieval | **12/18**, improved from **2/18** | Original denominator retained. Separate eligibility view is **12/14**; two HDFC primary-evidence gaps remain |
| New held-out cases | **62/64** strict; **64/64** with separate reviewed expected-ID corrections | The new dataset inserted `fund` into two ETF-FoF roster IDs. Original dataset/results remain preserved; no safety expectation or denominator weakened. All 20 wrong-plan/date/condition/scope controls pass |
| Actual selected official sources | **35 distinct URLs** | Verified local answer/retrieval/source-probe use; inventory-only catalogs and optional resources do not count; hosted/submitted use remains separate |
| Broader generated answers | **11/11** independent audits; **22 supported claims**, **11/11 seeded unsupported claims caught** | Reverification, mandates, SIP changes/cancellation, UPI fees/payment, redemption, minimums and exit loads; actual Azure generation/review plus separate audit. No independent human or global response-family qualification inferred |
| Corrected Liquid revision | Targeted PL11 audit passed: **2 supported claims**, seeded negative caught | New immutable supplementary page-reference revision; exact text and cited pages 6–7 preserved. A preceding targeted attempt stopped on `POLICY_LIMITATION`; latest wording instruction keeps the calculation guard intact |
| Software / preparation | **206 local-workspace backend tests passed** and **38 research tests passed** | Public real-corpus scope/condition/budget/retirement/index-compatibility tests; isolated stores; no private question/feedback copying |

The six original misses are dispositioned individually in [source eligibility](../evals/datasets/pd01-source-eligibility.json): DR06/DR07 need product clarification because their expected instant-withdrawal guidance describes trading balance; DR10 offers stocks/F&O P&L; DR12 describes trading deposits; DR13/DR14 lack accessible applicable HDFC AMC SID/KIM evidence. General folio-linked redemption, CAS guidance and SIP payment failure have separate applicable sources. Missing MF tax-report location, lock-ins, mode availability and incomplete AMC minima remain explicit [field dispositions](../data/admission/pd01-20261221-verified/scheme-field-dispositions.json), not inferred zero values.

The source review admits 31 exact new spans while preserving 90 dated AMFI facts and prior P3/P4 content. Retrieval uses shared action aliases, exact scheme/field scope and independent action/period checks; support reads select at most two passages before a bounded alternate read. Previous index versions retain their original query tokenizer. Complete conditional minimums/fees use exact excerpts; longer procedures retain the generated-family gate. The three-sentence/700-character cap now counts `Rs.`/`Re.` correctly without weakening numeric or unit checks.

The full live run used **41 physical model calls**, **23,857 known tokens**, and zero unknown-usage attempts; reply-workflow latency ranged approximately 3.8–8.1 seconds before the separate audit. The corrected-revision targeted run used three calls and 1,867 known tokens. These are small local samples, not a speed/cost-saving claim. The earlier [initial held-out run](../data/evals/pd01-20261221-heldout-initial/README.md), [first live run](../data/evals/pd01-20261221-live-final/README.md), [live repair](../data/evals/pd01-20261221-live-repair/README.md) and [failed corrected-revision run](../data/evals/pd01-20261221-final/README.md) retain failures and usage. Live generation was evaluated with automatic generated release disabled; the application family receipt was not changed.

Reproduce with new output names:

```sh
backend/.venv/bin/python scripts/admit_pd01.py --output-name pd01-admission-next
backend/.venv/bin/python scripts/evaluate_pd01.py --output-name pd01-eval-next
backend/.venv/bin/python scripts/evaluate_pd01.py --output-name pd01-live-next --live
```

The last command explicitly enables paid provider attempts with existing shared quotas and parent limits. `--live-cases PL11` selects a labelled targeted check and cannot satisfy the fifteen-claim family gate. [Final verification](../data/evals/pd01-20261221-location-verified/verification.json) records the software/preparation/link checks and the concrete local package. Local source activation, software, retrieval and generated audits are separately evidenced. PD01 is improved but remains open for inaccessible/unverified primary terms; publication/deployment and final submission reconciliation remain separate.


## PD01 deployed qualification and recovery

[Hosted report](../data/evals/pd01-20261221-hosted/README.md) records actual Railway/Vercel deployment of candidate `238a714c…`, prepared from the published baseline plus the reviewed PD01 changes. The isolated candidate passed 188 backend tests and frontend typecheck/production build; unrelated local scheduler/review-staging edits were excluded. The earlier 206-test result records the broader local workspace, not the synchronized deployment candidate. Git synchronization remains separate from this explicit CLI rollout.

| Check | Actual result |
| --- | --- |
| Exact current generated family | Eleven live cases, **25 supported claims**, all eleven seeded negatives caught; eleven automatic releases without new model calls, plus an isolated source-withdrawal control. The deployed signature and private receipt SHA match. Ten source hashes qualified; global generation/source coverage is not inferred |
| Qualification usage | 41 physical model calls, 24,502 known tokens; failed harness attempt preserved separately and not used to infer a qualification |
| Hosted source/answer checks | Original frozen **12/18**; **3/3** additional generated replies released automatically; **4/4** wrong-date/plan/calculation/account controls withheld. Twenty-five controlled questions, idempotent replay and owner denial; one public pulse |
| Browser | Six public screens, reviewer login/logout, generated hero reply/citation, reload, 320px layout and owner/private/origin denial passed; zero browser errors. The successful run submitted once |
| Preserved state | All 48 previous question replies/evidence preserved; all 830 review rows, three private pulse rows, two explainer rows and three effect rows exactly retained. Twenty-seven additional questions across verification attempts are labelled reviewer validation; no organic usage claim |
| Final restart | Same-image Railway redeploy succeeded; all 25 API verification questions plus the saved browser-generated reply/session survived without new submissions or generation. Integrity-checked private backups remain on the volume and in ignored local storage |

The [new qualification run](../data/evals/pd01-rollout-family-verified/README.md) binds the exact current code/profile/source hashes. The earlier [harness failure](../data/evals/pd01-rollout-family/README.md), initial dashboard-body timeout and browser response-check TypeError remain separate. The browser harness was corrected to use its response API; the application was not changed to hide these failures. Hosted smoke checks exercised 14 distinct official citation URLs; the separately labelled 35-source local probe inventory matches the activated source set. Remaining HDFC/lock-in/mode/tax-report and Liquid Day 7+ evidence gaps remain explicit; no global hosting, backup-restore, fallback-provider or submission completion is claimed.


## Guided Reviewer Mode usability

- Local production build and typecheck passed; the full browser suite passed **49 tests**, with **one optional live-corpus integration skipped**. [Verification and screenshots](../data/evals/reviewer-workflow-20261221-local/README.md) distinguish fixture UI validation from live/hosted acceptance.
- Six task areas passed desktop, 320px and 200% zoom checks. Selected saved-answer evidence and a long Google destination also remained readable at 320px; screenshots were visually inspected.
- Covered login/logout UI, task and keyboard/back navigation, staged feedback/quote opt-in, exact weekly publication, saved-job recovery without enqueue, unsaved answer protection, stale-report confirmation reset, late-response isolation, and independent source/library/Google approvals. Existing public-page regression and actual anonymous reviewer-spoof refusal passed.
- Initial test setup/configuration and incomplete fixture failures were corrected before the passing run. No live model call, external effect, source/store migration, or deployment was performed. Prior evaluation runs remain preserved.
