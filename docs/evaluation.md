# Evaluation

This document owns cases, measures, scores, and their limits. Current application/hosting state lives in [README](../README.md).

This is the canonical **Markdown evals report** required by the [submission deliverables](product-brief.md#release-1-submission-deliverables). Case specifications and observed results are labelled separately; finalization requires actual results for the submitted release, including hosted verification.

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
| P2.4 release/handoff | All eight checked live artifacts automatically published in the isolated store; typed/excerpt, uncertainty, stale source, malformed/private output and human identity/date guards tested | Real approved-explainer activation/reuse completes through P3; actual live browser G05 remains unresolved |
| P2.5 efficiency | Immutable scoped indexes cached; same two baseline/tool-graph questions measured. Baseline median 5.9 ms versus tool/graph 39.0 ms, with baseline withholding both and tool/graph answering both. Live run records 32 physical model calls: 24 production-role calls plus 8 separate audits; 17,570 total tokens (14,316 input / 3,254 output / zero reported cached) | Small local samples establish no general speed/cost-saving claim. Prices unavailable; real approved reuse and broader comparable workload remain pending |
| Provider setup | Azure OpenAI configured deployment and Groq GPT-OSS each passed four live structured-role checks. Azure v1 detected; deployment selector distinct from optional model-name metadata. User explicitly selected unlimited daily ceilings; response bounds remain | Initial Groq review mismatch/JSON-output failure preserved; runtime failover exercised with labelled transports, not claimed as a live Azure outage |
| Software/contract/build | 80 backend tests, 38 separate research tests, generated OpenAPI contracts, frontend typecheck/production build and dependency consistency passed | Prior browser fixture/read-only checks are distinct from actual integrated answer delivery |
| Live browser G05 | **Unresolved; user instructed to skip debugging for now.** Submission navigates to saved chat, but the test did not observe the answer | Do not mark the local/hosted saved-chat acceptance gate passed |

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
| **G06 — Human handoff/resources** | Same question/draft preserved; repeated handoff idempotent; correct owner/queue/status; no extra question/model run; no R1 email/contact store; official links distinct from our queue; scheme-specific resource scope |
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
| EC05 / G03/G06 | Fifth equivalent accepted question plus replay, reload, clarification and repeated handoff | R07 recurrence uses accepted question IDs once; correct canonical signal move; actual approved reuse on a later question |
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

## Submitted evals report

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

## Application foundation checks — 20 December 2026

| Layer | Result | Evidence / limits |
| --- | --- | --- |
| API/domain/storage | 17 passing tests | [API journeys](../backend/tests/test_journeys.py): isolated synthetic research fixtures, source admission, persistence/restart/replay, privacy, owner access, private edits, public pulse projection, immutable review revisions |
| Browser UI | 4 passing tests | [Browser journeys](../frontend/tests/journey.spec.ts): labelled response fixtures for hero/chat/reload/handoff, FAQ/support and mobile; actual unauthenticated proxy guard |
| Shared login/proxy | Login, authenticated workspace read and logout returned 200 locally | Real configured local session; no credentials or private response bodies retained in evidence |
| Frontend build/contracts | TypeScript and production build passed | Generated OpenAPI types; desktop/mobile screenshots inspected during development |

These are foundation software checks, not live-agent semantic scores, independent source acceptance, or hosted acceptance. Public data starts unpublished; actual source/review admission remains an operator decision. Model drafting, canonical explainer generation, and live MCP effects are still separate acceptance work.
