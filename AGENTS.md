# Contributor guidance

Read [README](README.md) for current state and document ownership. [Final problem statement](docs/problemStatement.md) owns the problem/overview; [Product brief](docs/product-brief.md) owns accepted behaviour; [Architecture](docs/architecture.md) owns implementation contracts.

## Documentation hygiene

- One topic, one owner: follow the README map. Link to requirements, source rules, tests, and decisions instead of copying them.
- Current implementation/deployment status belongs only in README. Scores belong in Evaluation. Output caps belong in the brief; budgets in App Efficiency; controls in Safety/Security; brand in Positioning.
- Prefer short bullets, small comparison tables, and simple Mermaid flows. Each diagram must explain a distinct relationship.
- Add a document only when it owns a new topic. Update an existing owner first; avoid empty scaffolding and duplicate checklists.
- Preserve the assignment, trainer transcript, external review, and pre-research brief as labelled history. Historical statements do not override current requirements.
- Use Release 1 / Release 2 language. Keep internal delivery-time constraints out of plans and product copy.
- After edits, check links and ensure a changed decision has no contradictory copy elsewhere.

## Engineering boundaries

- Build a new investment corpus. Reuse earlier design lessons, not nutrition data or policy.
- Enforce source/privacy/scope rules from R04 and Research before storage, logs, provider calls, and checkpoints. Never save raw reviewer identities, sensitive input, or credentials.
- Keep source IDs, dates, plan identity, units, and conditions intact. Use verified BER/TER labels; missing values are not zero.
- Models do not own counts, authorization, quotas, or hard acceptance. Apply App Efficiency limits across the whole workflow.
- Follow R15's code-owned reply release gate: eligible investor answers need no human wait; uncertain cases escalate. Human edits, weekly artifacts, and external effects retain their own approval.
- Follow R08/R09: approvals are action- and version-specific; uncertain external effects require reconciliation, not another write.
- Keep review text private until cleared for the intended use. Deploy through the reviewed import path, not public frontend assets.
- Preserve source snapshots, original evaluation runs, failures, and unknown outcomes. New comparisons use new output names.
- Follow `oodesign-coder`: composition root, inward dependencies, thin adapters, narrow ports, useful fakes, and no speculative patterns. App Efficiency owns the detailed coding guidance.
- Connect with Human is deferred by user decision. Keep reviewer exception handling; do not add investor handoff, a contact store or an email-ticket/send pipeline.
- R16/R17: keep published pulse views public and reviewer operations behind the shared server-validated credential. Never expose pending source/quote records in public API serialization.
- Add meaningful conversation/build highlights to Project Documentation; keep full transcripts and current-status tables out of that log.

## Working process

Keep work local. Do not initialize Git, stage/commit files, configure a remote, push, or publish this project unless the user explicitly requests that action.

1. Verify the affected contract and highest-risk dependency.
2. Build one ordinary path plus an important failure/recovery case.
3. Check software, retrieval, semantics, integrations, and hosting separately.
4. Record evidence, learning, remaining gaps, and the next package; update README once.

Use isolated test stores and labelled fixtures. Imports, reads, exports, and builds must not trigger paid generation or external effects. Never fabricate scores or mark a preview as execution.
