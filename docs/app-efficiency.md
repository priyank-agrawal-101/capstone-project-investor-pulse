# App efficiency and modular coding

Owns coding boundaries, optimization principles, and execution budgets. [Architecture](architecture.md) owns topology/contracts; [Evaluation](evaluation.md) owns measured results. Update this document when implementation evidence changes a principle or limit.

## Modular design with oodesign-coder

Applied skill: `oodesign-coder`, using its SOLID guidance and Adapter reference. [OO Design catalogue](https://oodesign.com/).

```mermaid
flowchart LR
  E[HTTP, jobs, CLI] --> S[Use-case services]
  S --> D[Domain rules and ports]
  A[Provider, database, MCP adapters] --> D
  C[Composition root] --> E
  C --> A
```

- **One responsibility:** keep extraction, retrieval, drafting, review, persistence, and delivery separate.
- **Dependencies point inward:** domain rules do not import network clients, read environment variables, or create database connections.
- **Compose once:** the application factory builds clients/settings and injects them into services.
- **Small interfaces:** define ports for real variation—model providers, repositories, and MCP access—with useful fake implementations.
- **Thin adapters:** translate vendor inputs/errors into application types; business policy stays in domain/services.
- **Simple strategies:** use functions for typed lookup, lexical retrieval, and cache policy. Do not build a plugin framework for hypothetical variants.
- **Explicit state:** use typed states/transition tables for jobs and approvals. Prefer composition to deep inheritance.
- **Small public surfaces:** export only what callers need; remove import cycles and repeated provider logic.
- A large file/function is a review signal, not an arbitrary reason to split coherent code. Patterns solve an observed pressure.

## Reduce AI calls and tokens

| Stage | Principle |
| --- | --- |
| Ingress | Reject/redact unsafe input before paid calls; clarify missing fund details early |
| Retrieval | Resolve scheme/field first; apply source/topic/version filters before ranking |
| Context | Send bounded passages and evidence IDs, not raw HTML, every review, or full history |
| Reuse | Reuse current approved explainers and source facts; never reuse another visitor's private draft |
| Generation | Structured output and code-owned citations/formatting reduce repairs |
| Reply release | Prefer faithful typed rendering or approved reply excerpts; eligible answers publish after checks without human waiting |
| Review | Run hard checks first; retain semantic review for newly generated claims |
| Weekly analysis | Classify the selected week in batches; cache versioned assignments; keep generic/unclassified counts without inventing topics |
| Saved question reads | Reuse the existing question/answer and evidence without another model call; investor handoff is deferred |

Agent roles do not require one model call each. Faithful typed rendering, a deterministic limitation, or an unchanged approved excerpt may need no generation. R15's release checks still apply; newly composed claims retain semantic review.

## Speed, latency, and caching

- Build source indexes once per snapshot; keep immutable lookups available to workers.
- Cache eligible public facts/explainers by source, schema, prompt/model, and policy version. Invalidate dependent results when evidence changes.
- Keep question/draft caches owner-scoped. Reads, polling, exports, and tab changes return stored results.
- Use async I/O and bounded concurrency. Keep provider calls outside database transactions.
- Avoid repeated full-corpus scans, N+1 database queries, duplicate extraction, and unnecessary serialization.
- Store IDs and compact stage results in checkpoints; retrieve source text when needed.
- Measure first. Compare the same questions/snapshot with cold and warm caches; include failures and quality changes.
- Measure time to an eligible displayed answer separately from human review waiting time. Fast delivery does not require streaming unchecked tokens.

## Initial execution budgets

These are configurable starting limits, not measured speed promises.

| Budget | Response | Weekly |
| --- | --- | --- |
| Total model calls | 6 | 50 |
| Evidence/context | 4 tool calls; 5 passages; 2,000 retrieved tokens | At most 40 reviews per classification batch |
| Repair | 1 | 1 per final artifact |
| Active deadline | 30 seconds | 5 minutes |
| Concurrency | 2 response jobs | 1 weekly job |
| Graph step ceiling | 40 | 150 |

- Share budgets across routing, retrieval planning, generation, review, repair, and fallback. Failed attempts count.
- Daily call/token ceilings default to zero (disabled). Configure positive ceilings within the verified provider allowance; an explicit user choice of `unlimited` disables that daily ceiling. The per-response tool/call/repair/deadline ceilings still apply, including fallback.
- Provider mode stays disabled until exact client/model structured-output capability is verified and an explicit daily allowance is configured. This is a fail-closed setting, not an asserted provider quota; fixtures and deterministic services remain usable.
- Stop on deadline, quota, repeated candidate, exhausted evidence, or step ceiling. Return an explicit terminal outcome.
- Retry safe reads only within the same budget. Never blindly retry an uncertain external write or switch providers silently.
- Reserve conservatively when a failed call's usage is unknown; do not record it as zero. The shared UTC-day account ledger separates Azure and Groq allowances while preserving the parent run ceiling. Known SDK input/output/cache/total usage replaces the account reservation; retrieved context uses a conservative UTF-8 byte upper bound.

## Foundation read and intake limits

- Recent-question reads: latest 20, scoped to the anonymous owner.
- Pulse listing: inspect up to 100 stored runs and select the latest published version per week.
- Question intake: 15 accepted submissions per owner/minute; stop intake at 50 queued/running jobs. Replays do not consume another submission.
- JSON body: 1,100,000 bytes; reviewed CSV: 1,000,000 characters and 5,000 rows per import.
- Shared login: 10 attempts per process/IP window of five minutes; signed reviewer sessions last four hours. Hosted multi-instance rate enforcement requires its own verification.
- Typed rendering/exact reviewed excerpts and deterministic weekly baseline need no paid model call. Do not describe these as live-agent scores.

## Measurement notes as we progress

Record per run: queue/retrieval/provider/review/total time; calls per stage; actual input/output/cache tokens; cache/explainer reuse; failures; data/model/prompt versions. Provider cost uses actual usage and dated prices.

Keep before/after scores and sample sizes in Evaluation. Do not remove validation, skip required work, or present a partial answer as an optimization. Documentation history records the decision; this file owns the resulting engineering rule.

Scheduled due-key selection, NAV admission and review staging make zero model calls. Bounded network/subprocess reads finish within the claim lease; weekly AI starts only after an exact approved import and retains its existing parent budget.
