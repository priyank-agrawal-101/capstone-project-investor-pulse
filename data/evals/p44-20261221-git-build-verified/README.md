# Git-compatible Railway build

[Verification](verification.json) and [candidate](candidate.json) record the automatic Docker preparation pipeline. A checkout without a pre-existing manifest built successfully on Railway: the preparation stage validated public assets and created `deploy/candidate.json`; the final stage copied only its public context. Git and local preparation generate the same identity. The Python base is pinned to the verified digest.

All 152 backend tests passed, including eight deployment tests for no-credential bare-checkout preparation, integrity/tamper rejection, stale allowlists and private-state recovery. Docker input denies unrelated/private files; the final image does not contain app/checkpoint/quota stores, private feedback or credentials. Build/import preparation performs no generation or admission.

Actual Railway storage checks preserved the active corpus, 830 reviewed feedback records, two approved explainers and one public pulse. Checkpoint/quota stores and generated-source qualification remain present; Google effects stay disabled. [Final hosted recovery checks](../p44-20261221-git-build-final/verification.json) use the saved anonymous session without resubmitting a question. The initial slow failed access check is preserved separately.

[Deployment plan](../../../docs/deployment-plan.md#git-build-preparation-and-reconnect) owns publication/reconnection and source update commands. Existing coverage, schedule/rollback, Google-effect and final submission gaps remain explicit. This package changes build preparation, not source approvals or response semantics.

Git source is now connected to `main`. Commit `32ad1df` produced successful Railway deployment `4c946c62-e9a0-4c95-9108-7bf83f48ef1e` with the same candidate/image. [Post-connection checks](../p44-20261221-git-connected/verification.json) passed all eleven selected read/session/recovery cases. Direct mounted-store checks preserved the same corpus and feedback/artifact counts; Vercel production is Ready. No new variables, restore, question submission or external effects were required.
