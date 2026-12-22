# Contributing and Documentary Corrections

Rural Health Desk maintains this repository as a verifiable, zero-PII public
record of rural hospital benchmarks and Rural Health Transformation Program
(RHTP) funding actions. State Offices of Rural Health (SORHs), rural hospital
CFOs, state hospital associations, external CPAs, and journalists are welcome to
submit verifiable documentary corrections and toolkit improvements.

## Submitting a Documentary Data Correction

Every figure in `data/` must trace directly to a public primary record. To
propose a correction to a hospital record, award action, or state RHTP summary,
open a GitHub Issue or Pull Request with:

1. **Identifier:** 6-character CMS Certification Number (CCN), `award_id`, or
   2-letter state code.
2. **Field and Value:** The exact file (`rural-hospitals-benchmark.csv`,
   `rhtp-award-actions.csv`, `rhtp-50-state-summary.csv`, or
   `state-signals.json`), current value, and proposed value.
3. **Primary Public Source URL:** A direct, publicly accessible URL supporting
   the correction, such as:
   - An administering state RHTP agency award notice, press release, or portal
     table.
   - A USAspending.gov prime award or subaward record URL.
   - A CMS Medicare Cost Report (HCRIS Form 2552-10) public release or HRSA Data
     Warehouse designation notice.
4. **Effective Date or Fiscal Year:** The award date, CMS fiscal year, or notice
   publication date shown on the primary source.

Corrections can also be submitted through the official Rural Health Desk Open
Data Portal at `https://ruralhealthdesk.com/open-data/`.

Verified corrections are logged transparently in the public correction register
(`rhd://corrections` and `/v1/corrections`) and published in the next immutable
release bundle with updated SHA-256 digests.

## Strict Scope and Privacy Rules

All contributions must obey these non-negotiable rules:

- **Zero PHI:** Never include patient information or protected health data.
- **Zero Executive Contact PII:** Never include CEO, CFO, or staff names, email
  addresses, direct phone numbers, or personal identifiers.
- **Public Verified Records Only:** Do not submit unverified estimates, letters
  of intent, draft applications, or pending award notices that lack an
  official public award publication.
- **Missing-Value Integrity:** Unreported CMS cost-report metrics and unmatched
  hospital award totals remain blank (`NULL` in SQL and Parquet) and are never
  coerced to `0`.
- **Informational Synthesis Only:** Rural Health Desk is not a CPA firm or law
  firm. Pass-through agencies determine subrecipient versus contractor status
  under `2 CFR 200.331`, and hospital management with the hospital's external
  CPA determines Single Audit applicability under `2 CFR 200.501` and verifies
  SEFA reporting.

## Contributing Code, SQL Queries, or Documentation

Before opening a pull request that edits scripts, SQL queries, tests, or docs:

1. Verify release integrity without modifying upstream hashes:

   ```bash
   python scripts/sync_release.py --verify-only
   ```

2. Rebuild the local SQLite, DuckDB, and Apache Parquet warehouse:

   ```bash
   python scripts/build_warehouse.py
   ```

3. Run the complete automated test suite (including native DuckDB receipt replay
   and repo-wide hygiene checks):

   ```bash
   pytest -v
   ```

4. Keep copy plain, clear, and factual. Automated checks reject email addresses,
   service pricing figures, em dashes, and exclamation marks across repository
   files.
