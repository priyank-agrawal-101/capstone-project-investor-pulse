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
| Homepage | `/` | Question-first hero, two dated NAV snapshots, featured questions, "Did you know?" myth/fact slider |
| Chat & KB | `/chat`, `/chat/{id}` | Saved question/answer, citation/dates, conditional fund clarification, recent questions and related learning in disclosures, official help links |
| Weekly Pulse | `/pulse` | Published week selection; overview coverage cards, full topic distribution, action ideas, question signals, weekly report and published-week totals |
| FAQs & Learning | `/learn` | Shared reviewed knowledge, topic filtering, dated fund facts, optional official videos |
| Groww Support | `/groww-support` | Verified external help/contact links and institutional email |
| About | `/about` | Purpose, supported scope, records/privacy, source/review flow, independent-app identity |

- Primary navigation: Ask, Learn, Weekly Pulse, Official help and Reviewer Mode; logo returns home. About and Reviewer Mode are also available in the footer. Reviewer Mode opens the existing sign-in screen.
- FAQ/KB/home cards reuse one content library. Browsing and filtering create no question records or model calls.
- Start with featured questions. Show popularity/counts only when actual records support them.
- Source dates distinguish effective dates from snapshot/check dates. Individual fund facts show their own source/date.

## Homepage NAV snapshots

- The question box stays primary. A soft mint gradient and dotted texture frame two reviewed NAV cards alongside it on desktop; cards follow the question box on mobile. Background decoration has no financial meaning.
- Select the newest eligible NAV within each reviewed house (Groww and HDFC), with title order as a neutral tie-breaker; never rank by NAV or performance. Preserve the exact stored decimal string, INR unit, official source link, effective date and check date.
- Use only fund records with positive numeric NAV and field-specific INR/effective-date evidence. Omit the panel if none qualify; a loading state contains no invented values. Browsing makes no question record or model call.
- Label these as examples and dated snapshots, not a live price feed. No gains, return arrows or fabricated history charts. Card entrance respects reduced motion; question input remains available immediately.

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

- `/reviewer` uses one configured shared username/password. Public questions and published reports need no login. After sign-in, **Start here** explains the tasks and offers continuation of a recent private report.
- Main tasks: **Weekly reports**, **Questions**, **Sources & answers**, and **Google previews**. **Advanced tools** holds schedules. Keyboard tabs support arrows/Home/End; each selected task has a labelled panel.
- Weekly reports carry one selected IST week through **Review feedback → Create draft → Review & publish**. Uploads use one path: stage privately, inspect the saved file, then approve for analysis. Privacy/context and source permissions require separate confirmations; public quote reuse defaults off.
- Draft creation defaults to a rule-based summary. Model selection and an optional separate question-signal week stay under Analysis options. Saved jobs can be refreshed or reopened without generation; incomplete or withheld output has an explicit partial-draft recovery where supported.
- Publication shows the exact public preview, partial-coverage limitations, and expandable private evidence. Both review confirmations remain required. **Publish weekly report** binds the inspected version/hash; the published result links to public reports and Google previews.
- Questions separate Needs review from Answered history and display existing published answers. **Save draft** stores a private edit; **Publish saved answer** uses the separately displayed saved text/source. Unsaved changes block publishing until saved or discarded. A version conflict clears confirmations and refreshes the question.
- Sources & answers presents three separate choices: Review official sources, Review library entries, and Review reusable answers. Official source content, dates, conditions, and exclusions precede technical details. Source approval, library preparation/activation, entry admission, and reusable-answer activation retain their own decisions.
- Google previews remains a main task. Document/email previews show exact destinations and content without a Google effect. Approval is separate from execution and is disabled with a reason when configuration or live authorization is missing. Unknown outcomes offer checking without another write.
- Schedules retain explicit pause/resume and a separate run-now confirmation under Advanced tools. Review any fetched feedback in Weekly reports before use.
- Show instructions beside disabled actions and a next step after success. Hashes, raw projections, and diagnostic codes stay under Technical details; official evidence and limitations remain accessible. Counts from bounded lists are labelled recent.
- Validated view, week, step, saved-job, and report navigation survive back/reload. URLs contain navigation values and IDs, never drafts or review text. Late responses from a previous selection cannot replace the current evidence.
- Public reports expose only cleared published content. New drafts preserve the prior public version, and publication does not authorize Google actions. Support 320px screens, 200% zoom, reduced motion, and visible keyboard focus.

## User psychology and copy

- Reduce starting effort: one question bar, concrete examples and anonymous use. Fund selection appears only for a saved clarification or explicit context from a fund card.
- Show an answer before detail. Keep citations/dates visible; expand additional evidence.
- Show honest states: “Checking our sources…”, “Answered from our sources”, “Reviewed by support”, or “This needs a closer review.”
- Keep an existing answer and evidence visible when reopened. Partial answers identify the answered and unresolved scope.
- Keep learning optional: up to one relevant official video and two related FAQ links per answer.
- Connect with Human is deferred; offer official Groww help links without promising a reviewer connection.
- Do not show confidence percentages, invented activity counts, or a zero-latency promise.
- Mobile chat keeps one question/answer column visible. Recent questions and related learning use native disclosures; focusing the composer brings it into view without a sticky overlay covering the answer.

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
- Polish actual question, evidence, and approval flows. Use real job progress, subtle transitions, reduced motion, and keyboard support.

## Post-test Release 1 UI improvements

Begin this pass after [P4's assembled local testing gate](implementation-plan.md#p41--test-the-assembled-app-locally-and-run-evals). Capture concrete issues from the actual app on desktop/mobile and resolve them before deployment; preserve the established brand and source/release contracts.

| Priority | Improvement | Review criterion |
| --- | --- | --- |
| Required | Fix unreadable/overflowing content, unreachable controls, focus/keyboard failures and unclear failure/review states | Users can complete the supported journey on narrow screens, zoom and keyboard navigation without losing their question |
| Required | Make answer delivery, BER/TER, effective/check dates, missing conditions, partial scope and external resources distinguishable | The presentation accurately explains the stored evidence/outcome and never implies an unsupported fact or approval |
| Required | Clarify reviewer target versions, pending edits, published pulse versus draft, and unknown actions | Reviewers can inspect the exact target/payload; stale or blocked actions remain visibly unavailable |
| Recommended | Improve spacing, typography, contrast, navigation, question starters and theme/count scanning | Useful content is easy to find; extra decoration does not obscure evidence, status or controls |
| Optional | Add restrained transitions or accessible components only where they improve a demonstrated interaction | Reduced motion works; no invented activity/progress, heavy dependency or delayed answer display |

Walk through five practical tasks: submit and reopen a saved question; inspect its official source/date and learning links; find official help while retaining an answer; find a published week; log in and inspect an exact source/draft/publication/action preview. Include empty, partial, long-content and failure states. Source browsing and navigation must not submit questions or regenerate content.

Keep a short before/after issue record and screenshots for the changed journeys. Verify all six public screens and the reviewer workbench on desktop, 320px/mobile layouts, zoom, keyboard and reduced motion. Check semantic headings, labels, contrast, focus restoration and status announcements. Keep the composer reachable above the mobile keyboard and preserve saved chat state during tab changes.

Rerun affected browser/API/eval assertions and contract/type/build checks after the improvement pass. Pure visual changes need targeted UI regression; changes to text semantics, source rendering, submission, privacy or approval behavior also need their corresponding assembled-system checks. [P4](implementation-plan.md#p42--improve-the-ui-then-verify-it-locally-again) owns the exit gate and deployment dependency; Evaluation owns actual UI verification evidence.

## States and recovery

| State | User-visible response |
| --- | --- |
| Empty | Explain how content arrives; label demonstration data clearly |
| Queued / working | Show persisted stage/elapsed time; no invented progress percentage |
| Answer available | Show answer/citation/date and accurate delivery label; offer official Groww help |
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



## P4.2 question-first simplification

- Ask for the question first. No routine fund dropdown appears on Home, new chat or an answered question. A fund picker belongs only to a genuine saved clarification; an explicit fund-card context is removable and is not inherited by the next question.
- General exit-load meaning requests use a reviewed official definition without selecting a fund. A request for an exit-load rate still needs a verified scheme. Missing source evidence remains an accurate limitation, never a guessed value.
- Keep recent questions collapsed and show related learning below the answer. Navigation uses short labels; the homepage avoids duplicate starter and library lists.
- Learning uses one search field, visible content filters and collapsed reviewed explanations. Fund cards spell out NAV/BER/TER, retain exact dates/sources, and show unavailable values honestly.
- Weekly reports lead with review counts/themes and exact quotes. Question signals sit in a separate disclosure with their origin and question week; partial reports point to the exact reviewed summary for limitations.
- Motion is limited to a short positional transition for an already checked answer. Text appears immediately; reduced motion disables movement. Native disclosures and visible focus/keyboard navigation remain usable without animation.

[Before/after evidence](../data/evals/p42-20261221-verified/README.md) owns screenshots and issue resolutions; Evaluation owns verification results. No user-study or broad accessibility certification is inferred from these checks.


## Weekly Pulse dashboard details

Adapt M3’s overview/stat/theme/trend hierarchy to this app’s existing brand and published data. Keep three simple views: Overview, Weekly report and Trends.

- Overview shows included review totals, primary-label assignment coverage, reviews linked to topics and the number of approved quotes. Generic/unclassified labels are separate from topic counts; assignment coverage is not semantic accuracy or report completeness.
- Show the full published topic distribution with code-derived shares of the review denominator; retain the top-three published inspection ideas without inventing actions for other categories.
- Keep question origins/weeks and shown recurring-group totals distinct from review counts and unique investors. Show the current active knowledge library with a clear current-versus-historical label.
- Trends show published weekly sample totals only. With one week, explain that another published week is needed; no synthetic previous week or app-quality claim. Theme/sentiment comparisons require comparable reviewed metadata.
- Sentiment, star-rating, feature-request and journey analytics are not inferred from the available published fields. Methodology discloses those gaps. Raw reviews, full quote contexts, draft runs and private operations remain in Reviewer Mode.
- Week changes reset the selected dashboard view. Tabs support keyboard navigation; charts retain visible counts/text and work on narrow screens without color-only meaning.
