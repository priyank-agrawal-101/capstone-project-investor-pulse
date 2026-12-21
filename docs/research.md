# Data and source policy

This document owns eligibility, preparation and source-use rules. [Source manifest](source-manifest/README.md) owns the used-URL inventory; [Evaluation](evaluation.md) owns scores.

## Corpus scope

The corpus covers 30 unique Direct Growth schemes: 15 HDFC and 15 Groww. Official AMC, AMFI, SEBI and applicable Groww sources support typed facts, scheme terms, general support and education.

| Evidence | Admission rule |
| --- | --- |
| NAV, BER and TER | Exact scheme/plan identity, value, unit, basis and source date |
| Exit loads/minima/lock-ins | Applicable SID/KIM/addenda; complete amounts, multiples, periods and conditions |
| Support procedures | Complete official action-specific passage, prerequisites and exceptions |
| Education | General explanation; cannot substitute for a scheme-specific rate or condition |
| App feedback | Reviewed experience evidence for the weekly loop, never financial authority |
| Tutorials/contact links | Separate curated resources, not reply grounding or an app support-contact service |

HDFC primary acquisition is excluded by user decision because automated access is blocked. Verified AMFI HDFC facts remain admitted. Trading-balance, stocks/F&O and generic tax-report guidance do not establish mutual-fund support coverage.

## Identity, expense basis and dates

- Preserve scheme code/ISIN, AMC, plan, option and verified aliases. Do not merge Direct/Regular or Growth/IDCW records.
- BER and TER are separate disclosed fields. Keep their labels and dates; do not calculate or infer a missing figure.
- Use source-effective dates for facts, document dates for issue/publication, and snapshot dates for retrieval. Keep the date basis explicit.
- Retain amount units, minimum/multiple rules, frequency, instalments, defaults, lock-ins and exit-load conditions.
- Missing values are unavailable, never zero. Conflicting sources remain held for review.

## Preparation and admission

Capture immutable snapshots with canonical URL, source hash and acquisition metadata. Extract exact locations; normalize into typed identities/facts or complete passages. Quarantine broken pages, ambiguous layouts, missing qualifiers and unverified currency.

Review exact content, source role, applicability and supersession before admission. Activation is versioned and checks the expected active corpus. Preserve snapshots and decisions; source changes invalidate dependent knowledge/replies under the architecture contract.

Current [field dispositions](../data/evals/pd02-20261221-source-dispositions/README.md) retain unresolved Multicap duration, Liquid Day 7+, other lock-ins/mode availability and MF-specific tax-report location. Saved dated documents are not a current-availability promise when fresh catalogs are blocked.

## Review evidence and source use

Import only a reviewed completed IST week through private staging. Project date/rating/text/opaque ID; exclude reviewer identities and sensitive text before storage or provider calls. Validate size, rating, date, row shape and uniqueness.

Approval binds the full sanitized CSV's hash/count and intended internal use. Quote reuse requires explicit opt-in. Pulse publication separately checks the exact selected spans and public context. A fetched file is not an approved import; an earlier approval does not clear a later week.

- Deduplicate by anonymous source reference, not names.
- Include suitable feedback across ratings; do not equate low ratings with evidence quality.
- Assign one primary theme or generic/unclassified status. Code owns counts and denominators.
- Keep failed classification and partial source coverage visible.
- Treat quotes as reported experiences, not proven causes or account diagnoses.
- Keep question recurrence, feedback counts and trailing context separate.

## Retrieval and reproducibility

Filter identity, source role, field and conditions before ranking. Frozen datasets remain unchanged; reviewed eligibility/source-ID annotations are separate. Count distinct canonical URLs selected by actual workflows, not candidate inventory size.

| Task | Script / evidence |
| --- | --- |
| Official acquisition and preparation | [research acquisition](../scripts/research_acquire_p1.py), [preparation](../scripts/research_prepare_p1.py) |
| Exact Groww term projection | [prepare_pd02_terms.py](../scripts/prepare_pd02_terms.py) |
| Reviewed term admission | [admit_prepared_terms.py](../scripts/admit_prepared_terms.py) |
| Frozen/held-out/live validation | [evaluate_pd01.py](../scripts/evaluate_pd01.py) |
| Current dispositions and provenance | [field review](../data/evals/pd02-20261221-source-dispositions/README.md), [used sources](source-manifest/README.md) |

Use new output names and hash-pinned inputs. Research/import/read/export/build operations do not implicitly approve content, start paid generation or execute Google effects. Preserve original snapshots, failures and unknown outcomes in their evidence files.
