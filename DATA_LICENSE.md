# Data License and Attribution

## Curated Datasets: CC BY 4.0

The curated Rural Health Desk datasets in `data/` (`rhtp-50-state-summary.csv`,
`rural-hospitals-benchmark.csv`, `rhtp-award-actions.csv`, `state-signals.json`,
and `release-manifest.json`) are licensed under the
**Creative Commons Attribution 4.0 International License (CC BY 4.0)**.

Full license text: https://creativecommons.org/licenses/by/4.0/legalcode

You are free to share, copy, redistribute, adapt, transform, and build upon
these curated tables for any purpose, including journalism, academic research,
hospital finance benchmarking, and public policy analysis, provided you give
appropriate attribution.

### Recommended Attribution

> Rural Health Desk Open Rural Hospital & RHTP Funding Dataset (Release 2026-12-22),
> https://ruralhealthdesk.com/open-data/, licensed under CC BY 4.0.

## Upstream Public Records

The underlying primary records remain governed by their original public-record
status:

- **CMS Medicare Cost Reports (HCRIS Form 2552-10):** U.S. federal government
  public domain (17 U.S.C. 105).
- **HRSA Data Warehouse (HPSA and MUA designations):** U.S. federal government
  public domain (17 U.S.C. 105).
- **USAspending.gov Federal Award and Outlay Records:** U.S. federal government
  public domain (17 U.S.C. 105).
- **State RHTP Agency Notices and Subaward Publications:** Public state records
  attributed directly to each administering state agency via the `source_url`
  and `source_label` columns in `rhtp-award-actions.csv`.

## Toolkit Code: MIT License

All scripts, SQL queries, client configuration files, and tests in this
repository (`scripts/`, `queries/`, `mcp/`, `tests/`) are licensed under the
MIT License. See [LICENSE](LICENSE).

## Zero-PII Guarantee

This repository contains zero patient data, zero executive names, zero personal
email addresses, and zero personal phone numbers. Every record reflects
institutional public filings at the hospital, county, or state level.

## Non-CPA and Non-Legal Notice

This dataset and local query toolkit are provided for informational public-record
synthesis and operational reference only. They do not constitute a Certified
Public Accountant (CPA) audit opinion, Single Audit determination, or legal
advice. Under 2 CFR 200.501, federal Single Audit applicability depends on
federal awards expended during a hospital's fiscal year, not simply awards
announced or obligated. The pass-through agency makes the case-by-case subrecipient versus contractor
determination under 2 CFR 200.331. Hospital management and the hospital's
external CPA determine Single Audit applicability under 2 CFR 200.501 and verify
all formal SEFA reporting.
