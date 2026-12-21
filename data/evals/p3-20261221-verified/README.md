# P3 local implementation evidence

Reproduce with `backend/.venv/bin/python scripts/evaluate_p3.py --output-name p3-next`.

- [Verification](verification.json): actual local graph/service journey, code identities, publication/activation state diff, recurrence and later sourced reuse, then stale withholding.
- [Software checks](software.xml): isolated backend tests, including bounded model-transport fixtures and failed/recovered weekly runs.
- [Test output](software.txt): preserved software outcome.
- [Frontend checks](frontend.json): production build, TypeScript and 9 passing labelled browser tests; optional live-corpus check skipped.

These are synthetic fixture checks. No private seed was imported, no genuine reviewer clearance or live weekly-model score is claimed, and no external effect was dispatched. See Evaluation for frontend checks and remaining acceptance dependencies.
