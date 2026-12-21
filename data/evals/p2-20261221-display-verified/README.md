# P2 saved-chat display resolution

21 December 2026. Resolved the local saved-chat ownership/display issue. Anonymous sessions now start on the page response; public API reads cannot replace the owner cookie. Temporary saved-question read errors recover without another submission.

- [Verification](verification.json): root cause, current code identities, actual browser/model checks and remaining scope.
- [Software and recovery](software-and-recovery.json): 92 backend tests, 11 browser tests, TypeScript/build, typed/recovery checks and preserved failures.
- [Ordinary typed journey](../p2-20261221-display-typed-fixed/receipt.json): real Next.js/FastAPI/official-corpus response, reload, handoff and ownership denial; zero model calls.
- [Production recovery](../p2-20261221-display-recovery/receipt.json): real API responses with delayed public reads and one injected transport error; stable cookie and one question/job/publication.
- [Production generated journey](../p2-20261221-display-generated/receipt.json): exact rendered answer/citation, typed plus generated replies, reload/handoff, private/owner denial and two questions/jobs/publications; three generation-path calls.
- [Generated screenshot](../p2-20261221-display-generated/generated-answer.png): actual production saved chat.
- [Current family audit](../p2-20261221-display-family-retry/live.json): eight live cases, sixteen audited claims, all eight automatic releases. [First audit](../p2-20261221-display-family/live.json) preserves one failed provider attempt with unknown usage.
- [Before-fix failure](../p2-20261221-display-typed-before/failure.json): backend answered while the browser saw “Question not found”. Original 20 December failure evidence remains unchanged.

Reproduce the actual journeys with new output names:

```sh
npm --prefix frontend run build
backend/.venv/bin/python scripts/verify_p2_app.py --output-name p2-display-next --typed-only --production --stress-reads
backend/.venv/bin/python scripts/verify_p2_app.py --output-name p2-generated-next --production --stress-reads
```

The generated command requires current provider/family qualification and makes bounded live calls. Ordinary typed mode makes no model calls. Both use isolated question/checkpoint stores and the real admitted official corpus; `--stress-reads` delays genuine API reads and injects one read error, never supplies an answer fixture. Omit that flag for the ordinary journey. Existing run names are rejected.

This closes the deferred local display task. Genuine weekly seed/review, broad/held-out evaluation, current Groq fallback recheck, independent integrations and hosted acceptance remain separate. No deployment, private feedback import or Google effect occurred.
