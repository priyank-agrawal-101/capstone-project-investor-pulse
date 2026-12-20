# UX and design

This document owns screens, copy, and visual behaviour. Brand is in [Positioning](product-positioning.md), product constraints in the [brief](product-brief.md), and source rules in [Research](research.md).

## Direction

- Use the working brand in Positioning; final brand details are refined after the functional journeys work.
- Show useful content first, then evidence. Internally, make recurrence and explanation reuse visible.
- Calm light surfaces, restrained green, readable text, thin borders, generous spacing. Avoid decorative finance charts or generic AI imagery.

| Token | Value |
| --- | --- |
| Canvas / surface | `#FAFAF7` / `#FFFFFF` |
| Text / secondary | `#172B29` / `#52635F` |
| Brand | `#1B6757` |
| Border | `#DDE5E0` |
| Attention / error | `#865A00` / `#A52A34`, always with text |
| Type | System sans-serif; 16px body; 14px metadata; 24–32px titles |
| Layout | Maximum width ~1180px; 4–32px spacing scale; 8–12px radii |
| Motion | 120–180ms state transitions; reduced-motion support |

Below 768px, stack panels and use labelled mobile navigation. Support 320px screens, zoom, long titles, and tabular counts.

## Public screens and navigation

| Screen | Route | Main experience |
| --- | --- | --- |
| Homepage | `/` | Large question bar, starter chips, featured questions, "Did you know?" myth/fact slider |
| Chat & KB | `/chat`, `/chat/{id}` | Saved question/answer, citation/dates, optional fund, recent session questions, relevant knowledge, human help |
| Weekly Pulse | `/pulse` | Published weeks, themes/counts, cleared quotes, suggested actions, recurring questions |
| FAQs & Learning | `/learn` | Shared reviewed knowledge, topic filtering, dated fund facts, optional official videos |
| Groww Support | `/groww-support` | Verified external help/contact links and institutional email |
| About | `/about` | Purpose, supported scope, records/privacy, source/review flow, independent-app identity |

- Primary navigation: Ask & Learn, FAQs, Weekly Pulse; logo returns home. Groww Support is a utility link; About and Reviewer Mode are available in the footer.
- FAQ/KB/home cards reuse one content library. Browsing and filtering create no question records or model calls.
- Start with featured questions. Show popularity/counts only when actual records support them.
- Source dates distinguish effective dates from snapshot/check dates. Individual fund facts show their own source/date.

## Homepage myth/fact slider

- Five admitted `insight` cards (myths vs facts, did-you-know) sit beside the featured questions. Reviewer admission uses the same source gate as FAQs; with none admitted the column is omitted.
- The cards appear only on the homepage: not in the FAQs library, chat suggestions or any other screen. Each shows a Myth or "Did you know?" label, a short plain-language fact attributed to its publisher ("AMFI says…"), and exactly one official source link with its date (snapshot or effective). There is no per-card call to action.
- Rotation is slow (about 8 seconds) and stops on hover, keyboard focus, the Pause button, a hidden tab, and `prefers-reduced-motion` (manual only). Previous/next and dot buttons are always available; announcements are polite only while not rotating.
- Copy never presents a figure as a universal rule, gives advice, or promises returns. Weekly Pulse stays in primary navigation and has its own screen.

## Homepage to chat

```text
Your questions, answered and sourced.
Clear answers. Official sources. No jargon.

[ Ask about funds, SIPs, KYC or exit loads…       Ask ]

[ Expense ratios ] [ Exit loads ] [ SIP dates ] [ KYC steps ]
```

```mermaid
sequenceDiagram
  actor U as Investor
  participant H as Homepage composer
  participant API as Question API
  participant DB as Safe records
  participant C as Chat
  U->>H: Enter question and press Ask
  H->>API: One submission with stable retry key
  API->>DB: Save accepted safe question and job
  API-->>H: Opaque question ID
  H->>C: Open that saved question
  C->>API: Read persisted status and answer
  API-->>C: Checked answer or actual next step
```

- Submit directly into chat without a second form or repeated typing. Use only the returned ID in navigation.
- Enter submits; Shift+Enter creates a new line. Disable submission while pending; retry the same input with the same key.
- Starter chips fill the input for editing. Ask for a fund only when needed.
- Privacy errors stay inline. Keep typed text transient; never put it in URLs, browser storage, or analytics.

## Reviewer Mode and public pulse

- `/reviewer` uses one configured shared username/password. Investor use and published pulse reading need no login.
- Reviewer tabs: Pulse, Question queue, Knowledge, Import, Actions. No individual-account management.
- Question queue separates exceptions, human requests, and answered history. Existing published replies remain identifiable during human edits.
- Source candidates stay private until explicit source/context/use review. Publication labels never invent human review.
- Inspect the pulse's full private evidence and exact public preview. **Approve & publish** binds that version and cleared public content.
- Public reports show only the published projection. Drafts, raw records, private question text, and operation details stay private.
- New drafts do not replace a published week until approved. Docs/Gmail actions keep separate approval.

## User psychology and copy

- Reduce starting effort: prominent question bar, concrete examples, optional fund selection, anonymous use.
- Show an answer before detail. Keep citations/dates visible; expand additional evidence.
- Show honest states: “Checking our sources…”, “Answered from our sources”, “Reviewed by support”, or “This needs a closer review.”
- Keep an existing answer visible when human help is requested. Partial answers identify the answered and unresolved scope.
- Keep learning optional: up to one relevant official video and two related FAQ links per answer.
- Human handoff: “Human help requested. You can track your question here.” It is this project's queue; do not promise unmeasured availability.
- Do not show confidence percentages, invented activity counts, or a zero-latency promise.
- Mobile chat switches between Chat and Knowledge while preserving the answer; the composer stays reachable above the keyboard.

## Data-led components

A fund card distinguishes expense figures without comparisons or calculations:

```text
Fund name · Direct Growth

Base expense ratio (BER)    [verified value]%
Total expense ratio (TER)   [verified value]%
Effective date             [source date]

Why do these numbers differ?
Official source · Last checked [date]
```

- Use explicit basis labels; an unavailable figure stays unavailable.
- Render a fee ladder only when sourced conditions can be represented faithfully; otherwise show the exact condition text and any gap.
- Starter chips use supported research questions, such as expense meaning, exit load, and changing an SIP date.
- Keep “This week” and “Four-week context” distinct. Context cannot fill headline gaps.
- Theme evidence opens anonymous references and exact spans, labelled as reported user experiences.
- The “Learn more” section stays outside the reply citation. Curate bounded relevant tutorials from both Groww channels after content review; avoid rankings/performance content.
- Educational links suit scope limitations; SCORES is reserved for appropriate grievances.
- Use Groww's official contact-page link while phone presentations conflict. An external institutional mail link opens the visitor's own client; it creates no app email-reply pipeline.

## Later Release 1 design stage

- Use [frontend-design](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) for deliberate visual direction; its Apache-2.0 license was checked.
- Use [shadcn's skill](https://github.com/shadcn-ui/ui/blob/main/skills/shadcn/SKILL.md) and accessible component sources when the Next.js UI exists.
- Consider [Motion](https://github.com/motiondivision/motion) for purposeful transitions. Prefer simple CSS when sufficient; review dependency/license details at integration.
- Frontend-design was applied to the initial UI; the existing palette and type direction were preserved. Shadcn/Motion remain optional later references.
- Polish actual question, evidence, handoff, and approval flows. Use real job progress, subtle transitions, reduced motion, and keyboard support.

## Post-test Release 1 UI improvements

Begin this pass after [P4's assembled local testing gate](implementation-plan.md#p41--test-the-assembled-app-locally-and-run-evals). Capture concrete issues from the actual app on desktop/mobile and resolve them before deployment; preserve the established brand and source/release contracts.

| Priority | Improvement | Review criterion |
| --- | --- | --- |
| Required | Fix unreadable/overflowing content, unreachable controls, focus/keyboard failures and unclear failure/review states | Users can complete the supported journey on narrow screens, zoom and keyboard navigation without losing their question |
| Required | Make answer delivery, BER/TER, effective/check dates, missing conditions, partial scope and external resources distinguishable | The presentation accurately explains the stored evidence/outcome and never implies an unsupported fact or approval |
| Required | Clarify reviewer target versions, pending edits, published pulse versus draft, and unknown actions | Reviewers can inspect the exact target/payload; stale or blocked actions remain visibly unavailable |
| Recommended | Improve spacing, typography, contrast, navigation, question starters and theme/count scanning | Useful content is easy to find; extra decoration does not obscure evidence, status or controls |
| Optional | Add restrained transitions or accessible components only where they improve a demonstrated interaction | Reduced motion works; no invented activity/progress, heavy dependency or delayed answer display |

Walk through five practical tasks: submit and reopen a saved question; inspect its official source/date and learning links; request human help while retaining an answer; find a published week; log in and inspect an exact source/draft/publication/action preview. Include empty, partial, long-content and failure states. Source browsing and navigation must not submit questions or regenerate content.

Keep a short before/after issue record and screenshots for the changed journeys. Verify all six public screens and the reviewer workbench on desktop, 320px/mobile layouts, zoom, keyboard and reduced motion. Check semantic headings, labels, contrast, focus restoration and status announcements. Keep the composer reachable above the mobile keyboard and preserve saved chat state during tab changes.

Rerun affected browser/API/eval assertions and contract/type/build checks after the improvement pass. Pure visual changes need targeted UI regression; changes to text semantics, source rendering, submission, privacy or approval behavior also need their corresponding assembled-system checks. [P4](implementation-plan.md#p42--improve-the-ui-then-verify-it-locally-again) owns the exit gate and deployment dependency; Evaluation owns actual UI verification evidence.

## States and recovery

| State | User-visible response |
| --- | --- |
| Empty | Explain how content arrives; label demonstration data clearly |
| Queued / working | Show persisted stage/elapsed time; no invented progress percentage |
| Answer available | Show answer/citation/date and accurate delivery label; offer Connect with Human |
| Awaiting review | Only for an actual exception or human edit; show reason/status and relevant approved knowledge |
| Missing detail | Ask for the supported fund/plan; preserve the existing question |
| Unsupported / policy limit | Brief explanation and relevant educational link; actual searched sources where applicable |
| Source/provider failure | Preserve results; explicit safe retry |
| Sparse week | Show coverage and unavailable evidence; partial pulse |
| Stale edit / approval | Preserve edit text; reload latest version |
| Unknown effect | “Needs status check”; block another dispatch |

Automatic reply release, human reply review, explainer activation, Docs, and Gmail actions use distinct labels. Show safe flags when release/approval is blocked. Internal routing stays out of the public reply.

## Accessibility checks

- Semantic headings, labelled controls, keyboard navigation, visible focus.
- Status announcements without unnecessary focus movement; dialogs restore focus.
- Colour never conveys status alone; test contrast and reduced motion.
- Inspect mobile/desktop/zoom, long content, empty/error states, and recovery after implementation.

