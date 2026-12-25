# Methodology and Regulatory Citation Standards

Release: `2026-12-22-v2` + `2026-12-23-universe-v1` + `2026-12-23-deadlines-v1` + `2026-12-24-rulebook-v1` (plus v5 supplements) | Toolkit Version: `2.2.0` | API Version: `2.2.0`

Rural Health Desk publishes this open-data toolkit to give rural hospital CFOs, external CPA firms, State Offices of Rural Health (SORHs), hospital associations, researchers, journalists, and AI assistants a single verifiable public-record reference for rural hospital finance, federal funding, and `2 CFR Part 200` operational compliance.

## 1. Primary Federal and State Data Lineage

Every quantitative metric in this repository traces to an official public source:

- **Hospital Financials (`CMS HCRIS Form 2552-10`):** Net patient revenue, total operating expense, operating margin, days cash on hand, payer-mix shares, contract labor expense, FTEs, beds, and fiscal-year labels come from public CMS Medicare Cost Report filings. Unreported fields remain `NULL`.
- **Shortage and Quality Context (`HRSA Data Warehouse` and CMS Care Compare):** Primary care and mental health HPSA scores, MUA/MUP designations, Birthing-Friendly status, and median ED transfer times come from public federal datasets.
- **Federal Obligations and Outlays (`USAspending.gov`):** State-level Rural Health Transformation Program (RHTP) obligations, outlays, unspent percentages, and subaward counts reflect published USAspending.gov records. Note that federal outlay figures lag state reimbursement drawdown schedules.
- **Executed State RHTP Awards (`Official State Notices` and `USAspending.gov` FSRS):** Every row in `data/rhtp-award-actions.csv` (`1,435` actions across `763` funded hospitals, including `25` Washington obligated pool participants with honest `NULL` award amounts) links directly to an official HTTPS `.gov` or administering state portal URL. Letters of intent, pending recommendations, California recommended-only lists, and CMS-review-contingent lists are excluded from executed award totals.
- **2027 Multi-Grant Funding Calendar (Live API v1.4.0+):** Compiles active Grants.gov opportunities, verified state RHTP RFAs, standing federal programs (USDA Rural Development Community Facilities, FCC Rural Health Care, HRSA Flex/SHIP), and 50-state Year 2 RHTP cycles with all expired deadlines excluded fail-closed as of the release reference date (`2026-12-22`).
- **Expanded Rural Healthcare Safety-Net Universe (Toolkit and API v2.0.0, Release `2026-12-23-universe-v1`):** Expands beyond the 1,839 rural hospital baseline to cover the full rural safety-net across CMS PECOS Federally Qualified Health Center enrollments (`1,542` orgs / `11,136` sites), CMS PECOS Rural Health Clinic enrollments (`2,449` institutional orgs / `5,581` clinics classified as `provider_based` vs. `independent_or_group`), and `986` curated non-hospital rural community safety-net grantees (`behavioral_health_cmhc`, `county_public_health`, `rural_ems_fire_medical`, `tribal_ihs_health`). Cross-dataset awards (RHTP, HRSA, SAMHSA, IHS, CDC, USDA `10.766`/`10.855`) are deduplicated across FY2024-FY2027 records; FCC USAC RHC telecom subsidies are excluded from `2 CFR 200.501` Single Audit exposure totals because USF subsidies are not federal financial assistance subject to Single Audit; sole-proprietor individual physician RHC records (`42` orgs / `45` sites) without an institutional clinic DBA are excluded fail-closed to maintain strict zero-PII standards (`88` additional sole-proprietor legal names are mapped cleanly to their institutional clinic DBA).
- **Canonical 2027 Rural Grant Deadlines and Opportunity Matching Engine (Toolkit and API v2.1.0, Release `2026-12-23-deadlines-v1`):** Publishes the 10th ZSTD Apache Parquet table (`data/rural_grant_deadlines.parquet`, `95` verified active/upcoming opportunities: `54` State RHTP Year 2 RFA entries covering all 50 US states plus `41` verified federal rural healthcare NOFOs across HRSA BPHC/FORHP, USDA Rural Development, SAMHSA, IHS, CDC, FCC, and ASPR). Every dated close date is enforced fail-closed at `>= 2026-12-23` (zero expired 2025/2026 listings), every federal URL is strictly `.gov`, every state portal URL is verified against the 50-state portal audit, and every opportunity is mapped to canonical safety-net organization classes to power cross-universe matching across all `6,816` tracked organizations (`GET /v1/deadlines`, `GET /v1/organizations/{id}/match-grants`, `GET /v1/states/{code}/rfa-brief`).

## 2. Legal-Entity Alias Reconciliation and Missing-Value Integrity

Independent rural hospitals frequently receive public grants through affiliated legal entities such as county hospital service districts, public hospital authorities, or hospital foundations.

- When an official award notice names a governing district or foundation rather than the operating hospital DBA, Rural Health Desk links the award to the operating CCN only after verifying public alignment, tags `is_alias_entity = 1`, preserves the exact `named_recipient` string, and attaches the direct `source_url`.
- Unmatched hospitals (`1,076` of `1,839` tracked rural hospitals in Release `2026-12-22-v2`) strictly store blank / SQL `NULL` for `total_verified_facility_awards_usd`, never `0`. Washington obligated pool participants (`25` hospitals) also preserve strict `NULL` dollars rather than fabricating per-hospital splits.
- Parent health-system awards (`is_system_award = 1`) are isolated from facility-level award totals so multi-hospital system awards are not double-counted onto individual rural campuses.
- Zero invented win probabilities, zero synthetic narrative extrapolations, and zero personal contact information are published anywhere in this dataset.

## 3. Cryptographic SHA-256 Receipt-Replay Verification

Every release bundle and live REST/MCP API response enforces deterministic reproducibility:

1. **Manifest Integrity:** `data/release-manifest.json` records the exact byte size, row count, and SHA-256 digest of every file in the release. Git `.gitattributes` marks `data/* -text` and `warehouse/*.parquet binary` so checkouts on Windows, macOS, and Linux preserve byte-exact hashes.
2. **Embedded Snapshot Digest:** The live Worker (`https://api.ruralhealthdesk.com`) bundles the immutable snapshot directly with zero database, KV, R2, or secret bindings, and exposes `worker_snapshot_sha256` (`4f5a72750cf749f47333bc49bae0b91f43b64a4bb79dfc48c562307204be3738`) on `/v1/health`, `/.well-known/mcp.json`, and every response `receipt`.
3. **Executable SQL Receipts:** Every analytical REST and MCP call returns `receipt.equivalent_sql`, which replays natively in DuckDB inside `data/` with zero SQL translation (for example, `QUANTILE_CONT`, `COUNT(*) FILTER`, and `LIKE ... ESCAPE '\'`).
4. **Exact Integer-Cent Math:** Compliance evaluators (`/v1/budget-shift-check` and `/v1/admin-cap-check`) perform all dollar and percentage comparisons in `BigInt` integer cents using half-up rounding, preventing IEEE 754 binary floating-point boundary errors.

## 4. `2 CFR Part 200` and `P.L. 119-21` Citation Standards

Rural Health Desk distinguishes statutory limits, agency program guidance, and Uniform Guidance rules explicitly:

- **RHTP Statutory Authorization and 10% State Admin Cap (`P.L. 119-21` Sec. 71401, `42 U.S.C. 1397ee(h)`):** Authorizes the 5-year, $50B CMS Rural Health Transformation Program and caps **state-level** administrative expenses at 10%. It is not automatically a subrecipient hospital cap; hospital subrecipient limits are governed by the executed state subaward agreement.
- **CMS RHTP Program Guidance Budget-Period Caps (distinct from statute):** State budget-period ceilings limit full EHR replacement to 5% (where a HITECH-certified EHR was already in place as of September 1, 2025), Category B payments for healthcare items or services to 15%, and Category J capital and infrastructure (eligible CMS-prior-approved minor alterations and existing equipment replacement) to 20%. Major renovations, major expansions, new ground-up construction, and broadband infrastructure are barred. Category E workforce recruitment and retention carries a 5-year rural service commitment.
- **October 1, 2025 Federal Procurement Thresholds (`FAC 2025-06 / FAR 2.101`, incorporated in `2 CFR 200.1`):** Default Micro-Purchase Threshold (MPT) = `$15,000` (stricter local limits govern under `2 CFR 200.318(a)`; annual written self-certification allows up to `$50,000` under `2 CFR 200.320(a)(1)(iv)`). Default Simplified Acquisition Threshold (SAT) = `$350,000`.
- **Suspension, Debarment, and Restricted Telecom (`2 CFR 180.220(b)`, `2 CFR 180.300`, `2 CFR 200.214`, `2 CFR 200.216`):** Non-exclusion verification applies at `$25,000` and regardless of amount for covered audit services and transactions requiring federal-official consent. `2 CFR 200.216` bars covered telecommunications and video surveillance equipment/services (Huawei, ZTE, Hytera, Hikvision, Dahua).
- **October 1, 2024 Uniform Guidance Updates (`89 FR 30046`):**
  - `2 CFR 200.501`: Single Audit threshold raised from `$750,000` to `$1,000,000` for fiscal years beginning on or after October 1, 2024. Proprietary (for-profit) entities are governed by `2 CFR 200.501(i)` for pass-through subawards and `2 CFR 300.218(d)` for direct HHS awards.
  - `2 CFR 200.414(f)`: De minimis indirect cost rate raised from 10% to 15% of MTDC.
  - `2 CFR 200.1`: MTDC subaward exclusion threshold raised from `$25,000` to `$50,000` per subaward, and equipment capitalization threshold (`2 CFR 200.313`) raised from `$5,000` to `$10,000`.
- **Budget Revisions (`2 CFR 200.308(i)`):** Authorizes the awarding agency to restrict cumulative transfers among direct-cost categories exceeding 10% of the last approved total budget (including cost share) when an individual award's Federal share exceeds the `$350,000` SAT. Stricter state pass-through thresholds take precedence.
- **Pre-Award Cost Policy and Competition Firewall (`2 CFR 200.404`, `200.459`, `200.460`, `200.319(b)`):** Proposal preparation costs are generally indirect under `2 CFR 200.460`. Under `2 CFR 200.319(b)`, any contractor developing specifications, requirements, or statements of work for a procurement is excluded from competing on the resulting contract.

## 5. Privacy, Zero-PII, and Operational Boundary

- **Zero Observability Logging on Live Edge:** The Cloudflare Worker sets `observability.enabled = false` and returns `Cache-Control: no-store` on compliance calculators, eligibility checks, deadline queries, PBC crosswalks, hospital comparisons, and filtered hospital searches. Free-text line descriptions passed to `check_budget_shift` are screened in memory and never echoed or logged.
- **Zero PII / Zero PHI:** Automated CI checks reject email addresses, disallowed PII column headers, service pricing figures, em dashes, and exclamation marks across every repository file.
- **Non-CPA / Non-Legal Notice:** Rural Health Desk delivers operational public-record synthesis and grant documentation support only, never CPA audit opinions or legal counsel.
