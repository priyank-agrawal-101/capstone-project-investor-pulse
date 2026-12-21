# Deployment and recovery

Runtime contracts live in [Architecture](architecture.md); measured acceptance lives in [Evaluation](evaluation.md). Deploy only an explicitly authorized, tested release.

## Topology and configuration

| Component | Configuration |
| --- | --- |
| Railway backend | One Python API process with managed workers, Docker build from repository root |
| Infrastructure | [`.railway/railway.ts`](../.railway/railway.ts), locked root Railway SDK, unmanaged server variables |
| Persistent volume | Existing 5,000 MB us-west2 volume mounted at `/data`; preserve its identity |
| Application stores | `/data/investorpulse/app.sqlite`, `checkpoints.sqlite`, `provider-usage.sqlite` |
| Health and restart | `/readyz`, one replica, bounded failure restarts |
| Vercel frontend | `frontend` root, Node 22, `npm ci`, `npm run build` |
| Workspace MCP | Separate service/credential store; independent Google authorization and reconciliation |

`railway.json` remains a portable candidate/image input. Production infrastructure is managed by IaC, not legacy Config as Code. Keep one scheduler/worker topology; do not add another cron process or overlapping volume users.

## Prepare and deploy

1. Pass the affected software, retrieval, provider and UI gates. Review private-file and secret exclusions.
2. Freeze an allowlisted candidate with matching backend/frontend code and public source assets:

   ```sh
   backend/.venv/bin/python scripts/prepare_deployment.py --write-dockerignore
   backend/.venv/bin/python scripts/prepare_deployment.py --output-name release-candidate
   ```

3. Use exact existing project, environment and service IDs. Do not deploy the raw workspace or create replacement projects accidentally.
4. Inspect infrastructure changes before applying a pinned plan:

   ```sh
   npm ci
   railway config plan --file .railway/railway.ts --project <project-id> --environment production --out <private-plan>
   railway config apply --plan <private-plan> --project <project-id> --environment production --yes
   ```

5. Preserve the volume/mount and unmanaged variables. Missing volume declarations can detach storage; resolve the plan rather than approving destructive changes.
6. Deploy the matching authorized Git revision or frozen context. Wait for actual readiness; upload/build success alone is insufficient.
7. Install matching capability/generated-family receipts before enabling model families. Keep effects disabled through recovery and target qualification.
8. Verify no infrastructure drift, actual origins, source identity and saved-state persistence.

Source decisions on an existing volume use protected corpus APIs. Do not replace the live database with a local evaluation store or silently reapprove artifacts.

## Server settings

Use [.env.example](../.env.example) as the configuration reference. Provider/MCP secrets remain backend-only.

| Frontend server setting | Requirement |
| --- | --- |
| `INVESTORPULSE_BACKEND_URL` | Exact reachable Railway HTTPS origin |
| `INVESTORPULSE_PROXY_TOKEN` | Matches the backend credential |
| `INVESTORPULSE_SESSION_SECRET` | Strong and stable across redeploys |
| `INVESTORPULSE_REVIEWER_USERNAME` / `INVESTORPULSE_REVIEWER_PASSWORD` | Shared reviewer credentials; never client-visible |

Environment changes require a new deployment. Use no `NEXT_PUBLIC_` secret names. New stores import source candidates without automatic approval or activation.

## Scheduled operation

Register NAV/review-fetch jobs with their backend flags and persisted reviewer switches. Validate real due-key execution, pause enforcement, per-scheme freshness and duplicate prevention.

Review fetching creates private staging. Require full-file/privacy/context/source-use approval before import; quote reuse defaults off. Monday catch-up can require the week's approved receipt. Generation remains private until separate publication/activation decisions. New review weeks do not inherit approval from earlier files.

## Backup and restore

- Capture application, checkpoint and quota stores together using SQLite backup, accounting for active workers and the WAL.
- For live coordinated snapshots, acquire write locks across related idle stores and label that method accurately; do not claim workers were stopped.
- For offline transfer, verify maintenance command and process state before startup. A configuration file may not be applied automatically to a new service.
- Verify every backup hash and database integrity check. Keep files private and outside Git/images.
- Restore immutable backups into new, unused paths with no process using those copies. Never overwrite newer production history.

```sh
python -m investorpulse.deployment restore --source <private-backup> --target <unused-directory> --services-stopped
```

The flag is an operator assertion, not a process-stop command. Restore preserves terminal confirmed/rejected/stale effects, fences unfinished effects and creates a recovery marker blocking dispatch. Reconcile the separate MCP ledger and any post-backup actions before removing the marker.

## Hosted acceptance and rollback

Verify public screens, secure owner/reviewer sessions, saved sourced answers, denied access, published-only pulse projections, exact approvals and responsive layout on actual origins. Reads/reloads must create no new jobs, generation or effects.

Restart and compare corpus, questions/publications, imports, artifact versions, due keys, checkpoints and quotas. Use an isolated temporary service/volume for compatible-image rollback; verify actual current/prior/current images and stored replies, then remove the temporary resources. Retain unknown outcomes and both histories.

Disable affected families/schedules before recovery. A rollback never silently reapproves a stale reply or authorizes a Google write. [Operational evidence](../data/evals/pd02-20261221-final-ops/README.md) and [recovery evidence](../data/evals/pd02-20261221-recovery/README.md) record the tested scope.

## Google actions

Prepare separate exact Docs append and Gmail draft previews from eligible artifacts. Approve each destination/payload/version independently, then dispatch through the effect service. Confirm or reconcile the stored result; never blindly redispatch uncertainty. There is no email-send action in this release.
