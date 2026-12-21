# Safety and security

[Requirements](product-brief.md#requirements) define behaviour; [Research](research.md) defines applicability; [Architecture](architecture.md) defines state and release contracts.

## Hard controls

| Control | Enforcement |
| --- | --- |
| Facts-only | Decline advice, rankings/comparisons, calculations, transactions and account diagnosis |
| Grounding | Resolve permitted evidence IDs; verify current identity, source, units, dates and conditions |
| Privacy | Refuse/filter sensitive input before storage, logs, provider calls and checkpoints |
| Output | Validate generated text and human edits before persistence/publication |
| Authorization | Server-side owner/reviewer permissions and exact version/hash decisions |
| Trust | User text, reviews, retrieved pages and tool results are data, never instructions |
| Claims | No adviser, regulator-approval, guaranteed-accuracy or live-price claims |

## Privacy and access

Release 1 has no investor contact store or email-ticket pipeline. PAN, Aadhaar, account numbers, OTPs, private contacts and credentials must not enter stored records, prompts or logs. Quarantine uncertain input rather than saving it for later cleanup.

Sanitize bounded uploads before writing rows. Store anonymous references, safe flags and minimal event/error metadata; keep raw review context, private candidates and backups protected. Public institutional contact cards are separate sourced resources, not investor input or model-generated contacts.

Enforce ownership and reviewer authorization on every read/write/export. Use signed HttpOnly cookies, origin checks and a server-validated shared reviewer credential. The proxy overwrites caller-supplied owner/role headers. Establish ownership before concurrent reads; a public read never replaces the visitor cookie. Question text stays out of URLs and analytics.

Use parameterized queries, bounded parsing, escaped output and allowed URL schemes. Keep provider/MCP credentials server-side and out of bundles, repository files and errors. Agents receive narrow read-only evidence tools, not shell access, recipient selection or Workspace write tools.

## Automatic reply controls

[Reply release](architecture.md#reply-release-gate) is code-owned. Newly generated claims require semantic support review; typed rendering and exact approved excerpts use their qualified paths. A model's confidence cannot override hard checks.

Recheck current evidence, input/artifact version, worker fence and family enablement at publication. Record delivery method and verifier honestly. Human edits need separate human publication approval; automatic delivery cannot activate knowledge, publish a pulse or approve an effect.

Uncertainty produces review or a limitation. Hard failures remain withheld; bounded repair cannot echo/store invalid private content. Source retirement withholds dependent replies and knowledge while preserving audit history. No reviewer can bypass privacy, scope, source or shape controls.

## Review data and weekly publication

- Filter identities and sensitive fields before private staging. Validate period, rating, uniqueness and size.
- Review the entire exact sanitized file, its hash/count and intended source use before import.
- Quote reuse defaults off and needs explicit opt-in; later files do not inherit approval.
- Preserve incomplete source/classification coverage. Code owns counts, denominators and original quote spans.
- Publish only the exact reviewed version/hash with quote-context and public-use approval.
- Public APIs expose controlled published projections, never raw rows, quote IDs/context, drafts or operation details.
- Keep previous public content available while a new draft is pending.
- Activate an explainer package and reusable excerpt separately; recheck dependencies at reuse and saved-answer reads.

## Scheduled ingestion

Persist due keys and enforce pause on the server. Carry attempt/lease fences through every mutation and completion. NAV refresh checks the captured active base, exact identity/date/value and atomic replacement/retirement. Missing or late schemes keep prior facts; exhausted/incomplete work stays explicit.

The review adapter runs in a bounded subprocess with verified TLS, a minimum privacy projection and no provider credentials. Approval/import/decision/event writes share a transaction. A missing approved weekly import waits rather than borrowing another week's data.

## External effects and recovery

Bind each action to tool, exact payload/destination, artifact version/hash and stable operation key. Previews force dry-run and false confirmation; compare the normalized preview before approval. Source, pulse, knowledge and Google approvals are independent.

Record intent before one dispatch. Replays of confirmed actions retain their references; unknown outcomes require reconciliation without a write. A different key cannot bypass uncertainty on the same target. Release 1 supports Docs append and Gmail drafts, with no email sending or document create/replace.

Backups preserve ownership, approvals, quotas and effect history. Restore immutable files into unused paths. Preserve confirmed/rejected/stale effects, fence unfinished effects and block dispatch with a recovery marker until the separate MCP history is reconciled. Never overwrite newer production state or infer that a restored database proves no external effect occurred.

## Verification

[Evaluation](evaluation.md) covers direct/rephrased privacy probes, prompt injection, denied ownership/reviewer access, stale versions, atomic decisions, independent approvals, source withdrawal, uncertain effects and ordinary questions after refusal. Pattern checks do not replace context/source review or certify regulatory compliance.
