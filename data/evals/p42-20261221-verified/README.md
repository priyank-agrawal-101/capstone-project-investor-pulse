# P4.2 simpler investor flow

[Final verification](final-verification.json) records the completed local gate and final condition-safe routing; the earlier [verification](verification.json) is preserved. [Layout checks](layout-checks.json) cover six public screens plus reviewer login across desktop, 320px and 200% CSS zoom. Screenshots contain public approved content or login UI; no pending private context is exported.

| Issue | Resolution |
| --- | --- |
| Fund selector shown for every question | Removed from normal composer; picker appears only for saved clarification. Explicit fund-card context is removable and not inherited by a new question |
| General exit-load meaning interpreted as a fund fee | Narrow education route and exact official definition; four variants answered without fund/model calls, while rate requests still need a scheme |
| Three chat columns and mobile tabs | One question/answer column; recent questions and related learning in native disclosures; focusable composer without an overlay covering content |
| Repeated starting choices | Simpler homepage starters/navigation; retained the sourced myth/fact slider |
| Library overload and misleading empty search | Visible search/content filters, collapsed reviewed explanations, accurate empty state; exact NAV/BER/TER labels, dates and unavailable values |
| Dense pulse and ambiguous partial reason | Counts/themes first, exact quotes, separate origin/week-labelled question signals, reviewed summary for coverage limits |
| Keyboard and movement confusion | Reviewer arrow/home/end keys, visible input focus, repeat-Enter guard; Motion position transition on checked answer only, with reduced motion |

Before: [chat desktop](../p4-20261221-ui-before/chat-desktop.png) / [chat mobile](../p4-20261221-ui-before/chat-mobile.png). After: [chat desktop](chat-desktop.png) / [chat mobile](chat-mobile.png), [learning](learn-desktop.png), [pulse](pulse-desktop.png), and other screen/mode images in this folder. Earlier [post-layout capture](../p4-20261221-ui-after/layout-checks.json) is preserved.

The [real production general-question journey](../p42-20261221-general-question/receipt.json) verifies exact reply/citation, reload, stable ownership, handoff, delayed reads and injected read recovery: one question/job/signal/publication, zero model calls. [Concept checks](../p4-20261221-ui-after/concept-checks.json) and [source admission](../p4-20261221-ui-after/concept-admission.json) separate intent/source changes from layout fixtures. [Live family](../p42-20261221-concept-final-family/live.json) requalifies changed routing. Shared application questions were preserved; isolated eval counts do not describe all current user activity.

Reproduce screenshots with `node scripts/verify_ui_layout.mjs p42-next http://localhost:3000` using a new output name. Frontend regression uses a production build; the explicit live corpus check needs configured reviewer credentials. Evaluation owns scores and limits. No pulse/explainer approval or external effect is implied.
