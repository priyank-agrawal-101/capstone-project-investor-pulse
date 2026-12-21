# Scheduler review and whole-application retest — 21 December 2026

The existing application passes its recorded core regression checks. **The local scheduler is not ready to enable, and full Release 1 acceptance is incomplete.** No application fix, deployment, production import, publication or Google effect was performed during this review.

## Evidence and scope

| Check | Actual result | Evidence / limit |
| --- | --- | --- |
| Backend regression | 206 passed | [Software receipt](software.json); includes 18 existing scheduler tests; labelled isolated fixtures |
| Assembled datasets | Golden 12/12, adversarial 12/12, edge 16/18; two explicit external skips | Same receipt; these 40 references overlap the backend tests |
| Research acquisition/preparation | 38 passed | Python 3.9 root environment, unittest discovery; initial wrong-environment attempts remain in ignored logs |
| Frontend | Typecheck and production build passed; production browser suite 35 passed, one optional live-corpus test skipped | [Software/build summary](validation.json); six new scheduler UI tests use route fixtures |
| Initial dev browser run | 33 passed, two failed, one skipped | React development duplicate reads consume the one-shot failure fixtures; both recovery cases pass on the production build. Original logs/screenshots remain in ignored local storage |
| Actual hosted reads/session | 11 passed, zero failed | [Fresh hosted receipt](../app-review-20261221-hosted/verification.json); six public screens, ownership/origin controls, mobile, public pulse and reviewer login/logout; no new question or effect |
| Frozen / held-out retrieval | 12/18 frozen; 12/14 eligible; 62/64 strict held-out, 64/64 separately annotated | [Fresh retrieval](../app-review-20261221-retrieval/receipt.json); 35 distinct official URLs actually selected locally; not 35 hosted citations |
| Fresh live generated audit | 11 supported candidates; 26/26 claims supported; 11/11 seeded negatives caught | [Live receipt](../app-review-20261221-live/live.json); 41 physical calls, 24,550 known tokens, zero unknown-usage attempts. Automatic release was disabled in this isolated audit; generic `passed/evidence_match` fields are not scored live source labels because this workload supplies no expected-source labels |
| Actual assembled API | Five accepted questions, five new jobs/signals/publications; typed/reuse, privacy, ownership and edit/reject/approve checks passed | [State diffs](actual-journey.json); isolated copy of actual admitted corpus and cleared feedback; zero model calls; original store unchanged |
| Fifteen-claim sample across both loops | 15 supported checks | [Audit](claim-audit.json): 12 fresh exact fact/count/quote checks and three claims selected from the new separate provider audit; overlapping denominators are not summed |
| Fresh live weekly synthesis | Failed: `SYNTHESIS_BLOCKED`, two calls, one repair; no publication | [Run](live-weekly.json) / [safe diagnostics](weekly-diagnostics.json); all 830 classification assignments reused from cache, zero failed batches. Both actions contained `return/returns`, rejected by the financial-term guard; no independent review call was reached |
| Actual AMFI source protocol | Passed: current eight-column header, 14,540 scheme codes | [Source protocol](source-protocol.json); official bytes retained privately; no NAV admission/activation |
| Scheduler review | Eight unmet contracts, plus a timezone boundary defect | [Eight probes](scheduler-review.json) / [timezone probe](source-timezone-review.json); isolated labelled fixtures, not production incidents |

Production still reports candidate `238a714ccf21ae5c11125d75d0c755be733e24c0e474e4bf0175ee26b8f41cdc`. The authenticated scheduler endpoint returns 404, confirming this feature is absent from that deployment. [Production reads](production-state.json). Git baseline is `0337fa00db6de3a322a114cf8310b58f000c8b1b`; scheduler and this review remain local changes.

## Findings, in priority order

| ID / priority | Reproduced problem | Location / required correction |
| --- | --- | --- |
| SR01 / P1 | NAV refresh silently removes a support passage activated while its feed fetch runs | [nav_refresh.py](../../../backend/src/investorpulse/nav_refresh.py#L178): pin the original bundle's active version before network I/O; reject a changed base or rebase and revalidate before activation. The current code combines the old bundle with a newly read active ID |
| SR02 / P1 | Uploaded `quote_eligible=true` survives an approval with `allow_quotes=false` | [review_fetch.py](../../../backend/src/investorpulse/review_fetch.py#L159): force staging quotes off and assign eligibility explicitly from the exact approval; never retain incoming opt-in |
| SR03 / P1 | A synthetic email in `review_id` is stored verbatim in the staging CSV | [review_fetch.py](../../../backend/src/investorpulse/review_fetch.py#L106): validate every incoming field before storage and hash accepted opaque identifiers; R04 applies to private staging too |
| SR04 / P1 | A rejection wins after the approval read, yet one review is imported and the stage remains `rejected` | [review_fetch.py](../../../backend/src/investorpulse/review_fetch.py#L163): make the decision claim and import atomic, with a checked state transition and restart recovery |
| SR07 / P1 | After lease expiry, attempt 1 overwrites attempt 2's successful result | [scheduler.py](../../../backend/src/investorpulse/scheduler.py#L131): fence completion and all job effects by the claimed attempt, not just kind/due key; a completion-only CAS is insufficient for NAV/import side effects |
| SR05 / P2 | `run_now` executes while paused despite the UI promise that nothing runs until resume | [scheduler.py](../../../backend/src/investorpulse/scheduler.py#L77): enforce pause server-side or explicitly define a separately approved override contract |
| SR06 / P2 | An exhausted unfinished outcome becomes `done` | [scheduler.py](../../../backend/src/investorpulse/scheduler.py#L125): retain failed/incomplete status and expose what remains missing |
| SR08 / P2 | An unfinished older due key receives no retry after the current key changes | [scheduler.py](../../../backend/src/investorpulse/scheduler.py#L72): recover stored pending/retry/expired keys, with a bounded backlog and explicit obsolete-key policy |
| TZ01 / P2 | On a UTC host, a review at Sunday 20:00 UTC is excluded from Monday's IST week | [review_fetch.py](../../../backend/src/investorpulse/review_fetch.py#L50): the installed scraper uses naive host-local `datetime.fromtimestamp`; replacing it with IST changes the instant. Normalize source timestamps to aware UTC before converting to IST |

Additional implementation gaps: the backend lockfile omits the Google Play dependency; fetched page/row limits do not expose coverage completeness; the reviewer UI exposes only ten truncated samples of an automatically fetched file; NAV stale status uses the newest scheme and can hide older stale schemes. Scope enforcement for the `scheduled_nav_policy` reviewer, interrupted candidate reconciliation, full-file review access and total network-time bounds need focused qualification. These additional gaps are code-review findings, not added to the eight reproduced probe denominator.

## Requirements and submission disposition

| Requirements | Disposition |
| --- | --- |
| R01 | 30 verified schemes, 90 dated NAV/BER/TER facts and explicit coverage gaps; conditional scheme terms/lock-ins/modes and HDFC primary evidence incomplete |
| R02 / R03 / R11 / R15 | Core routing, bounded execution, output/source checks, limitations and deployed automatic release evidenced; representative independent accuracy and new scheduler outcome semantics incomplete |
| R04 | Existing response/adversarial privacy checks pass; new staging identifier persistence fails |
| R05 | Existing approved partial weekly pulse/counts/quotes verified; fresh live synthesis fails and fetch completeness is unqualified |
| R06 / R07 | Approved knowledge activation, recurrence and two actual reuse paths retained; isolated fresh reuse passes; no organic-demand or general usefulness score |
| R08 | Existing answer edit/reject/approve isolation passes; new staged-import approval/rejection race fails |
| R09 | Prior separately approved Docs append and Gmail draft/readback/replay qualification retained; no new Google write; sending remains outside scope |
| R10 / R14 / R16 / R17 | Core public/reviewer/resource journeys pass; scheduler/import UI fixtures pass but cannot qualify backend approval semantics |
| R12 | Markdown report, datasets, state diffs, role/model results and fifteen-claim audit exist; full acceptance, final same-release links, PPT and five-minute video remain pending |
| R13 | User-deferred Connect with Human; absence is intentional |

The three assignment checks are now **partial feasibility** (fresh weekly synthesis failed), **partial edit correctness** (core passes, new import race fails), and **partial grounding/compliance** (sample/core passes, new staging privacy gate fails). Do not report a whole-app pass by ignoring the added feature.

The GitHub repository, deployed app, Markdown evals report and source-manifest README exist. The source manifest has 35 measured local official URLs, satisfying its count criterion; 14 URLs were exercised in the previous actual hosted answer run. No PPT or demo video was found in the project tree. The new report/review evidence requires publication on the chosen submission revision; it has not been pushed. Backup restoration/compatible image rollback, an actual hosted scheduled cycle/restart, revised weekly synthesis, remaining primary evidence and exact six-link verification remain open.

Reproduce the scheduler probes with `backend/.venv/bin/python scripts/review_scheduler.py --output-name scheduler-review-next`. The [executed probe source](scheduler-probe-script.py) preserves the exact version used for this review. Use new output names for every run. Root research tests use `.venv/bin/python -m unittest discover -s evals/tests -q`. Browser fixture tests run against `next start`, with `INVESTORPULSE_TEST_URL` set to its origin. The older assembled runner still hardcodes pre-PD01 limitations and old live receipt fields; its current `software` and `actual_journey` functions were used separately here. Reconcile that runner before using its final gate as a current submission verdict.
