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
| Publication | Public [GitHub repository](https://github.com/priyank-agrawal-101/capstone-project-investor-pulse). Reviewed PD02 code, official sources and evaluation evidence are synchronized through the existing Railway/Vercel connections; private review files, credentials and stores remain excluded. |
| Product / architecture / UX | Six public screens and guided Reviewer Mode: Start here, weekly steps, questions, sources/answers and Google previews; schedules under Advanced tools |
| P0 audit / preflight | Coverage audit implemented and generated; local runtime/checkpoint and storage recovery verified. Provider, authenticated MCP, hosting acceptance and seed-use gates remain explicit independent blockers. [Evidence](data/audits/p0-20261220-verified/README.md) |
| P1.1 official acquisition | Immutable official snapshots and exact Groww document projections are admitted. HDFC primary evidence is excluded by user instruction; AMFI HDFC NAV/BER/TER remain available. Saved dated sources and conflicts are recorded in [dispositions](data/evals/pd02-20261221-source-dispositions/README.md). |
| P1.2 extraction / normalization | Implemented and executed locally: structural HTML/PDF passages, decimal facts with availability/conditions, unique identities, document/addendum references and explicit quarantine/conflicts. Original preparation dispositions are preserved; subsequent admission is recorded below. [Evidence](data/preparation/p12-20261220-final/README.md) |
| Data research | Sources/expense labels checked; new PDF/channel/contact references captured with scope limits |
| Seed activation | User cleared internal AI analysis and public quote reuse; 830 private Google Play reviews for 7–13 December imported with checked source/hash/count. Denied, duplicate and restart cases verified. [Evidence](data/evals/p3-20261221-review-ready/README.md) |
| P1.3 corpus / P1.4 services | Implemented and activated a conservatively reviewed local subset: 90 dated NAV/BER/TER facts across 30 schemes and one complete UPI AutoPay procedure. Immutable builds, scoped indexes, exact review, source retirement and durable question/import checks verified. P3 additionally admitted two exact official context spans with preserved provenance; PD01 expands support and exact AMC terms below; unresolved primary terms remain gaps. [Initial evidence](data/admission/p13-p14-20261220-final/README.md) / [P3 provenance](docs/source-manifest/README.md#p3-exact-context-admissions) |
| PD01 source coverage / deployment | Reviewed Groww minima/SIP/exit projections and routing fixes are deployed; 145 evidence candidates, 38 locally used URLs with hosted hash parity. Raw frozen 12/18, original eligible 12/14, user-scoped applicable 12/12; held-out strict 61/64 and separately reviewed 64/64. Sixteen live generated cases/30 claims pass qualification; initial hosted generated probes 2/3 plus a separately passing redemption recheck remain recorded. HDFC primary crawling is excluded. [Current report](docs/evaluation.md#submitted-evals-report). |
| P3 weekly / approved knowledge | Original 830-row partial public week retained. Exact user-approved 729-row import completed a real Monday cycle: 19 batches, zero failed batches, 136 words/three quotes, then exact approved publication. AutoPay version 3 and corrected BER/TER version 4 are active; later BER/TER reuse takes zero model calls. No recurrence signal was invented for the new week. [Evidence](data/evals/pd02-20261221-hosted-verified/README.md). |
| Application | Next.js screens (homepage includes dated NAV snapshots and a reviewer-admitted myth/fact slider) and FastAPI/SQLite foundation implemented; source admission, typed/excerpt answers, private reviewer edits, reviewed imports and pulse publication |
| Investor handoff | Connect with Human deferred by user decision; button/status, public promises and API removed. Saved questions/evidence, official help and protected reviewer exceptions remain. [Evidence](data/evals/no-human-20261221-verified/README.md) |
| P2 evidence / response workflows | Four typed tools and Orchestrator/RAG/Reviewer retain durable checkpoints, budgets/fencing and source-specific automatic release. The current Azure generated family is qualified against 16 live cases/30 independent audited claims and exact code/profile/source hashes. One bounded grounding/shape repair retains hard numeric checks; invalid candidates are not echoed or persisted. Groq fallback is disabled/unqualified. [Qualification](data/evals/pd02-20261221-qualified-v4/README.md). |
| Live UI integration | **Resolved locally.** Anonymous ownership now starts on the page response; public reads cannot replace it. Real production typed/generated answers, citations, reload, delayed/failed reads and ownership denial passed with exact submission/job/publication counts. [Evidence](data/evals/p2-20261221-display-verified/README.md) |
| P4.1 local acceptance | Fresh whole-app review covers backend/research, production browser fixtures, actual isolated answer/reuse/approval state, live generated claims and hosted screens/session checks. Core checks pass, but fresh live weekly synthesis failed safely after its repair and new scheduler/import contracts fail. Original runs and failures remain preserved; full acceptance is incomplete. [Latest review](data/evals/app-review-20261221-verified/README.md) |
| Scheduler / review staging | Corrected and deployed. Full-file review, explicit quote opt-in, atomic import/decision, claim/base fencing, bounded recovery and IST boundaries verified. Real completed-week fetch → exact user-approved 729-row import → Monday synthesis → exact publication passed. NAV live read found no newer values and retained existing facts. [Hosted evidence](data/evals/pd02-20261221-hosted-verified/README.md). |
| P4.2 usability | Question-first chat and simpler navigation/library/report implemented. Routine fund selection removed; exit-load definition paraphrases, including “what does exit load means,” use admitted education independently of a previous fund choice. Rates retain scheme clarification. [Routing regression](data/evals/p44-20261221-exit-definition-fix/README.md). Two clickable examples fill each composer; homepage offers exit-load meaning and the latest reviewed NAV, while chat offers exit-load meaning and AutoPay. Hero columns align at the top and the mobile input uses full width. Ask submits explicitly. [Starter UI checks](data/evals/p44-20261221-question-starters/README.md) / [Hero and NAV checks](data/evals/p44-20261221-hero-nav/README.md). Reduced-motion-aware Motion, saved-question/keyboard recovery and desktop/mobile/zoom checks verified. [Evidence](data/evals/p42-20261221-verified/README.md) |
| P4.3 MCP / effects | **Independent Google qualification completed for the configured targets.** Encrypted authorization provisioned on the separate MCP volume; Docs/compose scopes, Doc/tab access and internal-recipient allowlist verified. The restored unapproved preview was reconciled from the hash-verified backup, app events and full remote ledger, then rejected; the recovery marker is cleared. Two separately user-approved exact actions confirmed: one Docs append and one Gmail draft, with no email sent. App replays preserved IDs/hashes and added no duplicate operation. The refusal-code mapping fix is included in the current published/deployed baseline. This review performed no new Google effect. [Evidence](data/evals/p43-20261221-google-qualified/README.md) |
| P4.4 deployment | Railway/Vercel run PD02 candidate `48f2edcc…`; the existing production volume is retained. Generated family qualified/active; Google effects disabled. Real [restore and compatible-image rollback](data/evals/pd02-20261221-recovery/README.md) passed on an isolated temporary service/volume, later removed. [Railway IaC and restart](data/evals/pd02-20261221-final-ops/README.md) preserve the production volume/state; schedules are enabled and future review weeks still await exact approval. |
| P4.5 evals report / submission | [Canonical Markdown report](docs/evaluation.md#submitted-evals-report) and [metrics/fifteen-claim audit](data/evals/pd02-20261221-submission-report/README.md) are generated. 263 backend tests, 38 research tests, 37 browser passes/one optional skip; frozen raw 12/18, strict held-out 61/64, reviewed labels 64/64, 38 used URLs, 30 audited generated claims. PPT, five-minute video and final six-link check remain last. |

**Next work:** Finish PPT and five-minute video, then the final six-link submission check. Git/IaC/restart acceptance is [recorded](data/evals/pd02-20261221-final-ops/README.md). Observe a real newer-date NAV advancement; unknown/conflicting terms remain justified source limitations. HDFC primary work is excluded. Exact Google actions remain separately approved; Connect with Human and Gmail sending are deferred/out of scope.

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
- The local store contains the reviewed P1 subset. Reviewer Mode opens **Start here**, which explains each task and offers continuation of a recent private report.
- **Weekly reports → Review feedback:** choose the completed IST week, select fetched feedback or upload a CSV (`date,rating,text`, optional `review_id`/`quote_eligible`), stage it privately, inspect the saved file, and approve privacy/context and source permissions. Public quote reuse is optional and off by default. Seed preparation alone does not authorize import or public reuse.
- **Create draft → Review & publish:** rule-based analysis makes no model calls; verified model mode is explicit under Analysis options. Reopen/refresh saved jobs without generation, inspect exact quotes/context and counts, then confirm both publication checks. A pending draft preserves the prior public report.
- **Questions:** check the exception and existing answer, save a private draft, review its saved preview, then publish. Unsaved changes block approval of the older saved draft.
- **Sources & answers:** choose official-source review, library-entry review, or reusable-answer review. Approve exact source evidence, prepare a library version, inspect coverage and activate it separately. Uncertain content stays excluded; fresh stores do not activate candidates automatically. Reusable answers require their own evidence/excerpt checks.
- **Google previews:** prepare separate document-update/email-draft previews from published reports. Each action retains its own exact approval and capability gates. The screen does not dispatch actions or send email.
- **Advanced tools:** inspect schedule health and explicitly pause/resume or confirm run now. The protected `/internal/weekly-schedule` API retains stored Monday 09:00 IST catchup configuration; scheduling starts disabled on fresh stores.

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
