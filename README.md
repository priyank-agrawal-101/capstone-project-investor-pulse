# capstone-project-investor-pulse

InvestorPulse · Release 1

*Your questions, answered and sourced.* Brand choices are owned by [Positioning](docs/product-positioning.md#selected-brand). Package, path, and environment-variable names keep the `investorpulse` identity.

Cited investor support connected to a weekly product feedback loop. Start with the [final problem statement](docs/problemStatement.md), then the [product brief](docs/product-brief.md).

## Where each topic lives

| Document | Owns |
| --- | --- |
| [Final problem statement](docs/problemStatement.md) | Problem, objective, connected product journey, intended outcome |
| [Product brief](docs/product-brief.md) | Users, value, scope, requirement IDs, output caps, release deliverables |
| [Research](docs/research.md) | Sources, expense basis, data quality, quote rules, seed preparation |
| [Architecture](docs/architecture.md) | Deployment, agents/Agentic RAG, sequence/state diagrams, data/API contracts, MCP, recovery |
| [App efficiency](docs/app-efficiency.md) | Modular OO coding, tokens/calls, speed, cache policy, execution budgets |
| [Safety/security](docs/safety-and-security.md) | Compliance controls, privacy/access boundaries, safe external actions |
| [UX/design](docs/ux-design.md) | Screens, user-visible states, copy, visual tokens, accessibility |
| [Feature requests](docs/feature-request.md) | New ideas and Release 1/Release 2 decisions |
| [Positioning/brand](docs/product-positioning.md) | Positioning hypotheses, names, brand direction, public voice |
| [Implementation plan](docs/implementation-plan.md) | Work packages, dependencies, completion gates |
| [Deployment plan](docs/deployment-plan.md) | Candidate packaging, Railway/Vercel setup, private state transfer, hosted checks and rollback |
| [Evaluation / evals report](docs/evaluation.md) | Golden/adversarial/edge cases, metrics, actual results, required checks and submitted Markdown report |
| [Decisions](docs/decisions.md) | Claude-review dispositions and material changes |
| Project history | Short conversation/build highlights and important learnings |
| [Source manifest](docs/source-manifest/README.md) | Official URL inventory and acquisition provenance |

## Current status

| Area | State |
| --- | --- |
| Publication | Public GitHub source/docs: [capstone-project-investor-pulse](https://github.com/priyank-agrawal-101/capstone-project-investor-pulse). The reviewed PD01 candidate is deployed on Railway and the [Vercel production frontend](https://capstone-investment-pulse.vercel.app) through an explicit CLI rollout. PD01 code, official sources and evaluation evidence are included in this repository revision; existing hosting/source/submission gates stay explicit. [Evidence](data/evals/pd01-20261221-hosted/README.md) |
| Product / architecture / UX | Updated for six screens, question-first chat, public Weekly Pulse dashboard and shared Reviewer Mode |
| P0 audit / preflight | Coverage audit implemented and generated; local runtime/checkpoint and storage recovery verified. Provider, authenticated MCP, hosting acceptance and seed-use gates remain explicit independent blockers. [Evidence](data/audits/p0-20261220-verified/README.md) |
| P1.1 official acquisition | Executed with immutable official snapshots, dated identity/expense joins, Groww SID/KIM/addenda and additional Help/education candidates. HDFC primary documents and candidate qualification remain pending. [Evidence](data/acquisition/p1-20261220-verified/README.md) |
| P1.2 extraction / normalization | Implemented and executed locally: structural HTML/PDF passages, decimal facts with availability/conditions, unique identities, document/addendum references and explicit quarantine/conflicts. Original preparation dispositions are preserved; subsequent admission is recorded below. [Evidence](data/preparation/p12-20261220-final/README.md) |
| Data research | Sources/expense labels checked; new PDF/channel/contact references captured with scope limits |
| Seed activation | User cleared internal AI analysis and public quote reuse; 830 private Google Play reviews for 7–13 December imported with checked source/hash/count. Denied, duplicate and restart cases verified. [Evidence](data/evals/p3-20261221-review-ready/README.md) |
| P1.3 corpus / P1.4 services | Implemented and activated a conservatively reviewed local subset: 90 dated NAV/BER/TER facts across 30 schemes and one complete UPI AutoPay procedure. Immutable builds, scoped indexes, exact review, source retirement and durable question/import checks verified. P3 additionally admitted two exact official context spans with preserved provenance; PD01 expands support and exact AMC terms below; unresolved primary terms remain gaps. [Initial evidence](data/admission/p13-p14-20261220-final/README.md) / [P3 provenance](docs/source-manifest/README.md#p3-exact-context-admissions) |
| PD01 source coverage / deployment | Deployed the reviewed PD01-only candidate to Railway/Vercel and activated generation for ten qualified source hashes. Original frozen retrieval is 12/18 (12/14 eligible); local held-out results remain 62/64 strict, 64/64 with separate expected-ID corrections. Current qualification audited 25 claims; hosted generated replies, citations, ownership, reload and restart passed. All 48 prior saved questions, 830 feedback rows and existing pulse/explainer/effect state were preserved. Remaining primary-source gaps stay explicit. [Hosted evidence](data/evals/pd01-20261221-hosted/README.md) |
| P3 weekly / approved knowledge | Genuine feedback processed: 830 checked assignments, an explicitly partial pulse published after exact user approval, and two version-3 explainers activated. Actual later UPI and BER/TER questions reused approved evidence with zero model calls; isolated stale-source withholding and persisted schedule/restart verified. The revised evidence-linked synthesis now passes live independent review in an isolated P4 evaluation; its new candidate stays private. Public dashboard details use the existing published counts/quotes only. [Approved path](data/evals/p3-20261221-review-ready/README.md) / [P4 evidence](data/evals/p4-20261221-accepted/README.md) |
| Application | Next.js screens (homepage includes dated NAV snapshots and a reviewer-admitted myth/fact slider) and FastAPI/SQLite foundation implemented; source admission, typed/excerpt answers, private reviewer edits, reviewed imports and pulse publication |
| Investor handoff | Connect with Human deferred by user decision; button/status, public promises and API removed. Saved questions/evidence, official help and protected reviewer exceptions remain. [Evidence](data/evals/no-human-20261221-verified/README.md) |
| P2 evidence / response workflows | Four typed evidence tools, Orchestrator/RAG/Reviewer, bounded repair, durable LangGraph checkpoints, shared budgets/fencing, source-specific automatic release and usage reporting implemented. Azure OpenAI capability and the tested generated source family requalified after P3 changes; earlier Groq evidence is preserved, with current fallback recheck separate. Actual approved-explainer reuse is now verified by P3 for UPI and HDFC BER/TER; broader generated-family and fallback qualification remain separate. [Evidence](data/evals/p2-20261220-release/README.md) |
| Live UI integration | **Resolved locally.** Anonymous ownership now starts on the page response; public reads cannot replace it. Real production typed/generated answers, citations, reload, delayed/failed reads and ownership denial passed with exact submission/job/publication counts. [Evidence](data/evals/p2-20261221-display-verified/README.md) |
| P4.1 local acceptance | Golden/adversarial/edge datasets and executable runner added; admitted-scope software, actual API state/approval/privacy checks, real production chat recovery, live generated replies and revised weekly synthesis verified. Initial harness/P0 expectation failures are preserved. The final report reconciles current candidate checks with separately executed live/hosted/effect evidence; broad held-out source and remaining operational acceptance stay incomplete. [Original local evidence](data/evals/p4-20261221-accepted/README.md) / [Final evidence snapshot](data/evals/p45-20261221-final-report/README.md) |
| P4.2 usability | Question-first chat and simpler navigation/library/report implemented. Routine fund selection removed; exit-load definition paraphrases, including “what does exit load means,” use admitted education independently of a previous fund choice. Rates retain scheme clarification. [Routing regression](data/evals/p44-20261221-exit-definition-fix/README.md). Two clickable examples fill each composer; homepage offers exit-load meaning and the latest reviewed NAV, while chat offers exit-load meaning and AutoPay. Hero columns align at the top and the mobile input uses full width. Ask submits explicitly. [Starter UI checks](data/evals/p44-20261221-question-starters/README.md) / [Hero and NAV checks](data/evals/p44-20261221-hero-nav/README.md). Reduced-motion-aware Motion, saved-question/keyboard recovery and desktop/mobile/zoom checks verified. [Evidence](data/evals/p42-20261221-verified/README.md) |
| P4.3 MCP / effects | **Independent Google qualification completed for the configured targets.** Encrypted authorization provisioned on the separate MCP volume; Docs/compose scopes, Doc/tab access and internal-recipient allowlist verified. The restored unapproved preview was reconciled from the hash-verified backup, app events and full remote ledger, then rejected; the recovery marker is cleared. Two separately user-approved exact actions confirmed: one Docs append and one Gmail draft, with no email sent. App replays preserved IDs/hashes and added no duplicate operation. A discovered refusal-code mapping fix passes 180 backend tests and real negative checks locally; that code fix is not yet published/deployed. [Evidence](data/evals/p43-20261221-google-qualified/README.md) |
| P4.4 deployment | Railway/Vercel remain deployed with the existing volume and Git connections. The PD01 rollout used its reviewed CLI package; current code/source qualification and hosted recovery evidence are recorded above. Earlier [backend](data/evals/p44-20261221-railway-verified/README.md) and [frontend](data/evals/p44-20261221-vercel-verified/README.md) evidence stay preserved. Independent scheduling/rollback/submission gates remain separate. |
| P4.5 evals report / submission | [Canonical evaluation report](docs/evaluation.md#submitted-evals-report) finalized locally against the deployed candidate, with dataset/evidence hashes, denominators, assignment checks, fifteen-claim sample, efficiency and explicit limitations. Earlier failures and unexecuted gates are preserved. Report/evidence publication, the final used-source requirement, PPT, five-minute video and six-link submission check remain incomplete. |

**Next work:** Resolve the remaining [PD01 primary-source gaps](docs/implementation-plan.md#pd01--close-official-source-coverage-and-validate-broader-answers), finish independent recovery/rollback and P4.5 submission artifacts. Existing approved Docs append/Gmail draft paths retain exact-action approvals. Connect with Human and Gmail sending remain unavailable. Follow the [deployment plan](docs/deployment-plan.md); migrate legacy Railway configuration before its reported 1 January 2027 cutoff.

[Assembled datasets and runner](scripts/evaluate_system.py) now preserve separate software, live-provider and real local journey evidence. [P4](docs/implementation-plan.md#p4--local-acceptance-ui-improvements-deployment-and-submission) orders assembled local testing → UI improvements and regression → integration acceptance → authorized Railway/Vercel deployment → hosted verification and the final [submission artifacts](docs/product-brief.md#release-1-submission-deliverables).

## Run locally

Requires Python 3.13 and Node 22. From this folder:

```sh
python3.13 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt -c backend/requirements.lock
npm --prefix frontend ci
python3.13 scripts/dev.py
```

- Open [InvestorPulse](http://localhost:3000). Backend runs on port 8020.
- The launcher creates strong local secrets in the ignored `.env` file with restricted permissions. Open it locally for the shared reviewer username/password; do not commit or publish it.
- The local store contains the reviewed P1 subset. In Reviewer Mode → Knowledge, inspect exact prepared candidates, build admitted content and activate its version; uncertain content stays excluded. Fresh stores import candidates without automatic activation.
- Imports require reviewed CSV columns `date,rating,text` and optional `review_id`. Raw identity columns are rejected; no private seed is copied to frontend assets.
- In Reviewer Mode → Import, supply the reviewed source/week and optional expected SHA-256/count. Seed preparation alone does not authorize import or public reuse.
- Reviewer Mode → Pulse enqueues a saved weekly job and polls its state. Baseline makes no model calls; verified model mode is explicit. Inspect exact quotes/context and counts before publishing. A pending draft preserves the prior public week.
- Reviewer Mode → Knowledge reviews supported two-source explainer candidates and their exact reply excerpts. Activation is separate from source admission and pulse publication; later equivalent questions reuse current evidence through the reply gate.
- The protected `/internal/weekly-schedule` API enables/disables stored Monday 09:00 IST catchup for selected imports; scheduling starts disabled. Reviewer Mode → Actions prepares separate exact Docs/Gmail no-effect previews from published pulses. Google sending and document create/replace are unavailable; live action gates start disabled.

## Model provider configuration

Use [.env.example](.env.example) to add provider fields to the existing root `.env`; preserve app/session/reviewer secrets. Azure OpenAI is primary and Groq is the explicit fallback.

- Azure requests use `AZURE_OPENAI_DEPLOYMENT` as the API's `model=` value. `AZURE_OPENAI_MODEL_NAME` is optional descriptive metadata, not the deployment selector.
- Set `AZURE_OPENAI_API_KEY` and `AZURE_OPENAI_ENDPOINT`. An endpoint ending in `/openai/v1/` is detected automatically and needs no API version. Versioned resource endpoints use `AZURE_OPENAI_API_VERSION` (example: `2024-10-21`).
- Groq uses `GROQ_API_KEY`, `GROQ_MODEL` and `INVESTORPULSE_FALLBACK_ENABLED=1`, with its own capability check. GPT-OSS uses bounded, hidden reasoning; raw reasoning is not stored.
- `INVESTORPULSE_MODEL_ENABLED=1` enables verified provider use. Daily call/token values accept `0` (disabled), a positive ceiling, or explicit `unlimited`. The user chose unlimited daily ceilings; all [per-response bounds](docs/app-efficiency.md#initial-execution-budgets) still apply.

Run explicit capability/eval checks with new output names:

```sh
backend/.venv/bin/python scripts/provider_preflight.py --provider primary --output .local/azure-next.json
backend/.venv/bin/python scripts/provider_preflight.py --provider fallback --output .local/groq-next.json
backend/.venv/bin/python scripts/evaluate_p2.py --output-name p2-next --live
```

These commands make bounded live calls and retain previous runs. Successful checks update private capability receipts; the eval uses isolated questions/checkpoints and the shared account ledger. Generated release requires its source/family qualification receipt and `INVESTORPULSE_GENERATED_FAMILY_QUALIFIED=1`. Restart the backend after configuration changes. Reads, builds and imports make no model calls; source exclusions remain enforced.

## Prepare deployment

Follow the [deployment runbook](docs/deployment-plan.md) for the frozen candidate, image build, Railway volume/service configuration, Vercel server secrets, private state transfer and rollback. Deploy the matching candidate after explicit publication instruction. The [hosted runner](scripts/verify_hosted.mjs) checks actual origins and records pending journeys separately; local builds and previews do not establish hosted acceptance.

## Verify

```sh
backend/.venv/bin/python -m pytest -c backend/pyproject.toml backend/tests -q
backend/.venv/bin/python scripts/evaluate_p3.py --output-name p3-next
npm --prefix frontend run typecheck
npm --prefix frontend run build
npm --prefix frontend exec -- playwright install chromium
npm --prefix frontend run test:e2e
```

Run P4.1 with a new evidence name and separately executed response/display receipts:

```sh
backend/.venv/bin/python scripts/evaluate_system.py --output-name p4-next --response-run p4-20261221-response-family --display-run p4-20261221-local-display --weekly-run p4-20261221-assembled-checked
```

`--weekly-run` reuses matching pinned live evidence without new calls; use `--live-weekly` instead to explicitly run bounded paid synthesis in an isolated private store. Neither mode publishes a candidate or repeats existing approvals.

Browser tests expect the local app to be running. They use labelled response fixtures; API tests use isolated stores. [Evaluation](docs/evaluation.md) owns results and limitations.

Generate/check frontend contracts with `npm --prefix frontend run contracts` while the backend is running. Railway can use `backend/Dockerfile` with project-root build context and a persistent `/data` volume. Vercel uses `frontend` as root; configure the backend URL and matching proxy/session/reviewer secrets server-side. Core Railway/Vercel hosted journeys are verified; the remaining gates are recorded in Evaluation.

Reproduce P0 with a new output name:

```sh
backend/.venv/bin/python scripts/p0_audit.py --output-name p0-next
```

The command generates coverage, acquisition, safe asset/eval inventory, preflight and corpus-build receipts under `data/audits/`. It observes `.local/app.sqlite` read-only (`--store` selects another store) and exercises runtime/storage with labelled temporary fixtures. Existing run names are rejected. Add `--network` for bounded unauthenticated reads of the researched MCP endpoints and read-only Railway account/project checks; the default is offline. Neither mode calls a model, admits sources, activates feedback, deploys or writes to Google. [Evaluation](docs/evaluation.md#p0-coverage-and-independent-preflight) records results and limits.

## History and contributor guidance

- [AGENTS.md](AGENTS.md): engineering rules, documentation hygiene, and working process.
- Initial approach and pre-research brief: historical context.
- [Original assignment](docs/problemStatement.txt), trainer transcript, and initial thoughts: inputs.
- [Claude review](docs/claude-review.md): external review; current resolutions live in Decisions.
- [Shared project lessons](../common-folder/SOP/project-learnings.md): reusable architecture and delivery practices.

Research commands live only in [Research](docs/research.md#reproduce-the-research). Source snapshots and failed experiments are preserved; no paid model call or external write has been performed by the research scripts.


Workspace configuration is backend-only: `INVESTORPULSE_MCP_ENDPOINT`, `INVESTORPULSE_MCP_TOKEN`, `INVESTORPULSE_DOCS_DOCUMENT_ID`, optional `INVESTORPULSE_DOCS_TAB_ID`, and `INVESTORPULSE_GMAIL_RECIPIENTS`. Keep `INVESTORPULSE_EFFECTS_ENABLED=0` until remote Google authorization, server feature gates/allowlists and exact action approval are ready. The existing `mcp-server-learning` server remains a separate service; local Google consent does not provision its Railway credential store.
