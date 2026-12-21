# Connect with Human removal

[Verification](verification.json) records the user-approved scope change and software/build/browser checks. [Candidate](candidate.json) pins the refreshed public deployment package; the earlier P4.4 candidate is preserved. [Real-origin smoke checks](../no-human-20261221-local-origins/verification.json) use the new FastAPI candidate and production Next.js with isolated stores/credentials and no route fixtures.

The chat button/status, public promises and requested-help reviewer tab are removed. The backend has no handoff service/route, and its former public proxy path returns 404. Saved answers/evidence, automatic replies, reviewer exceptions/edits and official Groww resources remain. Legacy records are retained for persistence compatibility; old human-ticket UI/notices no longer promise a connection.

Backend tests: 149 passed. Frontend typecheck/build passed; 29 production browser cases passed and the explicitly configured live-corpus case was skipped. Current golden/edge scope is captured by [scope overrides](../../../evals/datasets/system-scope-overrides.json); original frozen datasets and previous results are unchanged. These are software/local checks, not new live semantic or hosted scores.

The new package is `.local/deployment/p44-20261221-no-human/context`. Reproduce software/browser checks using README commands and a new candidate/output name. No deployment, Google effect or private-data deletion occurred. [Deployment plan](../../../docs/deployment-plan.md) owns hosted execution.
