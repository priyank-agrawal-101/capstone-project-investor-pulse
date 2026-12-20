# Product positioning and brand

Owns positioning hypotheses, brand choices, and public voice. [Product brief](product-brief.md) owns audiences/use cases; [UX](ux-design.md) owns visual implementation.

## Positioning hypothesis

- **Category:** investor-support and product-feedback workbench.
- **Promise:** answer supported factual questions without a human-review wait and turn recurring confusion into useful product insight.
- **Difference:** reviewed explanations become reusable knowledge with visible official sources and a feedback connection.
- **Distinctive moment:** a later answer shows that it reused an approved explanation created from a recurring question.
- **Trust:** source dates, honest gaps, and accurate automatic/human-reviewed delivery labels; avoid implying account access or Groww affiliation.

This is a hypothesis to validate with investors and Support/CX users, not a completed market study.

## Selected brand

| Element | Choice |
| --- | --- |
| Display name | **InvestorPulse** |
| Tagline | **Your questions, answered and sourced.** |
| Hero support line | Clear answers. Official sources. No jargon. |
| Short descriptor | Sourced answers about investing |
| Trust line | Independent. Built on public sources. We never ask for your login and never give investment advice. |

- **Name rationale:** "Investor" is general, so it is not tied to mutual funds; "Pulse" links the public question flow to the Weekly Pulse.
- **Tagline rationale:** "Sourced" is a claim the product must keep on every answer: one official link and a last-checked date (R03). A limitation, evidence gap, or service notice must say plainly that it has no source.
- **Considered and not chosen:** FundBridge and FolioSignal were dropped as too fund-specific or less supportive of the answers promise.
- **Runtime identity:** package `investorpulse`, frontend `investorpulse-web`, storage `/data/investorpulse/`, and environment prefix `INVESTORPULSE_`. Future display-brand changes need not trigger another runtime migration; explicit identifier changes require coordinated configuration and storage updates.
- **Availability:** no trademark, domain, or app-store check has been done. No commercial name availability is claimed; complete that check before wider public use.

Later brand work: logo direction, typography, colour personality, illustration style, and motion language.

## Voice and claims

- Use familiar words, short explanations, and useful next actions. Show an answer or status before system details.
- Be clear about supported scope without filling every screen with disclaimers.
- Separate our human-review queue from official Groww contact links.
- Say what the sources support. Do not claim guaranteed accuracy, regulator approval, comprehensive support resolution, or savings that have not been measured.
- Do not promise speed ("in seconds") without a measured workload; use "straight away" or "as soon as checks finish".
- Avoid "every question answered", "verified", "advisor", "guru", "recommended", and "best". Declined and unsupported questions exist, and the product gives no advice.
- Show trust through specific behaviour: source, date, honest limits, no credential requests, a person when needed. Do not rely on adjectives such as "trusted" or "reliable".

### Key user-facing moments

| Moment | Copy direction |
| --- | --- |
| Automatic answer | "Answered from our sources" with the last-checked date |
| Human-reviewed answer | "Reviewed by our support team" |
| Evidence gap | "We couldn't find this in our sources, so we won't guess. Want a person to take a look?" |
| Advice question | "We can't recommend what to invest in, but we can explain how this works." |
| Sensitive details typed | "Please don't share personal or login details here. Ask your question without them." |
| Source may be stale | "This source may have changed since we last checked. Please confirm on the official page." |
- Avoid model names, token budgets, architecture terminology, and generic AI imagery in investor flows.

## Design stage

Use the verified frontend-design/shadcn references in UX after the core journeys work. Build with real questions, source dates, reviews, and failure states. Add subtle purposeful motion and reduced-motion support; delight should come from clarity and useful evidence.

Positioning validation records comprehension, usefulness, and trust. Evaluation owns measurements; this file captures the resulting brand/claim decisions.
