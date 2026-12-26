# Changelog

All notable releases and schema updates for the Rural Health Open Data Toolkit
and public dataset bundle are documented in this file.

## [3.1.0] - 50-of-50 Verified National Open-Data & Intelligence Pack (`2026-12-26-v3.1-intel`, API/MCP v3.1.0)

### Added & Changed
- **3 New ZSTD Apache Parquet Tables (`14` Total in `warehouse/`, Mirrored in `data/`, Manifest `data/v3-intelligence-manifest.json`):**
  - `hospital_financial_stress_v1.parquet` (`1,838` active rural hospitals, `52` columns, 5-year CMS HCRIS financial stress diagnostics, zero negative days-cash artifacts, fail-closed suppression).
  - `rural_cpa_audit_market_v1.parquet` (`117` canonical public GSA FAC rural CPA firms, `21` columns, firm-level aggregates only, strictly zero PII).
  - `state_rhtp_vouchers_50of50_v1.parquet` (`50` of `50` US states verified, `0` fallback stubs, `27` columns covering reimbursement portals, draw cadences, subrecipient administrative/indirect caps, match rules, period-of-performance dates, capital exclusions, and scoring rubric summaries; completes Wave 3 states OH, RI, HI, CA, FL, AR, LA, NH, WI, SC, MI, MD, MA).
- **Live API & MCP v3.1.0 Sync (`31` Read-Only Tools, `7` Resources, `45` OpenAPI 3.1.0 Paths):**
  - Synced `mcp/openapi-chatgpt.json` verbatim from live `https://api.ruralhealthdesk.com/v1/openapi.json` (`45` paths, `v3.1.0`) and upgraded `mcp/server.json` (`31` tools including `search_hospital_financial_stress`, `get_hospital_stress_diagnostic`, `get_rural_cpa_audit_market`, `get_state_rhtp_voucher_spec`, and `compare_hospital_peer_cohort`; `7` resources adding `rhd://stress-index-summary`).
- **Byte-Exact Core Parity Preserved:** Kept all `11` existing Parquet tables and `data/release-manifest.json` (`2026-12-26-batch56`, `worker_snapshot_sha256`: `a4060fe4e2cc62ceee130d8e4bc7d276c5cb904717ed7d8982a84366dea9e613`) 100% untouched.

## 2026-12-25 (v2.3.0)

- Synced `rhd-worker-snapshot.json`, `rural-hospitals-benchmark.csv`, SQLite/DuckDB warehouse, and `rural_hospitals.parquet` to canonical FY 2025 full-year CMS HCRIS parity (`2026-12-25-fy25`: 1,740 FY 2025, 87 FY 2024, 12 NONE; 979 hospitals upgraded; negative Days Cash artifacts suppressed; explicit `fy_label` carried).
- Updated `worker_snapshot_sha256` to `cb2dff4f13abea999ed3c6eb12ca802842a27a94c43108e78da52e0069d9a8ba` and `universe_sha256` to `1be3513dab9a9b1ad072ea7f8ed9a5ea5a0cc87232385c943977cc144fbe4a89` across all public manifests, API/MCP v2.3.0, and docs.

## [2.2.0] - Plain-English Grant Rulebook, Worksheet A-8 & Custom Domain Cutover (`2026-12-24-rulebook-v1`, API/MCP v2.2.0)

### Added & Changed
- **11th ZSTD Apache Parquet Table (`warehouse/rural_grant_rulebook.parquet`, `data/rural_grant_rulebook.parquet`):** `77` atomic federal and 50-state rules (`27` federal/cross-program rules incl. CAH Medicare Cost Report Worksheet A-8 `RHD-AUDIT-005` + `50` state RHTP overlays; `rulebook_sha256`: `37d5c9d1df4db335b098140009a5288846c5a17d475903bff59a5a6b49182a86`), paired with `queries/12_grant_rulebook_conflicts.sql`.
- **2 New REST Endpoints, 2 New Read-Only MCP Tools (24 to 26), & 6th Resource (`rhd://rulebook`):** Synced `mcp/server.json`, `mcp/openapi-chatgpt.json` (`39` paths), `examples/python_api_quickstart.py`, and `README.md` to live `https://api.ruralhealthdesk.com` v2.2.0 (`/v1/rulebook`, `/v1/rulebook/evaluate`, `search_grant_rulebook`, `evaluate_grant_rulebook`, `rhd://rulebook`).
- **Custom Domain Cutover & Regression Guard:** All public MCP configs, docs, SQL queries, and examples point exclusively to `https://api.ruralhealthdesk.com` (enforced by `test_zero_stale_workers_dev_urls`).

## [2.1.0] - Canonical 2027 Rural Grant Deadlines and Opportunity Matching Engine (`2026-12-23-deadlines-v1`, API/MCP v2.1.0)

### Added
- **10th ZSTD Apache Parquet Table (`data/rural_grant_deadlines.parquet`, `warehouse/rural_grant_deadlines.parquet`):** Curated, deduplicated, zero-PII catalog of `95` strictly active and upcoming 2027 rural healthcare funding deadlines (`deadlines_sha256`: `837ff37483bc5ce3fa85e3af0fa93f148fa8d33a82cf8c2c002e25e81619a5d6`, zero expired deadlines prior to `2026-12-23`, zero em dashes, zero double hyphens, zero exclamation marks):
  - `54` `state_rhtp` entries covering all `50` US states with verified official portals, Year 2 pools, and confirmed January 2027 close dates (MO Jan 13, WY Maternal Jan 15, MS EMS Jan 22, WY Healthy Community Jan 29).
  - `41` `federal_nofo` entries across HRSA BPHC Section 330 (`open_confirmed` Dec 30, 2026 and Jan 8, 2027 SAC cohorts), HRSA FORHP, USDA Rural Development Community Facilities and DLT, SAMHSA Behavioral Health/CCBHC/Rural EMS, IHS Tribal Health, CDC Public Health Infrastructure, FCC RHC, and HHS ASPR HPP (`100%` `.gov` URLs).
  - Canonical `data/rural-grant-deadlines-v1.json` and `data/rural-grant-deadlines-manifest.json`.
- **3 New REST Endpoints and 3 New Read-Only MCP Tools (21 to 24 Live Tools):** Deployed live on `rhd-open-data` v2.1.0 (`8 ms` edge startup via lazy Cloudflare Workers Text modules, `observability: false`, zero DB/KV/R2 bindings):
  - `GET /v1/deadlines` / MCP `search_rural_grant_deadlines` (chronological deadline search by `state`, `org_type`, `program_scope`, `status`, `q`, `limit`; `no-store`)
  - `GET /v1/organizations/{id}/match-grants` / MCP `match_safety_net_org_grants` (tailored 2027 state RHTP + federal NOFO matching and `$1M` Single Audit readiness across all `6,816` tracked hospitals and safety-net orgs; `no-store`)
  - `GET /v1/states/{code}/rfa-brief` / MCP `get_state_rfa_brief` (unified single-call 2027 State RHTP Year 2 RFA and Safety-Net Brief)
- **Warehouse, SQL Query, and CI Upgrades:** Added `rural_grant_deadlines` table to `scripts/build_duckdb.sql`, `scripts/build_warehouse.py`, and `scripts/run_query.py`, added `queries/11_open_2027_rural_grant_deadlines.sql` (DuckDB and SQLite parity), upgraded `mcp/server.json` (24 tools) and `mcp/openapi-chatgpt.json` (v2.1.0, 37 paths), and expanded CI and pytest verification across all 10 ZSTD Parquet tables while keeping Release `2026-12-22-v2` and Universe `2026-12-23-universe-v1` digests untouched.

## [2.0.0] - Expanded Rural Healthcare Safety-Net Universe (`2026-12-23-universe-v1`, API/MCP v2.0.0)

### Added
- **Full Rural Healthcare Safety-Net Universe (`data/*.parquet`, `warehouse/*.parquet`):** Expanded the open-data warehouse from rural hospitals alone to `6,816` public organizations covering `19,542` facilities and sites (`$11.96B` disclosed recent funding, `2,159` organizations at `$1M+` Single Audit exposure, `universe_sha256`: `a0812aa1538c4406ab1196216f872a2f43914251ddb2ca7c647a0996f20dc757`) while keeping 100% backward compatibility with the immutable Release `2026-12-22-v2` rural hospital baseline (`1,839` hospitals, `763` funded across `37` states, `4f5a72750cf749f47333bc49bae0b91f43b64a4bb79dfc48c562307204be3738`):
  - `data/rural_fqhcs.parquet` (`1,542` FQHCs, `11,136` CMS PECOS sites, `1,289` funded, `$6.78B`, `1,187` at `$1M+`)
  - `data/rural_rhcs.parquet` (`2,449` institutional RHCs, `5,581` clinics: `1,827` `provider_based` and `622` `independent_or_group`; `444` funded non-hospital-linked, `$1.10B`, `219` at `$1M+`; zero personal-only physician names)
  - `data/rural_safety_net_orgs.parquet` (`986` curated funded non-hospital safety-net orgs across `49` states, `$2.86B`, `356` at `$1M+`: `330` `behavioral_health_cmhc`, `197` `county_public_health`, `149` `rural_ems_fire_medical`, `310` `tribal_ihs_health`)
  - `data/rural_universe_summary.json` and `data/rural-universe-manifest.json`
- **4 New REST Endpoints and 4 New Read-Only MCP Tools (17 to 21 Tools):** Deployed live on `rhd-open-data` v2.0.0 (`7 ms` Worker cold startup, `observability: false`, zero DB bindings): `GET /v1/universe/summary` (`get_rural_universe_summary`), `GET /v1/organizations` (`search_rural_organizations`), `GET /v1/states/{code}/ecosystem` (`get_state_rural_ecosystem`), and `GET /v1/organizations/audit-exposure` (`get_rural_single_audit_exposure`).
- **Unified DuckDB/SQLite View and New Analyst Queries:** Added `rural_safety_net_universe` view in `scripts/build_duckdb.sql` and `scripts/build_warehouse.py`, plus `queries/09_state_rural_safety_net_ecosystem.sql` and `queries/10_cross_universe_single_audit_1m.sql`.
- **Synchronized MCP Registry & OpenAPI 3.1.0:** Upgraded `mcp/server.json` (21 tools) and `mcp/openapi-chatgpt.json` to v2.0.0, expanded `examples/duckdb_rhtp_analysis.py` and `examples/python_api_quickstart.py`, and extended CI and pytest verification across all 9 Parquet tables.

## [1.7.0] - Release `2026-12-22-v2` Core + v5 Supplements (API/MCP v1.8.0)

### Added
- **10-Layer Apache Parquet Extensions (`warehouse/`, `data/supplements/`):** Added two strictly zero-PII ZSTD-compressed Apache Parquet tables (`hospital_service_line_deserts.parquet`, 1,839 rows with exact SQL `NULL` preservation on the 6 unreported CMS Q3 2026 POS rows; `hospital_supporting_foundations.parquet`, 640 linked entity-level foundation rows across 570 hospitals with zero officer names, compensation, or internal outreach flags) plus reproducible CSV supplements and updated `supplements-manifest.json` (`6` files) while preserving exact Release `2026-12-22-v2` core SHA parity (`4f5a72750cf749f47333bc49bae0b91f43b64a4bb79dfc48c562307204be3738`).
- **MCP Tool #17 (`get_hospital_service_deserts_and_foundations`) and REST Endpoint (`/v1/hospitals/{id}/service-lines`):** Synchronized `mcp/server.json` (17 read-only tools), `mcp/openapi-chatgpt.json` (OpenAPI 3.1.0, API v1.8.0), CI verification across all 6 Parquet tables, and **50/50 State Year 2 RFA Prep Guides**.
- **Edge Cold-Start Optimization (`rhd-open-data` v1.8.0):** Moved bundled public datasets into lazy-parsed Cloudflare Workers Text modules with compact columnar encoding, cutting Worker startup from `82 ms` to `6 ms`.

## [1.6.0] - Release `2026-12-22-v2` (API/MCP v1.7.0)

### Added
- **MCP Tool #16 (`get_hospital_quality_and_capital`) and REST Endpoint (`/v1/hospitals/{id}/quality-capital`):** Documented SHA-verified, strictly null-safe CMS Care Compare quality metrics and CMS HCRIS Form 2552-10 plant-age (`>= 15` yr flag), provider-based RHC/FQHC, and swing-bed capital signals across all 1,839 rural hospitals.
- **MCP Tool #15 (`match_hospital_grants`) and REST Endpoint (`/v1/multi-grant-match`):** Documented county-exact 164-opportunity National 2027 Multi-Grant Catalog matching (ARC, DRA, NBRC, SBRC, Denali, SCRC) and 38 rural health foundations (`Cache-Control: no-store`).
- **Companion Public Authority Sync (`ruralhealthdesk.com`):** Updated toolkit docs, `mcp/server.json` (16 read-only tools), and `mcp/openapi-chatgpt.json` (OpenAPI 3.1.0, API v1.7.0) aligned with **50 State Year 2 RFA Prep Guides**, **7 zero-GA CFO tools**, and immutable Release `2026-12-22-v2` (`4f5a72750cf749f47333bc49bae0b91f43b64a4bb79dfc48c562307204be3738`).

## [1.5.0] - Release `2026-12-22-v2`

### Added
- **Unified Release v2 (`data/`, `warehouse/*.parquet`):** Synced canonical snapshot `2026-12-22-v2` (`worker_snapshot_sha256`: `4f5a72750cf749f47333bc49bae0b91f43b64a4bb79dfc48c562307204be3738`) covering **763 verified funded rural hospitals across 37 states** (738 disclosed USD totaling `$1,216,367,842`, 397 at `$1M+`, 471 independent funded, plus 25 Washington obligated pool participants with honest `NULL` amounts and zero fabricated splits) and **1,435 verified HTTPS `.gov` award actions** (`+9` OR executed awards, `+25` WA obligated pool participants, `+46` USAspending CFDA 93.798 FSRS subaward hospitals, and 18 higher-dollar FSRS upgrades).
- **MCP Tool #14 (`check_pbc_readiness`) and REST Endpoint (`/v1/compliance/pbc-readiness`):** Added folder-by-folder Single Audit readiness scoring and open gap lists across the canonical 6-folder, 23-item rural CAH PBC crosswalk and 7 CPA audit firms (`Cache-Control: no-store`, zero retention).
- **Exact Boundary Display Parity (`/v1/budget-shift-check`):** Fixed cumulative transfer percentage display to return `>10.00%` (and `>X.XX%` for stricter state rules) whenever cumulative transfers strictly exceed the threshold yet round to the boundary percentage.
- **Zero-Discrepancy State Count Fix (`get_national_benchmarks`):** Included funded pool-only states (WA) inside `states_with_funded_facilities` (`37`) matching DuckDB SQL `COUNT(DISTINCT state) FILTER (WHERE verified_facility_award_count > 0)`.

## [1.4.0] - Release `2026-12-22`

### Added
- **Full MCP v1.4.0 Server and AI Client Distribution (`mcp/`):** Upgraded
  `mcp/server.json` to v1.4.0 aligned with Official MCP Registry schema
  `2025-12-11` (all 13 read-only annotated tools adding `check_admin_cap`,
  `get_grant_deadlines`, and `get_cpa_pbc_checklist`; 5 workflow prompts; 5
  resources; `grant_calendar_sha256` and `pbc_crosswalk_sha256` digests).
  Added 1-click starter configs for VS Code (`mcp/vscode-mcp.json`), Windsurf
  (`mcp/windsurf-mcp.json`), Antigravity (`mcp/antigravity-mcp.json`), and
  ChatGPT Custom GPT Actions OpenAPI 3.1.0 (`mcp/openapi-chatgpt.json`).
- **Runnable Examples (`examples/`):** Added zero-dependency
  `examples/python_api_quickstart.py` (with `--selftest` offline mode) and
  `examples/duckdb_rhtp_analysis.py` operating directly over committed Apache
  Parquet tables with SHA-256 verification.
- **Additional Curated SQL Queries (`queries/`):** Added
  `06_cpa_single_audit_watch.sql`, `07_year2_rfa_urgent_targets.sql`, and
  `08_state_peer_benchmarks.sql` (compatible with both SQLite 3 and DuckDB).
- **Institutional Documentation:** Added [DATA_DICTIONARY.md](DATA_DICTIONARY.md)
  and [METHODOLOGY.md](METHODOLOGY.md) covering every table column, `.gov`
  data lineage, SHA-256 receipt replay, and `2 CFR Part 200` / `P.L. 119-21`
  citation standards.
- **Additive Verified Supplements (`data/supplements/`, `GET /v1/supplements`):**
  Synced byte-exact CC BY 4.0 supplements (`fac-cpa-national-summary.json`,
  `rhtp-state-delta-watch.json`, `cah-cpa-pbc-crosswalk.json`, and
  `national-2027-grant-calendar.csv`) with `supplements-manifest.json` SHA-256
  verification and `.gitattributes` preservation without altering the locked
  core snapshot (`cfd93ef705fb...`).
- **Expanded Verification Suite and CI:** Added `tests/test_v140_toolkit.py`
  verifying all 7 MCP client configs, `mcp/openapi-chatgpt.json`, all 8 SQL
  queries in both SQLite and DuckDB, both Python examples, and institutional
  docs hygiene. Updated `.github/workflows/verify-release.yml`.

## [1.3.0] - Release `2026-12-22`

### Added
- **Wave-2 Georgia GREAT Health Year 1 Annual Report Merge (`data/`, `warehouse/*.parquet`):**
  Synced the locked `v1.3.0` snapshot (`worker_snapshot_sha256`:
  `cfd93ef705fb5faa1e206f79f9a38f77feca029cc3be41ce936a029c10d227ba`) covering
  **683 funded rural hospitals across 35 states** (`$1,146,843,187` total
  verified facility awards, `368` at `$1M+`, `427` independent funded, `1,156`
  unmatched preserving strict blank / SQL `NULL`, `GA: 51` funded across 54 GA
  rural hospitals totaling `$54,080,165`) and **1,277 verified public award
  actions** (`1,277 / 1,277` direct source URLs, `790` legal-entity alias
  matches across `424` hospitals).
- **API and MCP v1.3.0 Budget Shift Evaluator (`mcp/server.json`, `README.md`):**
  Updated `mcp/server.json` to version `1.3.0`, adding Tool #10
  `check_budget_shift` (10 read-only MCP tools, 5 resources), documenting
  `GET /v1/budget-shift-check` and Tool #4
  (`https://ruralhealthdesk.com/tools/budget-shift-calculator/`).
- **Rebuilt Parquet Warehouse & Parity Tests:** Rebuilt all 4 ZSTD Parquet
  files (`~207 KB` total), updated `.github/workflows/verify-release.yml`
  (`1,277` actions, `1,156` strict-NULL unmatched), and verified all 4 national
  benchmark cohorts in DuckDB 2.0.1 with zero mismatches against `rhd-open-data`.

## [1.2.1] - Release `2026-12-22`

### Changed
- **Final Post-Audit Public Release (`data/`, `warehouse/*.parquet`):**
  Synced the locked post-audit public release bundle (`worker_snapshot_sha256`:
  `0cc3eda0afd84051602fa1ab9365b4c6380bab0f1df63fbfeca385eb45877a7a`) covering
  **682 funded rural hospitals across 35 states** (`$1,132,721,207` total
  verified facility awards, `359` at `$1M+`, `427` independent funded, `1,157`
  unmatched preserving strict blank / SQL `NULL`, `962` indexable profiles) and
  **1,281 verified public award actions** (`1,281 / 1,281` direct source URLs,
  `0` pending URLs, `0` unverified spend-by dates, `780` legal-entity alias
  matches across `413` hospitals). Includes 4 verified Wyoming rural hospital
  winners (`531316`, `531313`, `531315`, `531311`; `WY: 17` funded), newly
  added Wisconsin (`21`) and Missouri (`13`) funded cohorts, exclusion of 7
  CMS-review-contingent Michigan entries, and removal of 2 superseded July 31
  South Carolina rows.
- **Rebuilt Apache Parquet Warehouse & CI Assertions:** Rebuilt all 4 ZSTD
  Parquet files (`~206 KB` total), synced `mcp/server.json` (`v1.2.1`), updated
  `.github/workflows/verify-release.yml` pre-rebuild Parquet assertions, and
  verified all 4 national benchmark cohorts natively in DuckDB 2.0.1 with zero
  mismatches against `rhd-open-data`.

## [1.2.0] - Release `2026-12-22`

### Added
- **API and MCP v1.2.0 Packaging (`mcp/server.json`, `README.md`):** Updated
  `mcp/server.json` to version `1.2.0` (top-level fields strictly spec-clean
  under `ServerDetail` `2025-12-11`), synced canonical `dataset_sha256`
  (`b89e997c3f97664922b041a3b5046fed854d7d7e52946b14a74b419339be28bb` with
  `2 CFR 200.501(i)` and `767/767` numeric-zero parity fixes), clearly
  distinguished the `P.L. 119-21` Section 71401 10% state administrative limit
  from CMS RHTP Program Guidance budget-period caps in `rhd://statutory-rules`
  and `check_procurement_rules`, added the two new read-only MCP tools
  (`check_grant_eligibility` and `get_national_benchmarks`, 9 read-only tools
  and 5 resources total), and documented `GET /v1/eligibility-check` and
  `GET /v1/national-benchmarks`.
- **v1.2.0 Native DuckDB 2.0.1 Receipt Replay Tests (`tests/test_receipt_replay.py`):**
  Verified exact untouched `check_grant_eligibility` SQL (`KS` top 5 verified
  facility awards, excluding parent-system-only awards) and
  `get_national_benchmarks` SQL across all four `(cah_only, independent_only)`
  filter combinations (`(False, False)`, `(True, False)`, `(False, True)` with
  `median_operating_margin_pct = -8.3`, and `(True, True)`), verifying
  `COUNT(*) FILTER`, `COUNT(DISTINCT state) FILTER`, `QUANTILE_CONT(..., 0.25)`,
  `MEDIAN(...)`, and `QUANTILE_CONT(..., 0.75)`.

## [1.1.1] - Release `2026-12-22`

### Fixed
- **Cross-Platform Byte-Exact Git Checkout (`.gitattributes`):** Marked
  `data/* -text` and `warehouse/*.parquet binary` so Git preserves exact raw
  manifest bytes across Windows and Ubuntu Linux CI checkouts, enforced by a
  new `git show HEAD:data/<file>` SHA-256 parity test in
  `tests/test_receipt_replay.py`.
- **CI Verification Order and Pinned Dependencies:** Added pinned
  `requirements.txt` (`duckdb==2.0.1`, `pyarrow==27.0.0`, `pytest==9.2.0`) and
  updated `.github/workflows/verify-release.yml` to verify committed
  `warehouse/*.parquet` files directly before rebuilding into `/tmp/ci-warehouse`
  with `--out-dir` and asserting exact Arrow schema equality.
- **PyArrow Fallback Schema Parity:** Defined explicit `pyarrow.Schema`
  definitions in `scripts/build_warehouse.py` (`date32` for
  `rhtp_states.spend_deadline` and `state_signals.as_of_date`, `string` for
  nullable `rhtp_award_actions.spend_by`, matching nullability flags) so DuckDB
  and PyArrow writers emit identical Arrow schemas.
- **Weekly Release Checker Path Scoping:** Fixed `scripts/weekly_release_check.py`
  so `--current <path>` verifies the selected manifest's parent directory
  fail-closed and supports omitting `--previous` for initial baseline reports.
- **MCP Registry Schema Compliance (`mcp/server.json`):** Updated descriptor to
  v1.1.1 with spec-clean top-level fields (`ServerDetail` `2025-12-11` schema,
  description under 100 chars) and nested publisher metadata cleanly under
  `_meta["com.ruralhealthdesk/open-data"]`.

### Added
- **v1.1.1 Benchmark Native DuckDB Replay Tests:** Added native `duckdb.connect()`
  tests verifying exact untouched `get_state_peer_benchmark` SQL receipts for
  Kansas independent CAHs, Connecticut empty CAH cohort (`0` instead of `NULL`),
  and Arizona median days cash rounded to `220.2`.

## [1.1.0] - Release `2026-12-22`

### Added
- **Native Apache Parquet and DuckDB Warehouse:** Built and verified ZSTD-compressed
  Apache Parquet tables (`warehouse/rural_hospitals.parquet`,
  `warehouse/rhtp_award_actions.parquet`, `warehouse/rhtp_states.parquet`,
  `warehouse/state_signals.parquet`) totaling ~203 KB, alongside full
  `warehouse/rural_health_desk.duckdb` and zero-dependency
  `warehouse/rural_health_desk.sqlite` builds and SHA-256 warehouse manifests.
- **Native DuckDB Receipt Replay Parity Tests:** Added automated `duckdb.connect()`
  tests in `tests/test_receipt_replay.py` that execute untouched live Worker
  `receipt.equivalent_sql` statements (`q=Bartlett`, `q=epic`, and
  `sort=subawards_desc`) directly against `data/*.csv` with zero SQL translation,
  plus Parquet schema and strict `NULL` preservation verification across all
  1,196 unmatched hospitals.
- **Live Public REST API and MCP v1.1 Packaging:** Added MCP Registry descriptor
  (`mcp/server.json`) documenting `rural-health-desk-open-data` v1.1.0,
  `/.well-known/mcp.json` discovery, all 7 read-only MCP tools (adding
  `check_procurement_rules` and `get_state_peer_benchmark`), 5 read-only MCP
  resources (adding `rhd://changelog`), and new REST endpoints
  (`/v1/procurement-check`, `/v1/states/{code}/benchmark`, `/v1/changelog`, and
  `/docs`).
- **Automated CI and Weekly Release Verification:** Added GitHub Actions workflow
  (`.github/workflows/verify-release.yml`) for Python 3.12 verification and
  `scripts/weekly_release_check.py` to verify manifest hashes and generate
  Markdown release diffs for weekly Friday refreshes.
- **Open-Source Governance Documentation:** Added `CONTRIBUTING.md` (documentary
  correction workflow for SORHs, hospital CFOs, and external CPAs) and
  `SECURITY.md` (public-records-only, zero-PHI, zero-PII disclosure policy).

### Changed
- **Updated `scripts/build_duckdb.sql` for Full Schema Parity:** Added `slug`
  and `ehr_vendor` directly from `data/rural-hospitals-benchmark.csv`, read
  `"Filed Subawards"` directly from `data/rhtp-50-state-summary.csv` (matching
  TX = 333 and AK = 239), added `rhtp_states_csv` and `release_meta`, and
  aligned all DuckDB columns 1-for-1 with SQLite.
- **Synced Canonical Snapshot Hash:** Verified Release `2026-12-22`
  `worker_snapshot_sha256`
  (`53c8f5a5f3d09a53d4ebb7cb59410c025982cca17ceefb8b833fff3aed4c4d78`) across
  `data/release-manifest.json`, `data/rhd-worker-snapshot.json`, `README.md`,
  `mcp/server.json`, and `tests/test_receipt_replay.py`.

## [1.0.0] - Release `2026-12-22` (Initial Audited Open Release)

### Added
- Initial zero-PII Rural Health Open Data release bundle covering 50 US states,
  1,839 rural hospitals (643 funded, 1,196 unmatched with strict SQL `NULL`
  totals), 1,229 verified public award actions (`1,229 / 1,229` direct source
  URLs, `0` Alaska Letters of Interest, `0` Oregon pending notices, and `0`
  unverified spend-by assumptions), and 204 state-level RHTP signals.
- Zero-dependency local SQLite warehouse builder (`scripts/build_warehouse.py`),
  manifest and hygiene verifier (`scripts/sync_release.py`), local query runner
  (`scripts/run_query.py`), 5 ready-to-run CFO/CPA/SORH/journalist SQL queries
  (`queries/`), drop-in MCP client configurations (`mcp/`), and automated pytest
  verification suite (`tests/test_receipt_replay.py`).
- MIT code license (`LICENSE`) and CC BY 4.0 curated data license
  (`DATA_LICENSE.md`).
