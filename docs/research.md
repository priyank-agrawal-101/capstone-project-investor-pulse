# Data research

Checked: 20 December 2026. This document owns source findings, expense interpretation, review-evidence rules, and seed preparation. [Evaluation](evaluation.md) owns scores; the [manifest](source-manifest/README.md) owns URLs.

## Data coverage

| Dataset | Captured evidence | Use / limitation |
| --- | --- | --- |
| Fund snapshots | HDFC/Groww Direct Growth records, matched to AMFI NAV identity | Dated facts, minimums, availability, complete exit-load wording |
| AMFI expense exports | Direct-plan BER/TER and disclosure dates | Verified labels; export uses NSDL group codes, not ISIN keys |
| Groww Help | 49 captured answers; 44 selected for initial scope | Includes newly verified MF investment charges, redemption charges, and exit-load pages |
| Education | AMFI basics; SEBI KYC/security/CAS/SCORES and category circular | Selected factual passages; official status does not make every passage eligible |
| Play Store | 11,343 sanitized reviews; 10,636 across twelve completed weeks, plus 707 in the current partial week | Observed India/English sample; not store-wide completeness |
| Other sources | Empty Apple feed; historical Kaggle/Hugging Face data; limited community access | No current pulse dependency or investment grounding |
| Videos | Channel metadata inspected | One optional SIP product-education link; no library or transcript grounding |
| Homepage myth/fact cards | Verbatim fragments from two AMFI investor-education pages (Myths & Facts, Direct Plan) and Groww's BER update (1 October 2026), [captured](../data/research/home-insights.json) 20 December 2026 | Five pending candidates; a card loads only if every quoted fragment was found on the live page. AMFI pages show no publication date, so they use snapshot dates. Rupee minimums vary by scheme and are attributed to AMFI. Cards are not answer evidence |
| P1.1 official acquisition | Immutable public-source response snapshots, Groww SID/KIM/addenda and additional Help/education candidates | [Receipt](../data/acquisition/p1-20261220-verified/README.md), per-scheme locations and remaining gaps; reviewer qualification is separate |

[Source checks](../data/research/claude-review-followup.json) retain valid additions and deprecated AMFI URLs that returned 404. The SEBI KYC FAQ has extractable text; the infographic needs OCR and stays excluded. HDFC AMC access was denied; captured platform facts remain distinct from absent AMC corroboration.

## Expense basis: resolved

- **BER:** the scheme's base management/operating expense.
- **TER:** the broader expense, including BER and applicable trading/statutory components.
- Groww's [official update](https://groww.in/updates/groww-now-shows-base-expense-ratio-instead-of-total-expense-ratio) states that its primary display changed to BER on 1 October 2026.
- Captured fund HTML still shows an unqualified `expense_ratio` alongside a different `base_expense_ratio`. Do not infer basis from that screen label alone.
- The [AMFI disclosure](https://www.amfiindia.com/ter-of-mf-schemes) confirms the base field as BER and the other field as TER for the captured dated records. [Per-fund proof](../data/research/fund-expenses.json) retains values and matching method.
- Example: HDFC Flexi Cap Direct Growth is **0.55% BER / 0.73% TER, as of 17 December 2026**. Neither is a separate bank-account deduction.

```mermaid
flowchart LR
  F[Fund code and ISIN] --> N[AMFI NAV scheme name]
  N --> G[Unique expense-disclosure group]
  G --> D[Direct plan and same date]
  D --> V[Labelled BER and TER]
```

Rules for using expenses:

- Preserve value, percentage unit, basis, plan, source, and effective date together.
- Distinguish both verified figures for a general expense question. Never substitute BER for TER or infer a missing component.
- Compare AMC/platform figures only after checking **basis, plan, date, and units**. An unexplained difference stays unresolved.
- Do not repeat the AMFI page's placeholder GST rate; quarantine incomplete text.
- Keep NAV date, expense date, publisher date, and last-checked time separate.

## Other source-quality rules

- Resolve names/redirects to identity; renamed URLs and plan variants do not create additional schemes.
- Exclude contradictory `category_info`, its tax helper text, and historical `nfo_risk`. Use verified scheme/category evidence.
- Preserve fee ladders. Specific scheme terms take precedence over generic claims such as “liquid funds usually have no exit load.”
- Groww Liquid's original platform capture omits the day-seven row. The [acquired SID candidate](../data/acquisition/p1-20261220-pdf-validation/records.json), PDF page 6, explicitly lists Day 7 at 0.0000%. Verify the document's date, applicability and addenda and preserve the complete ladder before admission; the original platform omission remains preserved.
- Respect availability flags. HDFC Defence's unavailable lump-sum mode does not mean a ₹0 minimum.
- An HTTP 200 shell is not an answer. Admit extracted text and retain valid snapshots after failed refreshes.
- Official procedures can direct users to another service; the app must not collect the identifiers that service requests.
- Groww AMC's official `/downloads` catalog publishes the selected SID/KIM links on `assets-netstorage.growwmf.in`. Preserve that parent discovery provenance and scope; acquisition from the linked host does not grant backend admission.
- P1 snapshots under `data/acquisition/` are unreviewed official preparation assets, outside frontend public assets and private feedback imports. Raw bytes, redirects, response hashes and extractor versions remain immutable.
- Treat download modification times as transport/catalog metadata, not financial effective dates. Different AMC/platform NAV dates and minimum/availability bases cannot be silently corroborated.

Source currency and exclusions at admission follow [Architecture's versioned contract](architecture.md#versioned-admission-and-source-currency). Conflicting or unresolved document dates/terms stay outside active evidence. A labelled Help capture date is a snapshot basis, not an inferred publication date. Historical snapshots and failed acquisitions are retained for audit even when excluded from answering.

## Additional resources

The [resource snapshot](../data/research/additional-resources.json) records newly checked sources; URLs live in the manifest.

| Resource | Finding | Release 1 use |
| --- | --- | --- |
| AMFI-hosted SID | Groww Money Market Fund, 62 pages, dated 30 October 2026 | Scheme-specific reference; outside the selected roster until ordinary identity/fact admission passes |
| Groww Client Guidance | 17-page equity-client guidance | Selected security/grievance background; not mutual-fund fee authority |
| Get to Know Groww | App how-to channel and tutorial metadata captured | Relevant bounded learning links after content review; no transcript grounding |
| Groww support contacts | Institutional email agrees; widget phone differs from article/channel | Default to official contact-page link; retain the discrepancy before enabling direct phone links |

Institutional contacts are curated references, not investor contact data. Investor-requested handoff is deferred; official Groww links remain separate from protected reviewer exception handling. Feature Requests owns the user's email-flow decision.

## Review evidence

Headline window: **7–14 December 2026, end exclusive, Asia/Kolkata**.

| Evidence detail | Count |
| --- | ---: |
| All reviews in the week | 830 |
| Fewer than four words | 598 |
| At least four words | 232 |
| At least ten words, any rating | 116 |
| At least ten words and rating ≤3 | 66 |
| Charge-related keyword hits | 24 |
| Explicit BER/TER/expense-ratio mentions | 0 |

[Audit metadata](../data/research/weekly-evidence-audit.json) owns the calculations. Keyword hits are diagnostics, not validated themes. Charges mentions do not prove BER confusion. The expense explainer is supported by the official change and incoming questions; do not label it an observed BER review theme without evidence.

```mermaid
flowchart LR
  W[Sanitized reporting week] --> C[All reviews retained in counts]
  W --> P[Privacy-safe quote candidates]
  P --> Q[Length and specific meaning]
  Q --> H[Context and human review]
  H --> E[Exact quote spans]
  C --> O[Weekly pulse]
  E --> O
```

Quote-selection policy:

- Existing `verbatim_quote_eligible` means **unchanged/privacy-safe**, not meaningful evidence. Keep a separate `evidence_suitable` decision.
- Exclude spans shorter than four words; prefer ten or more. A specific 4–9-word quote can pass explicit context review.
- Select at most 30 words per exact contiguous span; retain the full review for context. Do not rewrite quotes.
- Reject vague, misleading, identifying, or advice/performance-promoting excerpts. Rating aids prioritisation; it is not a sentiment or eligibility gate.
- Keep all reviews in the denominator. Show generic/unclassified counts instead of inventing topics.
- Use R05's total quote requirement; do not create an extra per-theme quota. Missing suitable weekly evidence produces a partial result.
- Optional trailing four-week context has its own dates/counts; it cannot supply headline-week quotes or alter its totals silently.

The collector removes raw identities before saving, filters detectable identifiers, and withholds uncertain text. Privacy-test evidence and limitations live in Evaluation. Feedback quotes describe reported experiences; they do not establish official fund facts.

## Deployable seed and source use

- A full selected-week CSV candidate is prepared under ignored `data/private/seed-candidate/`.
- Its [safe manifest](../data/research/seed-candidate-manifest.json) records source, period, count, and hash. It records the historical **unapproved candidate**; it does not grant activation or redistribution permission.
- Complete privacy/context review and a source-use/reuse check. Public access alone does not establish redistribution permission. The subsequent [checked clearance/import receipt](../data/evals/p3-20261221-live-verified/feedback-import.json) records the user’s explicit internal-AI/public-quote clearance for this exact 830-row seed and the protected conversion hashes; preserve the historical manifest unchanged. This clearance is separate from the [exact artifact approvals](../data/evals/p3-20261221-review-ready/human-actions.json).
- Import through an authenticated backend CSV path into persistent storage. Do not rely on ignored files reaching Railway or expose text in Vercel assets.
- Preserve existing data during import/restart; verify counts/hash. If reuse is unresolved, use an appropriately authorised export through the same path.

## Retrieval and reproducibility

- Use exact scheme/field lookup for fund facts and scoped BM25 for support/education.
- Corpus growth exposed a generic-ranking miss; the scoped prototype addresses it. Failed and improved runs are preserved in Evaluation.
- Agentic RAG must choose tools, check sufficiency, and make bounded alternate searches. Fixed lookup alone does not satisfy R02.
- Dense/vector retrieval remains unbenchmarked; add it only if held-out evidence justifies it.

### Reproduce the research

Dependencies are pinned in [requirements-research.txt](../requirements-research.txt). Collectors ran on Python 3.9.6; application setup uses the runtime in Architecture.

```sh
.venv/bin/python scripts/research_data.py
.venv/bin/python scripts/research_reviews.py
.venv/bin/python scripts/research_followup.py
.venv/bin/python scripts/research_review.py
.venv/bin/python scripts/research_additions.py
.venv/bin/python scripts/research_audit.py --output-name audit-next
.venv/bin/python scripts/research_manifest.py
```

Collectors refuse to overwrite first snapshots. Audit names must be new. Preserve source/review snapshots and original adverse runs before comparing changes.

P1 uses the existing transport and XLSX/parser helpers with named immutable batches. Install the research dependencies, including PDF font support:

```sh
.venv/bin/pip install -r requirements-research.txt
.venv/bin/python scripts/research_acquire_p1.py --stage documents --catalog-batch p1-20261220-document-catalogs --output-name p1-documents-next
.venv/bin/python -m unittest discover -s evals/tests -q
```

Other acquisition stages are `catalogs`, `document-catalogs`, `core`, `support` and `education`. `--catalog-batch` supplies an existing catalog for core/documents; the frozen handoff catalogs are the defaults. `validate --source-batch NAME` reprocesses immutable snapshots without another request. Imports/reads do not run these collectors automatically.

`research_finalize_p1.py --output-name NEW --batches NAME ...` reconciles the selected completed batches, validates hashes, prepares the coverage delta/backlog and extends the single source manifest while preserving previous attempts. [The verified receipt](../data/acquisition/p1-20261220-verified/receipt.json) pins this run's batch names, code/dependency identities and preserved input hashes. The original manifest renderer retains later acquisitions and the owned submission/acquisition sections.

P1.2 prepares the acquired bytes locally through the same research pipeline:

```sh
.venv/bin/python scripts/research_prepare_p1.py --source-batch p1-20261220-verified --output-name p12-next
.venv/bin/python -m unittest discover -s evals/tests -q
```

The command verifies the candidate-record and snapshot hashes before creating a new immutable directory under `data/preparation/`. [The prepared receipt](../data/preparation/p12-20261220-final/README.md) links versioned source, identity, fact, passage, document, coverage, conflict and quarantine records. Facts use decimal strings, explicit units, field locations, independent dates and availability; catalog application minimums retain their new/existing investor conditions separately from platform investment minimums. A missing lock-in or unavailable mode remains a gap.

HTML keeps complete procedure steps, qualifications, headings, tables and links. PDF passages keep selected pages and term continuation pages, raw text and supplementary table layout. Layout parser warnings withhold that layout; the default extracted text remains separately inspectable. Complete blocks above the configured 16,000-character preparation ceiling are quarantined without truncation; P2 still owns its smaller retrieved-token budget. Document fact records use `document_date`/`document_issue` when financial effective dates are unknown. Issue dates are distinct from historical circular/effective-date mentions, and applicable addenda stay linked for version review. The excluded KYC infographic has a metadata-only OCR disposition.

These files are preparation assets outside the application's `Corpus` import/public API. Reviewable means ready for P1.3 source-use, currency, applicability and content review. No network request, model call, source admission, feedback import or external effect occurs during preparation or reads.

## Reproduce corpus admission

The [implementation review receipt](../data/admission/p13-p14-20261220-final/README.md) records the user-authorized conservative subset. Use the existing prepared hashes; do not modify research or frozen evaluation inputs to match the result.

```sh
backend/.venv/bin/python scripts/admit_p1_corpus.py --output-name p13-next --store .local/app.sqlite
```

This command performs exact-content implementation review and local activation, using the pinned 30-scheme AMFI NAV/BER/TER proofs and one complete UPI AutoPay procedure. It excludes every other candidate from its subset, requires the expected 90 facts and one procedure, and records coverage gaps. It preserves previously admitted legacy entries and prior corpus builds. A separate temporary store exercises labelled deterministic acceptance questions; the application store receives no acceptance questions or feedback. Use a new output name; the command performs no generation, acquisition, Google effect or deployment.


## PD01 — exact source coverage and scope boundaries

[The verified local admission](../data/admission/pd01-20261221-verified/README.md) extends the existing corpus with 31 exact passages: 15 general support spans and 16 AMC term/facility spans. Earlier decisions, source snapshots and dependency-withdrawal history remain preserved. [Full field dispositions](../data/admission/pd01-20261221-verified/scheme-field-dispositions.json) cover the 30-scheme roster; unresolved values and unavailable modes are never rendered as zero.

- KYC, mandate charges, SIP fee/change/cancellation, folio-linked redemption, safe logout troubleshooting and CAS guidance retain complete qualifications. The UPI AutoPay failure exemption is distinct from generic bank mandate penalties. Undated Help answers use capture dates and make no account-specific promises.
- Exact KIM minimums retain multiples, switch-in and per-option conditions; exit-load spans retain within/after wording. AMC document assets on `assets-netstorage.growwmf.in` require provenance from the official download catalog as well as hash/date/content review. HDFC AMC access failures remain preserved; platform values cannot establish missing AMC terms.
- Groww Liquid SID pages 6–7 support only the first six holding days and the applicable-NAV date basis. Its Day 7 zero conflicts with later prose on pages 34–35 and remains excluded. The separate 3 December amendment suspends IAF until further notice while retaining standard redemption. A supplementary page-reference correction used a new candidate and excluded its prior revision.
- Trading-balance instant withdrawal, trading deposits and stocks/F&O P&L are not promoted into MF answers. Unspecified instant withdrawal requires product clarification. CAS guidance is separate from the still-unverified MF tax-report download location.

Replay local admission with a new output name: `backend/.venv/bin/python scripts/admit_pd01.py --output-name pd01-next`. [Evaluation](evaluation.md#pd01-source-coverage-and-broader-answer-validation) owns actual scores and remaining gaps; [the used-source manifest](source-manifest/README.md#pd01-verified-local-used-sources) owns qualified URL use.

## User-scoped primary evidence review

On 21 December the user excluded HDFC primary acquisition because AI crawler access is blocked. This does not remove dated AMFI HDFC facts. Exact structurally reviewed Groww KIM/SID minima, SIP matrices and two exit-load projections are admitted with document dates and conditions. Same-document Multicap conflicts and missing availability/other lock-in/MF tax-report/Liquid Day 7+ evidence remain explicit. Fresh catalogs returned HTTP 403, so saved dated evidence is not a current-availability promise. [Field dispositions](../data/evals/pd02-20261221-source-dispositions/README.md) retain exact provenance; [Evaluation](evaluation.md#submitted-evals-report) owns results.
