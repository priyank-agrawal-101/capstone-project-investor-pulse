# PD01 source and retrieval validation

- [Receipt](receipt.json): unchanged frozen scores, separately annotated eligible denominator, held-out families, corpus/code/dataset identities and limits.
- [Frozen results](frozen-retrieval.json) and [eligibility](source-eligibility.json): every original miss retained and dispositioned.
- [Held-out results](heldout.json): new paraphrases and wrong-plan/date/condition/scope controls.
- [Source probes](source-probes.json) and [used sources](used-sources.json): actual selected evidence, distinct URLs, dates, roles and answered cases.
- [Live checks](live.json): separately labelled actual execution or not executed; no score inferred from offline checks.

Project-authored checks, implementation-reviewed sources and local isolated execution. Original failures, HDFC primary-document gaps, unavailable fields and disputed Liquid Day 7 remain explicit. Hosting is unchanged.

[Final verification](verification.json) records 206 backend tests, 38 research tests, documentation checks, the prepared local package and preserved fixture failures. [The full earlier live workload](../pd01-20261221-accepted/live.json) audited eleven answers/22 claims; this run separately verifies the corrected Liquid revision.
