# Efficiency and execution limits

[Architecture](architecture.md) owns component contracts; [Evaluation](evaluation.md) owns measured results.

## Modular design

Keep extraction, retrieval, generation, review, persistence and effects separate. Domain rules and narrow ports stay independent of vendor clients. The application factory composes settings/adapters once; thin adapters translate external inputs and errors.

Prefer ordinary functions and useful fakes over speculative frameworks. Use typed state and explicit transitions, compact checkpoints and small public interfaces. Split code when responsibilities or dependencies require it, not to meet an arbitrary file-size target.

## Avoid unnecessary work

| Stage | Principle |
| --- | --- |
| Intake | Reject unsafe input and clarify missing identity before paid calls |
| Retrieval | Filter exact scheme/role/field/conditions before ranking; cache immutable indexes |
| Context | Send bounded selected evidence, not raw pages or complete histories |
| Reuse | Use current typed facts and approved excerpts; keep private caches owner-scoped |
| Generation | Structured claims, hard checks before semantic review, one bounded repair |
| Weekly | Batch the selected week and cache versioned assignments; code owns counts |
| Reads | Return saved results; polling, exports and tab changes create no AI work |
| Scheduling | Due-key selection, NAV admission and review staging use zero model calls |

Newly generated claims retain semantic review. Fast delivery never means streaming unchecked text or bypassing source/privacy controls.

## Execution budgets

| Budget | Response | Weekly |
| --- | --- | --- |
| Model calls | 6 | 50 |
| Evidence/context | 4 tools, 5 passages, 2,000 retrieved tokens | At most 40 reviews per classification batch |
| Repair | 1 | 1 per final artifact |
| Active deadline | 30 seconds | 5 minutes |
| Graph steps | 40 | 150 |
| Concurrency bound | 2 response jobs | 1 weekly job |

These are ceilings, not speed promises. Routing, retrieval, generation, review, repair and fallback share the parent budget. Failed attempts count; unknown usage retains a conservative reservation rather than zero.

Daily call/token allowances default to disabled. An explicit unlimited allowance does not remove parent limits. Each provider/family requires qualification. Stop on deadline, quota, repeated candidates or exhausted evidence; never silently switch providers or blindly retry uncertain writes.

Keep network I/O outside database transactions. Leases/fences prevent expired workers from publishing or reserving another attempt. Bounded scheduler reads finish within their lease; weekly AI starts only after an approved import.

## Intake and read bounds

- Recent questions: latest 20, owner-scoped.
- Question intake: 15 accepted submissions per owner/minute; 50 queued/running jobs maximum. Replays do not add submissions.
- JSON body: 1,100,000 bytes; CSV: 1,000,000 characters and 5,000 rows.
- Pulse listing: inspect at most 100 stored runs and select published versions.
- Shared login: 10 attempts per process/IP window of five minutes; reviewer session lasts four hours.

## Measurement

Record queue/retrieval/provider/review/display time, stage calls, reported input/output/cache tokens, reuse, failures and pinned versions. Compare equivalent workloads and include quality differences. Keep scores and sample sizes in Evaluation; make no savings, cost or reliability claim without measured evidence.
