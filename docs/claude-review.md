# Claude review: brief v0, initial plan, research

> External review-time record. Verified findings and current decisions are in [Decisions](decisions.md); this file is preserved as received.

Reviewed: 20 December 2026  
Scope: product-brief-v0, initial-plan, [research](research.md), checked against saved data in `data/research/`.  
Status: review notes. Web findings come from search snippets and are **not yet fetched or verified**.

## Verified against saved data

- 30 fund records (20 equity, 5 debt, 3 hybrid, 2 commodities).
- 11,343 reviews; 10,636 across 12 completed weeks (matches the weekly sums).
- 830 reviews in 7–14 Dec 2026 (IST, end exclusive).
- 46 Help answers; 41 flagged `release1_eligible`.
- Review CSV/JSONL files and the private HMAC key are gitignored.

## Issues, most important first

| # | Issue | Evidence | Why it matters |
| --- | --- | --- | --- |
| 1 | **Two expense figures, not documented** | All 30 funds have `expense_ratio` and a different `base_expense_ratio` (e.g. HDFC Flexi Cap 0.73 vs 0.55). Search results say Groww moved fund pages to Base Expense Ratio (BER) instead of Total (TER) from 1 Oct 2026. research.md attributes AMC/platform differences to units/dates and never mentions BER vs TER. | "What is the expense ratio of X?" is the headline question. An unlabelled or wrong figure fails the grounding check. |
| 2 | **Weekly pulse data is thin** | Selected week: median review is 2 words; 598 of 830 are under 4 words; 88 are 1–2★; 66 are ≤3★ with ≥10 words. Keyword hits: KYC 4, withdrawal 3, SIP 5, support 34, stocks/F&O 34, charges 24, app performance 17, MF terms 11. All 830 are marked quote-eligible. | Few reviews are about mutual funds. The "3 verbatim quotes" rule needs a minimum-length filter. |
| 3 | **Reviews won't reach the deployed app** | Review files are gitignored. | A fresh deploy has no pulse data. Needs a reviewed seed sample and a reuse-rights check. |
| 4 | **No MF exit-load or charges answers in the Help corpus** | Help topics are withdrawal, KYC, payments-charges, deposit, bank accounts, mandates, SIP. Several eligible "charges" articles are stock-oriented (account opening, maintenance). | Exit load is a core supported question. |
| 5 | **Status drift** | README says architecture/UX are pending, but architecture, ux-design, evaluation, implementation-plan, decisions and playbook exist. | AGENTS.md asks for one current status entry. |
| 6 | **Few usable videos** | 5 of 30 candidates are usable; the rest are rankings, comparisons or performance content (correctly excluded). | Enough for SIP links, not a video library. |

## Additional data to add (unverified candidates)

| Source | Use |
| --- | --- |
| [AMFI TER of MF schemes](https://www.amfiindia.com/ter-of-mf-schemes) (daily, scheme-wise) | Official arbiter for BER vs TER across all 30 funds. Check whether it is keyed by ISIN. |
| [AMFI expense ratio page](https://amfiindia.com/investor-corner/knowledge-center/Expense-Ratio.html) | Official definition for the explainer. |
| [Groww BER update](https://groww.in/updates/groww-now-shows-base-expense-ratio-instead-of-total-expense-ratio) | Explains what the platform field means. |
| [SEBI Feb 2026 categorisation circular](https://www.sebi.gov.in/legal/circulars/feb-2026/categorization-and-rationalization-of-mutual-fund-schemes_99983.html), [AMFI categorisation page](https://amfiindia.com/investor-corner/knowledge-center/SEBI-categorization-of-mutual-fund-schemes.html) | Category definitions ("what is a flexi cap?"). |
| [SEBI SCORES](https://scores.sebi.gov.in/), [SEBI investor site](https://investor.sebi.gov.in/sebi_scores.html) | Official escalation link for refusals and unresolved complaints. |
| Groww Help: [exit load](https://groww.in/help/mutual-funds/order/what-is-exit-load--71), [redemption charges](https://groww.in/help/mutual-funds/order/what-are-the-charges-applicable-for-redeeming--53), [MF charges](https://groww.in/help/mutual-funds/searchable/what-are-the-charges-for-mutual-fund-investments--93) | Core exit-load and charges answers. |
| HDFC AMC TER Excel (hdfcfund.com statutory disclosure) | Pages returned 403 earlier; the file itself may load. Try it. |

## Quick features from existing data

- **Fund fact card** with date badges and a "sources searched" panel.
- **"Why do these numbers differ?" card**: BER and TER side by side. Distinctive, and it matches the 24 charges mentions in reviews.
- **Exit-load ladder** rendered from the conditional text, never collapsed to one rate.
- **Starter question chips** from the 18 golden questions.
- **SCORES or AMFI link on every refusal** (the problem statement requires an educational link).
- **Repeat-question counter**: a single SQL count.
- **SIP video link** on the 15 Help articles that already map a video.
- **Charges-confusion explainer** to demonstrate review → explainer → reuse on real data.

## Recommended steps

1. **Resolve BER vs TER (about 1 hour).** Fetch AMFI TER data, compare with `funds.json`, add an `expense_basis` label to the schema, add golden cases, update research.md.
2. **Add the missing official pages** (Groww MF Help, SEBI/AMFI), re-run Help extraction, check passages.
3. **Fix pulse rules.** Substantive review = ≥10 words and ≤3★. Set a minimum quote length. Use the selected week as headline plus a trailing 4-week window (845 substantive reviews across 13 weeks). Confirm each top theme has 3 eligible quotes before locking the design.
4. **Make a reviewed, deployable review seed** and confirm reuse terms.
5. **Update README status** and open dependencies.
6. **Run the riskiest checks early**: LLM provider key and quota, authenticated MCP, Railway persistence. Then start the foundation slice in [implementation-plan](implementation-plan.md).
