# P4.4 deployment preparation

[Verification](verification.json) records software, build, packaging/recovery checks, initial failures and external dependencies. [Candidate manifest](candidate.json) pins 225 public code/data/configuration files. [Real local-origin checks](../p44-20261221-local-origins/verification.json) exercised the actual FastAPI candidate and production Next.js server on isolated ports/stores with ephemeral credentials and no API route fixtures.

The complete private build context is `.local/deployment/p44-20261221-candidate/context`. It contains all four official preparations and their referenced immutable snapshots; no feedback seed, databases, credentials or private quote/artifact records enter the image. Fresh startup does not admit sources. Existing approved state must travel through the controlled backend recovery path.

Reproduce with a new name:

```sh
backend/.venv/bin/python -m pytest -c backend/pyproject.toml backend/tests -q
npm --prefix frontend run typecheck
npm --prefix frontend run build
backend/.venv/bin/python scripts/prepare_deployment.py --output-name p44-next --evidence data/evals/home-nav-20261221-verified/verification.json --evidence data/evals/p43-20261221-final-accepted/verification.json
```

[Deployment plan](../../../docs/deployment-plan.md) owns image build, Railway/Vercel setup, private backup/restore, hosted runner and rollback commands. Docker was unavailable; no image build or deployment occurred. Hosted acceptance, actual persistence/schedule recovery, full connected journeys and independently approved Google effects remain unexecuted. Local smoke checks and prior provider/evaluation receipts do not complete these gates.
