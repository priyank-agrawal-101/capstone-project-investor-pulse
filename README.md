# InvestorPulse

**Your questions, answered and sourced.**

An independent application that answers supported mutual-fund/Groww questions from official evidence and turns reviewed app feedback into weekly product insights. Eligible replies pass automated checks; uncertain cases enter protected review. Approved explainers connect the two loops through later reuse.

[Open the app](https://capstone-investment-pulse.vercel.app) · [Repository](https://github.com/priyank-agrawal-101/capstone-project-investor-pulse) · [Evaluation report](docs/evaluation.md#submitted-evals-report) · [Source manifest](docs/source-manifest/README.md)

## Review guide

| Document | Purpose |
| --- | --- |
| [Problem statement](docs/problemStatement.md) | Problem, users and connected solution |
| [Product brief](docs/product-brief.md) | Scope, requirement IDs and submission deliverables |
| [Architecture](docs/architecture.md) | Components, workflows, state and API boundaries |
| [Research](docs/research.md) | Source eligibility, preparation and review-data policy |
| [Evaluation](docs/evaluation.md) | Actual results, methods, claim audit and limitations |
| [Deployment](docs/deployment-plan.md) | Configuration, persistent stores and recovery |
| [Implementation plan](docs/implementation-plan.md) | Delivery gates and remaining work |
| [UX](docs/ux-design.md) / [Positioning](docs/product-positioning.md) | Screens, states, accessibility and product voice |
| [Safety](docs/safety-and-security.md) / [Efficiency](docs/app-efficiency.md) | Hard controls, modular design and execution budgets |
| [Decisions](docs/decisions.md) / [Feature scope](docs/feature-request.md) | Active choices and deferred capabilities |

## Current status

- The Git-connected Railway backend and Vercel frontend are deployed. Qualified generated answers and deterministic schedules are enabled.
- Reviewed official evidence supports fund facts, selected scheme terms and general support procedures. HDFC primary crawling is excluded; AMFI HDFC facts remain available.
- Public weekly reports and approved AutoPay/BER/TER knowledge are available. Future review files still need exact approval before import and AI use.
- Saved ownership, publication, restart and compatible-image recovery are verified. Google effects are disabled; configured-target action qualification is recorded separately.
- Presentation/video and final submission links remain. A real newer-date NAV advance is still to be observed; conflicting/unavailable fields stay explicit limitations.

[Evaluation](docs/evaluation.md) owns scores and acceptance limits. The app provides facts, not investment advice, transactions or account diagnosis. Connect with Human and email sending are outside Release 1.

## Run locally

Requires Python 3.13 and Node 22. From this directory:

```sh
python3.13 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt -c backend/requirements.lock
npm --prefix frontend ci
python3.13 scripts/dev.py
```

Open `http://localhost:3000`; the backend uses port 8020. The launcher creates strong local secrets in the ignored `.env`. Read shared reviewer credentials locally; never publish that file.

Fresh stores import prepared source candidates without automatic admission. Reviewer Mode provides source review/build/activation, full-file staging/import, weekly generation/publication, explainer activation and separate action previews. Reads and exports do not generate AI work or effects.

## Provider configuration

Use [.env.example](.env.example) for server settings. Preserve existing proxy/session/reviewer secrets.

- Azure uses `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT` and `AZURE_OPENAI_DEPLOYMENT`; the deployment selects API requests. V1 endpoints are detected automatically; versioned endpoints use the configured API version.
- Groq requires separate credentials, capability verification and explicit fallback enablement.
- Model execution requires verified capability and an explicit allowance. Daily limits can be zero, positive or explicitly unlimited; [parent execution budgets](docs/app-efficiency.md#execution-budgets) still apply.
- Generated-family activation requires matching code/provider/policy/source qualification. Configuration alone cannot bypass the release gate.

## Verify

```sh
backend/.venv/bin/python -m pytest -c backend/pyproject.toml backend/tests -q
npm --prefix frontend run typecheck
npm --prefix frontend run build
npm --prefix frontend exec -- playwright install chromium
npm --prefix frontend run test:e2e
```

Browser tests expect the local app. Fixtures, live provider checks and hosted results are separate. Generate frontend API contracts with `npm --prefix frontend run contracts` while the backend is running.

Use [Evaluation](docs/evaluation.md#reproduce) for dataset/receipt-based reproduction and new output names. Live switches explicitly enable paid checks; no test run automatically publishes content or approves Google actions.

## Deploy and contribute

[Deployment](docs/deployment-plan.md) defines exact targets, allowlisted packaging, persistent-volume configuration, matching frontend/backend releases and conservative recovery. Provider/MCP credentials stay backend-only; Google authorization is managed by the separate Workspace service.

[AGENTS.md](AGENTS.md) owns contributor boundaries. The [original assignment](docs/problemStatement.txt) is a reference; the product brief defines accepted adaptations. Detailed source snapshots and evaluation artifacts remain available through Research and Evaluation without duplicating their history here.
