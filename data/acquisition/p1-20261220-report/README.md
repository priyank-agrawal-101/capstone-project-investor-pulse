# P1.1 acquisition receipt

Official snapshots and candidate evidence; no corpus admission, backend import, model call or external write.

| Measure | Observed |
| --- | ---: |
| network_attempts | 120 |
| successful_network_captures | 118 |
| failed_network_attempts | 2 |
| snapshot_reprocessing | 42 |
| distinct_sources | 120 |
| unique_snapshot_hashes | 118 |
| platform_identity_matches | 30 |
| amc_identity_matches | 13 |
| exact_same_date_nav_matches | 30 |
| scheme_documents | 30 |
| schemes_with_documents | 15 |
| expense_pairs_verified | 30 |
| new_help_candidates | 18 |
| official_candidate_urls_in_manifest | 154 |
| admitted | 0 |
| model_calls | 0 |
| external_writes | 0 |

## Evidence and remaining work

- [Coverage delta](coverage-delta.json): 30 frozen schemes, source identity, dated expense joins, document/page locations and unresolved terms.
- [Acquisition backlog](acquisition-backlog.json): missing HDFC primary documents, unavailable Groww pages and acquired candidate review.
- [Expense joins](expense-joins.json): unique group/Direct Plan/date checks; no inferred ISIN export key.
- [NAV joins](nav-joins.json): exact code/ISIN/Direct Growth and same-date values.
- [Candidate records](candidate-records.json): complete selected PDF pages, general Help procedures and education, all pending review.
- [Receipt and hashes](receipt.json); [prior manifest](source-manifest-before.json) and [extended manifest](source-manifest-after.json).

Groww Liquid SID page 6 contains the explicit Day 7 exit-load row. P1.2 must verify document date, applicability/addenda and complete table rendering before answer admission.
HDFC's prior AMC access denial is preserved. The inspected AMFI catalogs did not provide selected HDFC SID/KIM links; no access control was bypassed or URL guessed.
The first XLSX parser misses and PDF font-support limitations remain preserved. Corrected extraction reuses the same hashes without network retries; acquisition and reprocessing counts are separate.
Different NAV dates and minimum/availability bases remain visible. PDFs/education still require currency, identity, scope, extraction and retrieval qualification under P1.2–P2.
