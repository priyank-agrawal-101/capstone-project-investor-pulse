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
| [Evaluation / evals report](docs/evaluation.md) | Golden/adversarial/edge cases, metrics, actual results, required checks and submitted Markdown report |
| [Decisions](docs/decisions.md) | Claude-review dispositions and material changes |
| Project history | Short conversation/build highlights and important learnings |
| [Source manifest](docs/source-manifest/README.md) | Official URL inventory and acquisition provenance |

## Current status

| Area | State |
| --- | --- |
| Publication | Published public GitHub submission snapshot. Repository: [capstone-project-investor-pulse](https://github.com/priyank-agrawal-101/capstone-project-investor-pulse). Vercel deployment will be performed manually; unresolved work remains documented. |
| Product / architecture / UX | Updated for six screens, direct hero submission, public published pulse and shared Reviewer Mode |
| P0 audit / preflight | Coverage audit implemented and generated; local runtime/checkpoint and storage recovery verified. Provider, authenticated MCP, hosting acceptance and seed-use gates remain explicit independent blockers. [Evidence](data/audits/p0-20261220-verified/README.md) |
| P1.1 official acquisition | Executed with immutable official snapshots, dated identity/expense joins, Groww SID/KIM/addenda and additional Help/education candidates. HDFC primary documents and candidate qualification remain pending. [Evidence](data/acquisition/p1-20261220-verified/README.md) |
| P1.2 extraction / normalization | Implemented and executed locally: structural HTML/PDF passages, decimal facts with availability/conditions, unique identities, document/addendum references and explicit quarantine/conflicts. All records remain pending admission. [Evidence](data/preparation/p12-20261220-final/README.md) |
| Data research | Sources/expense labels checked; new PDF/channel/contact references captured with scope limits |
| Seed activation | Privacy/context and reuse review required before backend import |
| P1.3 corpus / P1.4 services | Implemented and activated a conservatively reviewed local subset: 90 dated NAV/BER/TER facts across 30 schemes and one complete UPI AutoPay procedure. Immutable builds, scoped indexes, exact review, source retirement and durable question/import checks verified. Remaining terms, education and support are explicit gaps. [Evidence](data/admission/p13-p14-20261220-final/README.md) |
| Application | Next.js screens (homepage includes a reviewer-admitted myth/fact slider) and FastAPI/SQLite foundation implemented; source admission, typed/excerpt answers, private edits/handoff, reviewed imports and pulse publication |
| P2 evidence / response workflows | Four typed evidence tools, Orchestrator/RAG/Reviewer, bounded repair, durable LangGraph checkpoints, shared budgets/fencing, source-specific automatic release and usage reporting implemented. Azure OpenAI primary and Groq fallback capability verified; the live generated family qualifies on the tested official source. Real approved-explainer reuse awaits P3. [Evidence](data/evals/p2-20261220-release/README.md) |
| Live UI integration | **Unresolved — user deferred debugging.** The real browser journey submits and opens saved chat, but did not display the answer. Backend/model tests do not qualify this G05 journey. [Record](data/evals/p2-20261220-release/verification.json) |
| Evaluation | P2 software and live-role/source-family checks recorded with preserved failures, source/token/timing identities and narrowed-corpus gaps. Live UI, held-out/broad assembled-system, independent and hosted qualification remain incomplete. [Evidence](data/evals/p2-20261220-release/README.md) |
| MCP | Live operations disabled; authenticated integration/reconciliation acceptance remains pending |
| Deployment | Manual Vercel deployment next; frontend root is `frontend`. Full API behavior also requires a hosted backend. Hosted acceptance is not claimed. |

**Next work:** implement [P3 reviewed feedback, weekly evidence and approved knowledge](docs/implementation-plan.md#p3--weekly-evidence-recurrence-and-approved-reuse). Keep the user-deferred saved-chat display issue open for the local G05/P4 gate. Broader sources, held-out retrieval, real approved-explainer reuse, authenticated MCP and hosting remain independent acceptance work; excluded terms and dates stay unused.

Create missing evals during implementation. [P4](docs/implementation-plan.md#p4--local-acceptance-ui-improvements-deployment-and-submission) orders assembled local testing → UI improvements and regression → integration acceptance → authorized Railway/Vercel deployment → hosted verification and the final [submission artifacts](docs/product-brief.md#release-1-submission-deliverables).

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
- Publish a reviewed weekly draft to make it visible publicly. Google actions remain unavailable pending MCP integration.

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

These commands make bounded live calls and retain previous runs. Successful checks update private capability receipts; the eval uses isolated questions/checkpoints and the shared account ledger. Generated release requires its source/family qualification receipt and `INVESTORPULSE_GENERATED_FAMILY_QUALIFIED=1`. Restart the backend after configuration changes. Reads, builds, imports and handoff make no model calls; source exclusions remain enforced.

## Deploy the frontend manually on Vercel

1. Open [Vercel New Project](https://vercel.com/new), import `priyank-agrawal-101/capstone-project-investor-pulse`, and use project name `capstone-project-investor-pulse`.
2. Set **Root Directory** to `frontend`, **Framework Preset** to Next.js, **Node.js Version** to 22.x, **Install Command** to `npm ci`, and **Build Command** to `npm run build`. Keep the default output directory.
3. Add these server-side environment variables from the existing local `.env`: `INVESTORPULSE_PROXY_TOKEN`, `INVESTORPULSE_SESSION_SECRET`, `INVESTORPULSE_REVIEWER_USERNAME`, and `INVESTORPULSE_REVIEWER_PASSWORD`. Do not use `NEXT_PUBLIC_` names or add Azure/Groq keys to the frontend.
4. Set `INVESTORPULSE_BACKEND_URL` to the deployed backend's HTTPS origin when available. A localhost URL will not connect Vercel to your computer. Vercel deploys the frontend; the Python/SQLite backend needs separate hosting, as described in [Architecture](docs/architecture.md#2-deployment-and-trust-boundaries).
5. Click **Deploy**, copy the production URL for submission, and check the homepage/About pages. Without a hosted backend this is a frontend preview; question, knowledge and reviewer API flows are unavailable. The saved-chat display issue also remains unresolved.

Future pushes to `main` can redeploy the connected Vercel project. The submission links do not imply completion of P3 or hosted acceptance.

## Verify

```sh
backend/.venv/bin/python -m pytest -c backend/pyproject.toml backend/tests -q
npm --prefix frontend run typecheck
npm --prefix frontend run build
npm --prefix frontend exec -- playwright install chromium
npm --prefix frontend run test:e2e
```

Browser tests expect the local app to be running. They use labelled response fixtures; API tests use isolated stores. [Evaluation](docs/evaluation.md) owns results and limitations.

Generate/check frontend contracts with `npm --prefix frontend run contracts` while the backend is running. Railway can use `backend/Dockerfile` with project-root build context and a persistent `/data` volume. Vercel uses `frontend` as root; configure the backend URL and matching proxy/session/reviewer secrets server-side. Hosting is not claimed verified.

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
