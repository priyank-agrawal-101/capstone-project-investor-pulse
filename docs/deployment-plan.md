# Final deployment plan

Release 1 · Railway backend and Vercel frontend · 21 December 2026

This document owns operational deployment, state transfer, hosted verification and rollback commands. Current production infrastructure is owned by [`.railway/railway.ts`](../.railway/railway.ts) with the locked root Railway SDK; variables remain unmanaged and the existing volume/mount are explicit. `railway.json` remains a portable candidate/image input, not the current production configuration authority. [Implementation plan P4.4](implementation-plan.md#p44--deploy-the-locally-verified-candidate-and-verify-hosting) owns the delivery gate; [Architecture](architecture.md#2-deployment-and-trust-boundaries) owns topology and trust boundaries. Current deployment status belongs in [README](../README.md#current-status); measured checks belong in [Evaluation](evaluation.md).

## Deployment input and release scope

Use the reviewed PD01 package **`.local/pd01-rollout/source/.local/deployment/pd01-rollout-final/context`** for this rollout. [The deployed candidate](../data/evals/pd01-20261221-hosted/candidate.json) pins the published baseline plus the PD01 code/source overlays; unrelated local features were excluded. Docker generates the same candidate manifest from these public inputs. Preserve earlier hero/NAV, no-human and Git-build packages. Further changes require a new package identity and affected checks. This rollout used the explicitly authorized Railway/Vercel CLI paths; the same reviewed PD01 source is now included in the Git revision for subsequent Git builds.

The release includes sourced investor answers and saved questions, the published Weekly Pulse dashboard, protected reviewer exceptions/edits/imports, and separately approved Docs append/Gmail draft actions. **Connect with Human and email sending are unavailable.** Gmail draft creation is not delivery. Only admitted source/response families may answer; remaining [PD01 primary-source gaps](implementation-plan.md#postdeployment-fixes) remain explicit.

Use Railway for the Python API, managed loops and persistent stores; Vercel for the Next.js frontend/server proxy. The existing Workspace MCP service remains separate. Keep its Google authorization/operation ledger outside the capstone image.

## Next actions in execution order

| Order | Action | Completion evidence |
| --- | --- | --- |
| 1 | Confirm the Railway project/service and Vercel project/domain, then explicitly authorize the corresponding deployments. Authorize Git synchronization separately if using Git-based deployment | Exact targets and publication scope; no implicit permission to send email or approve Google actions |
| 2 | Verify candidate identity and build its Docker image. Use a local Docker-capable host, or Railway's managed Docker build after authorization | Successful build, image/base-image identity and candidate deployment/build logs |
| 3 | Mount `/data` and perform the controlled private-state transfer while both source workers and the target API are stopped | Integrity-checked app/checkpoint/quota backup, restored active source/artifact identities and recovery marker; private records stay outside images/Git |
| 4 | Start the Railway application with the pinned configuration, one replica and live effects disabled | Exact candidate in `/healthz`, `/readyz` success, one managed process, verified volume paths and independent provider capabilities |
| 5 | Deploy the matching frontend on Vercel; configure the Railway HTTPS origin and proxy/session/reviewer secrets | Production frontend URL, matching frontend revision and working server proxy; secure stable cookies |
| 6 | Run hosted smoke/question/reviewer checks, then restart/redeploy and complete private state/schedule/rollback comparisons | Actual hosted receipts, saved-answer/ownership checks, public-only pulse projection and before/after state evidence |
| 7 | Provision/verify the separate MCP service and real targets; review and approve each desired Docs append or Gmail draft independently | Exact preview/approval, one confirmed effect or honestly recorded blocker/unknown outcome; no Gmail send |
| 8 | Append hosted results and final URLs to Evaluation/README; complete the deferred PD01 qualification, then finalize P4.5 | Reconciled release evidence and submission artifacts; remaining coverage/capability gaps stay explicit |

**Immediate action:** confirm the hosting targets and publication authorization. A local Docker build can be completed before publication if Docker is available; Railway can build the same frozen context remotely after authorization. Account access, volume-transfer capability and target configuration must be checked at execution, rather than inferred from an installed CLI. This plan does not deploy anything.

## Prepare the candidate

Work locally until the user explicitly authorizes publication, as required by [AGENTS.md](../AGENTS.md). Preparation commands neither publish nor make model/Google calls.

1. Run backend tests and frontend typecheck/build against the proposed candidate. Preserve local acceptance, UI and integration evidence under their original names. Deferred coverage stays subject to [PostDeployment Fixes](implementation-plan.md#postdeployment-fixes).
2. Use the existing frozen package for this release. Only after further application changes, freeze a new package using the reviewed [asset inventory](../deploy/assets.json):

   ```sh
   backend/.venv/bin/python scripts/prepare_deployment.py --output-name p44-followup --evidence data/evals/no-human-20261221-verified/verification.json
   ```

   For a changed follow-up candidate, the output is `.local/deployment/p44-followup/context` plus a SHA-256 candidate manifest. It contains locked dependencies, backend code, matching frontend code/configuration, five public research files, the selected preparation receipts/outputs and their hash-verified official snapshots. It excludes private feedback, databases, `.env`, provider receipts, logs and evaluation sessions. Existing output names are rejected. Receipt hashes and code/data hashes are checked before packaging; startup verifies image code/data against the manifest.
3. Build the selected context using `backend/Dockerfile`; these commands target the current no-human candidate:

   ```sh
   docker build --file .local/deployment/p44-20261221-hero-nav-final/context/backend/Dockerfile --tag investorpulse:p44-no-human .local/deployment/p44-20261221-hero-nav-final/context
   docker image inspect investorpulse:p44-no-human
   ```

   Record the image digest, resolved Python base-image digest and installed dependency versions with the candidate evidence. The Python 3.13 base tag alone is not an immutable image identity. The Dockerfile runs the preparation command itself, then copies only the checked public context into the final image. `.dockerignore` denies files by default and admits exact public data plus code/configuration. Do not relax that input allowlist or copy private state into the image.
4. Test the resulting image with an isolated mounted `/data` volume and a strong proxy credential. Check `/readyz`, startup candidate identity in `/healthz`, source imports, migrations and single-process worker behavior. Record evidence for each new candidate; packaging never grants admission or pulse/explainer/action approval.

Candidate hashes identify code/data/configuration. Model capability/family receipts and private active-state identities are additional rollout inputs; changing them requires appropriate qualification and an updated evidence record. A linked prior evaluation is provenance, not proof that every changed byte was previously tested.

## Git build preparation and reconnect

The Docker `prepare` stage validates preparation/snapshot hashes and creates the candidate using `scripts/prepare_deployment.py`. The runtime stage copies only its public backend code/data/manifest. Builds require no application/provider/Google credentials and never create admissions or run a model. The Python base image is pinned to the previously verified digest. Existing private state remains on `/data`.

When changing the public asset inventory or snapshot paths, regenerate the Docker input allowlist before packaging/publishing:

```sh
backend/.venv/bin/python scripts/prepare_deployment.py --write-dockerignore
backend/.venv/bin/python scripts/prepare_deployment.py --output-name git-next
```

A stale allowlist fails closed. New code files within the allowed source directories are included; caches, environment files, databases, CSV exports and unrelated data are excluded. A prepared context can also be built through the same Dockerfile and generates the same candidate identity as the corresponding Git checkout.

The existing Railway service is now connected to `main`. Commit `32ad1df` produced successful Git deployment `4c946c62-e9a0-4c95-9108-7bf83f48ef1e`, with the same candidate and image as the verified checkout build. Vercel production is also Ready. [Hosted checks](../data/evals/p44-20261221-git-connected/verification.json) passed all eleven selected read/session/recovery cases; remaining acceptance gates stay explicit. No new variables or database restore were required. Future pushes use the preparation stage automatically.

If the source is disconnected again, reconnect the same service with:

```sh
railway service source connect --repo priyank-agrawal-101/capstone-project-investor-pulse --branch main --project 295f3da3-40c9-4c28-90b0-bd411a52a93e --service e7054fda-baa7-4103-8151-5554e65529fa --environment production --json
```

Keep `RAILWAY_DOCKERFILE_PATH=backend/Dockerfile`, `python -m investorpulse.serve`, `/readyz`, port 8020, one replica and the existing `/data` volume. Reconnection is not another database restore: preserve the live stores and qualified receipts. Verify the actual Git-triggered build, candidate identity, public frontend, saved ownership/evidence, and disabled Google effects after reconnecting. Never overwrite the volume or silently reapprove source/artifact/action records.

## Railway configuration

For scripted private-volume transfers, pass the exact `--volume` ID to `railway volume files`; non-interactive transfer also requires an unlocked registered SSH key. Keep backup files private. The observed CLI `environment edit` did not apply start/health settings, so those settings were applied in the Railway UI and verified through deployment metadata. During future maintenance, use one consistent startup/health mode: `sleep infinity` requires no HTTP healthcheck; a health-only maintenance process requires its own matching endpoint. Avoid combining sleep with `/readyz`.


Use the package context as the service root. [railway.json](../railway.json) sets the Dockerfile, `python -m investorpulse.serve`, `/readyz`, startup timeout, one replica and bounded failure restarts. `serve` reads Railway `PORT`, binds `0.0.0.0` and starts one Uvicorn process; its lifespan manages response, weekly and effect loops. Do not add a separate worker, scheduler, multiple Uvicorn workers or horizontal replicas. Mount the persistent volume at `/data`; disable overlapping deployments for this single-volume service.

| Backend setting | Value / handling |
| --- | --- |
| `INVESTORPULSE_DB_PATH` | `/data/investorpulse/app.sqlite` |
| `INVESTORPULSE_CHECKPOINT_PATH` | `/data/investorpulse/checkpoints.sqlite` |
| `INVESTORPULSE_QUOTA_PATH` | `/data/investorpulse/provider-usage.sqlite` |
| `INVESTORPULSE_CANDIDATE_PATH` | `/app/deploy/candidate.json`, set by the image |
| `INVESTORPULSE_EXTRA_PREPARATION_PATHS` | P3/P4 and both PD01 preparation directories, set by the image; initial P1 preparation uses the application default |
| `INVESTORPULSE_PROXY_TOKEN` | Strong server-only credential, identical to Vercel's proxy token |
| Provider fields | Existing verified Azure/Groq configuration; follow [.env.example](../.env.example) and [efficiency budgets](app-efficiency.md#initial-execution-budgets) |
| Capability/family receipts | Private files beside the app database, or explicit receipt paths; verify profile/source identities before enabling generated release |
| `INVESTORPULSE_DISABLED_FAMILIES` | Disable unqualified families using the supported policy names |
| Workspace fields | MCP endpoint/token and configured targets, backend only |
| `INVESTORPULSE_EFFECTS_ENABLED` | Keep `0` through state transfer and until remote history, target access, feature gates and separate exact action approvals are verified |

After target selection and publication authorization, upload only the frozen context. The installed Railway CLI supports a path used as the archive root:

```sh
railway up .local/deployment/p44-20261221-hero-nav-final/context --path-as-root --project YOUR_PROJECT_ID --service YOUR_SERVICE --environment production
```

The backend now supports Git builds through its preparation stage. The updated Dockerfile, preparer and generated `.dockerignore` are published, and the existing service is connected to the same GitHub repository on `main`. Keep the repository root as the Railway build context, `backend/Dockerfile` as its Dockerfile, and the existing volume, secrets and runtime settings. Vercel can stay Git-connected to the same repository with `frontend` as its project root.

Run this only with explicit target IDs and the appropriate startup mode. For the first stateful rollout, configure and verify maintenance mode before the upload; then restore the pinned production configuration after state transfer. Do not run `railway up` from the raw workspace. Do not use automatic project creation/default selection for the release. Preserve build/deployment identifiers and wait for actual readiness; upload success alone is insufficient.

`/healthz` is a no-generation liveness/candidate/capability summary. `/readyz` checks storage and all managed loops; provider/MCP access remains an independent capability check. Worker startup is not inferred from constructing the app. Neither endpoint submits a question or calls a provider.

## Private state transfer and recovery

A fresh image imports public candidates only. To retain the exact reviewed local corpus, cleared feedback, existing questions, approved artifacts, recurrence and action history, transfer the private stores through a controlled backend volume path. Never add them to the image, Git, Vercel assets or public evaluation outputs.

1. Verify the private transfer mechanism before any source outage. Prepare the target for maintenance **before its first API start**: mount `/data`, use a temporary startup command such as `sleep infinity`, and disable the application health check during this maintenance deployment. Verify that Railway applies those settings and that no app/weekly/effect worker is running. This temporary configuration is not an accepted application deployment. Config-as-code can override dashboard settings: use an explicit temporary maintenance configuration if needed, and verify the actual process/health-check behavior. Starting the API first would create `/data/investorpulse`, which the restore command correctly refuses to overwrite. Then stop all processes using the source stores. Coordinate API, response, weekly, effect and any live-eval processes; their shared quota ledger is part of the snapshot. Keep the maintenance container available for transfer/restore while its application workers remain stopped. `--services-stopped` is an operator assertion and does not stop processes for you.
2. Back up all three SQLite databases using SQLite's supported backup API, including WAL content:

   ```sh
   PYTHONPATH=backend/src backend/.venv/bin/python -m investorpulse.deployment backup --source .local --target .local/backups/p44-initial --services-stopped
   ```

   The new private directory contains integrity-checked stores, hashes and available provider/family receipts. Custom store/receipt names must be normalized to the documented directory layout before this command. This is a private snapshot of the complete app, not a new feedback import approval. Preserve the independent MCP store and operation ledger separately.
3. Use the authenticated transfer mechanism verified before the source outage; keep the snapshot private throughout. Railway SSH can run the restore in the maintenance container, but local `railway run` does not copy files to the remote volume. Use a validated private SSH/file-transfer or platform-supported volume-transfer path; do not claim transfer success from command availability. Transport that private directory into `/data/backups/p44-initial`. Restore into a **new directory** on the mounted volume; the CLI refuses an existing destination:

   ```sh
   python -m investorpulse.deployment restore --source /data/backups/p44-initial --target /data/investorpulse --services-stopped
   ```

   Restore checks every hash and database integrity before creating the target. It preserves confirmed/rejected/stale actions, operation keys and approval records, marks unfinished saved effects `reconciliation_required`, increments their fences and writes a recovery epoch marker. It restores checkpoints and account usage with the app database. The marker prevents startup with live effects enabled.
4. Restore the pinned `railway.json` application command/readiness settings, then start with effects disabled. Inspect the restored weekly schedule before allowing catchup; keep scheduling disabled until its hosted qualification. Set `INVESTORPULSE_MODEL_ENABLED=0` for initial storage/typed/reuse smoke checks, then enable only independently verified provider/source families for the generated-answer checks. Verify immutable corpus pointer/build hashes, source decisions/retirements, pulse/explainer versions, question ownership/publications, weekly schedule, job leases and quota usage against private pre-transfer records. Preserve unknown outcomes. Reconcile separately against the MCP ledger, including actions that happened after the backup and therefore are absent from the restored app. Remove the recovery marker only after that reconciliation; then qualify effects independently. No automatic redispatch follows restore.

Local anonymous cookies do not automatically move to a new hosted origin. Preserve stored ownership; new hosted visitors get their own session and must not see other owners’ restored questions. Preserve the same hosted session secret across later redeploys.

For a newly reviewed feedback source, use the protected import API instead of bypassing it with a hand-built database. Existing approved state is preserved by recovery; new imports/admissions/publication still require their exact review contracts.

## Vercel configuration

Use the existing `capstone-investment-pulse` Vercel project and public `capstone-investment-pulse.vercel.app` domain. Keep `frontend` as the Git repository Root Directory, Node 22.x, `npm ci` and `npm run build`. Production must receive all five server settings below; changing environment values requires a new deployment before they affect the running app. Rebuild the verified Git revision or a new candidate-matching revision in the same project rather than creating another frontend project.


Deploy the frozen `.local/deployment/p44-20261221-hero-nav-final/context/frontend` directory, or a Git revision whose file hashes match the manifest, after publication authorization. Use Next.js, Node 22.x, `npm ci`, `npm run build`, and the default output directory. A previous published repository snapshot does not contain unpushed local changes; verify the exact frontend revision separately.

| Frontend server setting | Requirement |
| --- | --- |
| `INVESTORPULSE_BACKEND_URL` | Exact reachable Railway HTTPS origin, without a path or trailing slash |
| `INVESTORPULSE_PROXY_TOKEN` | Same strong credential as Railway |
| `INVESTORPULSE_SESSION_SECRET` | At least 32 characters; stable across redeploys to retain anonymous sessions |
| `INVESTORPULSE_REVIEWER_USERNAME` / `INVESTORPULSE_REVIEWER_PASSWORD` | Existing shared reviewer credentials, server only |

For manual Vercel dashboard deployment, first synchronize a separately authorized Git revision that matches the manifest, then import it with `frontend` as the Root Directory. The current public repository snapshot is not proof that these local changes are present. Alternatively, after Vercel authentication and deployment authorization, deploy the frozen frontend directly with Vercel tooling; validate the exact project/domain and server settings before the production publish. Do not copy private backend files into the frontend.

Use the production origin for writes, cookie/origin checks and browser journeys. No `NEXT_PUBLIC_` secret names. Provider, Google and MCP credentials stay on the backend. A frontend preview without the backend is insufficient for acceptance. Check the six public routes, saved-chat route and reviewer login on the actual domain.

## Hosted verification

The real-origin runner uses Playwright and actual network requests, with no route fixtures. Its default mode reads pages/APIs and checks access/origin boundaries. It records timings and safe case/status metadata. Reviewer login/logout runs when the verifier receives credentials in its process environment; credentials are not exported.

```sh
node scripts/verify_hosted.mjs --output-name p44-hosted-initial --frontend https://your-app.vercel.app --backend https://your-api.up.railway.app --candidate .local/deployment/p44-20261221-hero-nav-final/candidate.json
```

Add `--questions` to execute one real hero question, wait for the supported answer, verify rendering/reload, deny another owner and verify that the removed handoff route returns 404. This creates an evaluation question and may use configured models; it never publishes a pulse or performs a Workspace effect. The anonymous session and reply references are retained privately. After an independently recorded process/volume restart, run again under a new output name with `--resume p44-hosted-questions` instead of `--questions` to check the same saved owner, reply and evidence without resubmitting. SQL counts/lease/schedule diffs still need separate private evidence. `--allow-local` accepts only loopback origins and explicitly labels the results local.

Use different output names for each run. The resume input must name a previous **question** run, which created private session/reply records:

```sh
node scripts/verify_hosted.mjs --output-name p44-hosted-questions --frontend https://your-app.vercel.app --backend https://your-api.up.railway.app --candidate .local/deployment/p44-20261221-hero-nav-final/candidate.json --questions
# After an independently documented Railway restart/redeploy:
node scripts/verify_hosted.mjs --output-name p44-hosted-restart --frontend https://your-app.vercel.app --backend https://your-api.up.railway.app --candidate .local/deployment/p44-20261221-hero-nav-final/candidate.json --resume p44-hosted-questions
```

| Remaining hosted journey | Required evidence beyond smoke checks |
| --- | --- |
| Question/review | One question/job/signal/publication; supported source/date rendering; long-running receipt/polling; uncertainty → private review → checked human answer; removed handoff is inaccessible and creates no ticket/event |
| Privacy | Denied backend token, other-owner and reviewer requests; origin protection, stable secure cookies, private imports absent from public serialization/assets |
| Connected weekly loop | Actual cleared import and checked assignments; recurrence → exact approved explainer → later reuse; public pulse exposes only published projection |
| Persistence | Before/after restart and redeploy state diffs; real scheduled weekly catchup; checkpoint/lease recovery; no duplicate scheduler/worker or dispatch |
| Rollout | Only qualified response families enabled; independent provider and MCP capability receipts; exact action approvals remain separate |
| Recovery | Verified backup/restore; compatible schema/image rollback; withdrawn sources/artifacts withheld; uncertain effects reconciled without another write |

A practical sequence is: run read/session smoke checks; rerun under a new output name with `--questions`; perform a documented process/volume restart; run a new `--resume` receipt; then complete protected reviewer, weekly schedule and rollback evidence. Review publication/explainer/action approvals independently.

The runner deliberately reports outstanding journeys and does not mark the full hosted gate passed. Append separately measured evidence for these journeys to Evaluation, preserving failures and private details in the appropriate stores. Empty pulse lists and disabled integrations are valid observations, not successful publication/effect journeys. Local response/provider results do not become hosted results by copying receipts.

## MCP and independently approved effects

After the core hosted application works, provision the existing MCP service's encrypted Google authorization store on its own persistent volume. Verify authenticated schema discovery, granted Docs/Gmail compose scopes, enabled capabilities and actual target/allowlist access. Local consent or a dry-run preview does not prove remote access.

Configure the existing Doc/tab and internal Gmail recipients on the capstone backend. Keep `INVESTORPULSE_EFFECTS_ENABLED=0` while restored-history reconciliation is incomplete. In Reviewer Mode → Google previews, prepare the exact published-pulse payload and inspect its destination/content. After the recovery marker is cleared following reconciliation and capability checks pass, each selected append or draft needs its own version/hash approval. A pulse publication decision does not approve either effect. Confirm one recorded operation; reconcile unknown results without another dispatch. There is no Send email action in this release.

## Rollback

Disable the affected generated family or weekly schedule through existing policy/protected APIs; source retirement and artifact withdrawal use their existing versioned review paths. Keep live effects disabled during recovery. Stop new work and snapshot all stores before changing images. Roll back only to an image compatible with the current application schema (`user_version=5` for this candidate) and checkpoint libraries; unsupported versions fail startup. Do not restore an older database over a newer volume. Restore to a new directory, retain both histories, reconcile MCP effects and conservatively preserve spending reservations. Verify source withdrawal, ownership/publication state and duplicate prevention before reopening traffic.

Publication approval is the final external step after the candidate, local evidence and operational configuration are reviewable. Full P4.4 completion additionally requires the actual Railway/Vercel journeys above; P4.5 consumes their measured evidence and final URLs.


## Incremental PD01 rollout and activation

For an existing volume, preserve its live state and apply exact source decisions through the protected corpus APIs; do not replace the database with a local evaluation store. This rollout held write locks across app/checkpoint/quota stores while taking coordinated SQLite backups, verified their hashes/integrity, and retained a private downloaded copy. No restore or new feedback import was performed.

1. Freeze the authorized code/source scope and qualify the exact generated family on an isolated store. `evaluate_pd01.py --live --qualify --qualification-output NEW_PRIVATE_PATH` requires the full workload, fifteen supported audited claims, seeded-negative checks, automatic release and source withdrawal before writing a receipt. Preserve failed runs.
2. Deploy the frozen image with generated release held off, keeping the existing volume and service secrets. Apply reviewed hash/role/date decisions, build and atomically activate the corpus through reviewer APIs.
3. Upload the new family receipt to a private volume filename, verify its SHA and `family_qualified` against the deployed code/provider profile, then enable `INVESTORPULSE_GENERATED_FAMILY_QUALIFIED=1` and redeploy the existing image. Do not use `--from-source` when verifying that exact image.
4. Verify actual generated replies, source/scope negatives, browser citations/ownership/reload and a further same-image restart. Compare original saved answers, feedback/pulse/explainer/effect state against the private backup; keep sensitive records out of public reports.

[The measured rollout](../data/evals/pd01-20261221-hosted/README.md) owns evidence. Remote SSH uses the existing registered InvestorPulse key explicitly; automatic key selection can choose another project's key. No Google action or weekly publication is authorized by source-family activation.

## PD02 qualification sequence

Freeze the tested candidate with scheduler flags, model generation and effects initially off. Keep the existing production volume; apply exact reviewed source decisions through the corpus API. Install the matching generated-family receipt before enabling that family. A change in participating code, profile, source or date basis requires requalification.

Register scheduling with persisted switches paused first, then qualify one real AMFI tick, per-scheme freshness, no-op duplicate and process restart. Fetch a completed review week into private staging; source coverage and the full sanitized file must be available for exact review before import. Qualify Monday catch-up only after approval of that file, without publishing the private candidate or executing Google effects.

For recovery, take coordinated app/checkpoint/quota SQLite snapshots under write locks after confirming idle durable jobs; label this method explicitly rather than claiming workers were stopped. Restore the immutable backup into a new unused directory with no processes using those copies. Use an isolated temporary Railway service/volume for the compatible-image rollback test; never overwrite newer production history. Confirm terminal effects, approval keys, public projections, ownership and immutable corpus identity. Keep recovery effects blocked and remove temporary resources after recording evidence. A rollback receipt must identify actual deployed image changes, not just a local old-code test.

## Qualified PD02 infrastructure

[Final operations](../data/evals/pd02-20261221-final-ops/README.md) verify that no production service reads Config as Code. Use `npm ci` at the repository root, then `railway config plan --file .railway/railway.ts --project <exact-id> --environment production`. Inspect the plan before applying; missing volume declarations can detach an existing mount. The reviewed authoring retains the exact 5,000 MB us-west2 volume at `/data`, unmanaged variables, one replica, `/readyz`, the Python command and three failure restarts. Apply a pinned safe plan with `railway config apply --plan <private-plan> --yes`; do not enable destructive changes to make a migration pass. Confirm no drift and the actual Git-triggered deployment.

The qualified restart retained corpus, question/publication/ownership state, 1,559 reviews, two imports, four pulse records and three knowledge/effect records. The new private coordinated backup includes all three stores and the current generated-family receipt. Recovery was tested on a separate temporary volume with effects blocked, then that service/volume were removed. The first maintenance file was ignored by its new service: verify actual settings/processes, or restore immutable backup copies into never-opened paths without claiming unrelated workers were stopped.
