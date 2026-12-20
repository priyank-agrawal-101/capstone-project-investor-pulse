# Feature requests

Owns incoming ideas and release decisions. Accepted behaviour lives in the [product brief](product-brief.md); current implementation state lives in README. Add a row when a new request materially changes scope.

| ID | Request | Release decision | Dependency / owner |
| --- | --- | --- | --- |
| F01 | Connect with Human | **Release 1:** anonymous ticket linked to the existing question/draft; reviewer queue and in-app status/reply | R13; Architecture and UX |
| F02 | Groww help/contact options | **Release 1:** official contact-page and verified institutional email links; no app email ingestion | R14; Research resolves conflicting phone presentations |
| F03 | Additional AMFI/Groww PDFs | **Release 1 references:** scheme-specific SID and selected security guidance; no automatic extension of fund facts | Source applicability and admission in Research |
| F04 | Get to Know Groww tutorials | **Release 1:** bounded relevant learning links after content review; no video library or transcript grounding | R14; UX and source manifest |
| F05 | Stronger UX and subtle animation | **Later stage of Release 1:** polish after functional journeys work | UX skills/components, accessibility, measured performance |
| F06 | Email Us, ticket notifications, approved email replies | **Release 2 — user decision:** skip the email feature in Release 1 | Future privacy design, app-owned inbox, recipient verification, MCP mail capabilities |
| F07 | Recent Groww news from Google SERP | **Release 2:** cached headline/link view using an approved search API; no investment recommendations | Search access, provenance, dates, rate/cost limits |
| F08 | Answers without a human-review wait | **Release 1 — user decision:** eligible automatic replies; human review for exceptions | R15; [Architecture release gate](architecture.md#reply-release-gate), UX and Evaluation |
| F09 | Six interfaces and a large hero question bar | **Release 1:** direct saved-chat submission, shared learning/FAQ content and clear navigation | R16; UX |
| F10 | Public pulse and simple reviewer access | **Release 1:** published reports public; one shared credential protects reviewer operations | R17; Architecture and Safety/security |
| F11 | Homepage myth/fact slider (replaces the homepage pulse teaser) | **Release 1:** five official-source `insight` cards shown only on the homepage, reviewer-admitted like FAQs; captured by `scripts/research_insights.py` | Research (home-insights snapshot); UX |

## Human handoff

- One click preserves the question, published answer/draft, and evidence and marks that human help is requested.
- A repeated handoff request reuses the same ticket; it does not create another question count or model run.
- Show queue status accurately. A reviewer can inspect/edit/approve a facts-only response; the investor reads it in the app.
- Keep an eligible automatic answer available while human help is pending.
- This is our reviewer workflow. Do not claim it submits a ticket to Groww or reaches Groww staff.

## Deferred email flow

The requested future journey is: submit ticket → notify our inbox → agent prepares a draft → human approves the specific email → send to the user. Our inbox must be configured explicitly and must never default to `support@groww.in`. No email/contact store or automatic mail action is added in Release 1.

## News scope

- Release 1 may show a relevant verified official update as learning content; it does not claim a live news feed.
- Release 2 news shows publisher, published date where available, title, URL, and retrieval time; deduplicate and cache.
- Use a permitted SERP/search API rather than scrape Google result HTML. Keep the query about Groww, with no investor input/PII.
- Keep third-party headlines separate from the official fund-answer corpus. No predictions, sentiment-based advice, or unbounded agent research.

Voice, multilingual answers, and wider fund coverage remain in the existing roadmap in the brief rather than being copied here.
