# Rural Health Open Data Toolkit

<a href="https://github.com/rural-health-desk/rural-health-open-data/actions/workflows/verify-release.yml"><img src="https://github.com/rural-health-desk/rural-health-open-data/actions/workflows/verify-release.yml/badge.svg" alt="Verify Open Data Release" /></a>

Native Apache Parquet tables, DuckDB and SQLite local warehouse builders,
cryptographically verified release files, runnable Python and SQL toolkits, and
drop-in MCP client configurations (31 read-only tools, 7 resources) for the **Rural Health Desk** public
rural healthcare safety-net universe (Rural Hospitals, FQHCs, Rural Health Clinics,
Behavioral Health/CMHCs, County Public Health, Rural EMS, and Tribal/IHS Health),
2027 rural grant deadlines (50-state RHTP Year 2 RFAs and verified federal rural NOFOs),
Rural Health Transformation Program (RHTP), and `2 CFR Part 200` reference dataset.

Built for rural healthcare CFOs, healthcare CPAs, State Offices of Rural Health
(SORHs), state hospital and primary care associations, researchers, journalists, and AI
assistants who require reproducible, cryptographically verified public figures
with zero login and zero vendor lock-in.

## Dataset Coverage (Release `2026-12-26-batch56` + Universe `2026-12-23-universe-v1` + Deadlines `2026-12-23-deadlines-v1` + Rulebook `2026-12-24-rulebook-v1` + Intelligence `2026-12-26-v3.1-intel`, Toolkit v3.1.0, API/MCP v3.1.0)

- **v3.1.0 National Intelligence Tables (`data/v3-intelligence-manifest.json`, 3 ZSTD Parquet tables, 50 of 50 US states verified with zero fallback stubs):**
  - **5-Year Hospital Financial Stress Diagnostics (`data/hospital_financial_stress_v1.parquet`, `warehouse/hospital_financial_stress_v1.parquet`):** `1,838` active rural hospitals with 5-year CMS HCRIS operating margin trajectories, verified days-cash liquidity percentiles (zero negative days-cash artifacts), aging-plant unfunded capital gap flags, contract labor stress, and CMS POS clinical care deserts (`stress_index_sha256`: `75f3131081592a9a09bcebbd9ea80ce577d235a0459b09e3fc5c34298c571910`).
  - **GSA FAC Rural CPA Single Audit Market Benchmarks (`data/rural_cpa_audit_market_v1.parquet`, `warehouse/rural_cpa_audit_market_v1.parquet`):** `117` canonical public GSA Federal Audit Clearinghouse rural hospital audit firms (firm-level aggregates only: direct rural hospital counts, verified RHTP exposure USD, finding rates, and top compliance areas; strictly zero personal PII; `cpa_market_sha256`: `f4475bdad933441819d0631886c1219d7fadcfd437560d7dc066c3b011313ef5`).
  - **50-of-50 Verified State RHTP Reimbursement Vouchers, Caps & Scoring Rubrics (`data/state_rhtp_vouchers_50of50_v1.parquet`, `warehouse/state_rhtp_vouchers_50of50_v1.parquet`):** All `50` of `50` US states verified (`0` fallback stubs) across reimbursement portals, draw cadences, subrecipient administrative and indirect cost caps, match rules, period-of-performance dates, state food rules, capital exclusions, and scoring rubric summaries (`state_vouchers_sha256`: `3979eb0c8b7b8e7cda03ba209dd3abf86c2b4fb07cc41951ab40a2dbee8f5eb3`).

- **Plain-English Rural Healthcare Grant Rulebook (`77` atomic rules: `27` federal/cross-program rules incl. CAH Worksheet A-8 `RHD-AUDIT-005` + `50` state RHTP overlays; `rulebook_sha256`: `37d5c9d1df4db335b098140009a5288846c5a17d475903bff59a5a6b49182a86`):**
  - Searchable rule table (`warehouse/rural_grant_rulebook.parquet`, `data/rhd-rulebook-v1.json`) pairing plain-English rules with exact CFR/CMS FAQ citations, 2024 to 2026 threshold change histories, policy conflict resolutions, and CPA Single Audit PBC codes.

- **Canonical 2027 Rural Grant Deadlines (`95` verified active/upcoming opportunities across all 50 states, `0` expired records; `deadlines_sha256`: `837ff37483bc5ce3fa85e3af0fa93f148fa8d33a82cf8c2c002e25e81619a5d6`):**
  - **54 State RHTP Year 2 RFA Windows (`data/rural_grant_deadlines.parquet`, `warehouse/rural_grant_deadlines.parquet`):** All 50 state Year 2 RHTP RFA calendars with verified `.gov` / official state portal URLs, state pool USD, and eligible safety-net organization classes, including confirmed January 2027 close dates (MO Jan 13, WY Maternal Jan 15, MS EMS Jan 22, WY Healthy Community Jan 29).
  - **41 Federal Rural Healthcare NOFOs:** Strictly upcoming or 2027 rolling/forecasted opportunities across HRSA BPHC Section 330 (including posted Dec 30, 2026 and Jan 8, 2027 SAC cohorts), HRSA FORHP, USDA Rural Development Community Facilities and DLT, SAMHSA Behavioral Health/CCBHC/Rural EMS, IHS Tribal Health, CDC Public Health Infrastructure, FCC Rural Health Care, and HHS ASPR HPP (`100%` `.gov` source URLs, zero expired 2025/2026 notices).
  - **Canonical Manifest and JSON Snapshot** (`data/rural-grant-deadlines-manifest.json`, `data/rural-grant-deadlines-v1.json`): Exact row counts, column counts, and SHA-256 verification digests.

- **Expanded Rural Healthcare Safety-Net Universe (`6,816` organizations covering `19,542` facilities and sites, `$11.96B` disclosed recent funding, `2,159` organizations at `$1M+` Single Audit exposure; `universe_sha256`: `1be3513dab9a9b1ad072ea7f8ed9a5ea5a0cc87232385c943977cc144fbe4a89`):**
  - **1,839 rural hospitals** (`data/rural-hospitals-benchmark.csv`, `warehouse/rural_hospitals.parquet`): 763 funded across 37 states ($1,216,367,842 disclosed USD, 397 at $1M+, 860 independent, 1,384 CAHs).
  - **1,542 Federally Qualified Health Centers** (`data/rural_fqhcs.parquet`, `warehouse/rural_fqhcs.parquet`): 11,136 CMS PECOS sites across 55 states and territories (1,289 funded totaling $6,782,255,175 in recent FY2024-FY2027 public awards, 1,187 at $1M+).
  - **2,449 institutional Rural Health Clinics** (`data/rural_rhcs.parquet`, `warehouse/rural_rhcs.parquet`): 5,581 CMS-certified clinics across 46 states and territories (1,827 `provider_based` / 4,292 clinics including 460 linked to tracked rural hospitals; 622 `independent_or_group` / 1,289 clinics; 444 funded non-hospital-linked organizations totaling $1,097,089,227, 219 at $1M+; 42 sole-proprietor physician PII records excluded and 88 remapped to institutional DBA names).
  - **986 curated Rural Community Safety-Net Grantees** (`data/rural_safety_net_orgs.parquet`, `warehouse/rural_safety_net_orgs.parquet`): non-hospital funded organizations across 49 states totaling $2,860,532,948 (356 at $1M+): `behavioral_health_cmhc` (330 orgs, 98 at $1M+), `county_public_health` (197 orgs, 45 at $1M+), `rural_ems_fire_medical` (149 orgs, 12 at $1M+), and `tribal_ihs_health` (310 orgs, 201 at $1M+).
  - **Canonical Universe Summary and Manifest** (`data/rural_universe_summary.json`, `data/rural-universe-manifest.json`): exact national and per-state parity across all 5 organization classes.

- **50 US states** (`data/rhtp-50-state-summary.csv`,
  `warehouse/rhtp_states.parquet`): Year 1 and Year 2 RHTP allocations ($20.0B
  obligated), USAspending federal outlays, unspent share, filed subawards
  (`TX: 333`, `AK: 239`), funded hospital counts across 37 states (including
  `TX: 114`, `IA: 77`, `GA: 51`, `MN: 51`, `IL: 45`, `NE: 34`, `ND: 31`,
  `WA: 25`, `MS: 24`, `WI: 21`, `WY: 17`, `MO: 13`, and `OR: 9`), lead
  agencies, portals, and spend windows.
- **1,839 rural hospitals** (`data/rural-hospitals-benchmark.csv`,
  `warehouse/rural_hospitals.parquet`): CMS HCRIS Form 2552-10 fiscal-year
  metrics (operating margin, days cash, net patient revenue, contract labor),
  EHR vendor, URL slug, HRSA HPSA/MUA designations, Critical Access Hospital
  and independence flags, and verified public facility award totals across 763
  funded hospitals (738 disclosed USD totaling $1,216,367,842, 397 at $1M+,
  471 independent funded, plus 25 Washington obligated pool participants with
  strict `NULL` amounts; all 1,076 unmatched hospitals preserve strict blank /
  SQL `NULL` for `total_verified_facility_awards_usd`, never `0`).
- **1,435 verified public award actions** (`data/rhtp-award-actions.csv`,
  `warehouse/rhtp_award_actions.parquet`): 100% source-URL verified facility
  and system awards (`1,435 / 1,435` direct HTTPS `.gov` source URLs, `0`
  Alaska Letters of Interest, `0` Oregon pending notices, `0` California
  recommended-only entries, `0` Michigan CMS-review-contingent entries, and `0`
  unverified spend-by assumptions), including 924 legal-entity alias matches.
- **204 state-level RHTP signals** (`data/state-signals.json`,
  `warehouse/state_signals.parquet`): State funding windows, outlay pace
  indicators, statutory cap summaries, and cohort sizing.
- **Live v1.8.0 reference datasets & public hub:** 164-opportunity 2027 multi-grant
  funding calendar with county-exact Regional Commissions (`GET /v1/multi-grant-match`),
  85-opportunity federal/state deadline feed (`GET /v1/grant-deadlines`),
  CMS Care Compare quality and HCRIS plant-age/RHC capital endpoint
  (`GET /v1/hospitals/{id}/quality-capital`), CMS Q3 2026 POS service-line gaps and
  entity-level zero-PII supporting hospital foundations (`GET /v1/hospitals/{id}/service-lines`,
  also shipped as two Apache Parquet tables in `warehouse/`), canonical 6-folder,
  23-item rural CAH Single Audit PBC crosswalk across 7 CPA audit firms
  (`GET /v1/compliance/pbc-crosswalk`), and interactive readiness scorer
  (`GET /v1/compliance/pbc-readiness`, `no-store`, zero retention). Companion
  public portal at `ruralhealthdesk.com` publishes **50/50 State Year 2 RFA Prep Guides**
  and **7 zero-GA CFO browser tools**.
- **Worker API snapshot and immutable manifest** (`data/rhd-worker-snapshot.json`,
  `data/release-manifest.json`): Exact byte counts and SHA-256 digests for every
  file in the release (`worker_snapshot_sha256`:
  `a4060fe4e2cc62ceee130d8e4bc7d276c5cb904717ed7d8982a84366dea9e613`).

See [DATA_DICTIONARY.md](DATA_DICTIONARY.md) for every column definition and
[METHODOLOGY.md](METHODOLOGY.md) for primary source lineage and `2 CFR Part 200`
citation standards.

## Apache Parquet and DuckDB Quickstart

Fourteen ZSTD-compressed Apache Parquet tables (~970 KB total) are shipped directly
in `warehouse/` (with the expanded universe, 2027 grant deadlines, rulebook, and
v3.1.0 national intelligence Parquet tables also mirrored in `data/`) for instant
columnar queries in DuckDB, PyArrow, Polars, or Pandas without a build step:

| Parquet Table | Rows | Columns | Size |
| :--- | ---: | ---: | ---: |
| `warehouse/rural_hospitals.parquet` | 1,839 | 30 | ~125 KB |
| `warehouse/rhtp_award_actions.parquet` | 1,434 | 20 | ~65 KB |
| `warehouse/rhtp_states.parquet` | 50 | 17 | ~7 KB |
| `warehouse/state_signals.parquet` | 204 | 10 | ~12 KB |
| `warehouse/hospital_service_line_deserts.parquet` | 1,839 | 52 | ~63 KB |
| `warehouse/hospital_supporting_foundations.parquet` | 640 | 24 | ~44 KB |
| `data/rural_fqhcs.parquet` (`warehouse/rural_fqhcs.parquet`) | 1,542 | 17 | ~85 KB |
| `data/rural_rhcs.parquet` (`warehouse/rural_rhcs.parquet`) | 2,449 | 20 | ~119 KB |
| `data/rural_safety_net_orgs.parquet` (`warehouse/rural_safety_net_orgs.parquet`) | 986 | 18 | ~52 KB |
| `data/rural_grant_deadlines.parquet` (`warehouse/rural_grant_deadlines.parquet`) | 95 | 13 | ~16 KB |
| `warehouse/rural_grant_rulebook.parquet` (`data/rural_grant_rulebook.parquet`) | 77 | 19 | ~21 KB |
| `data/hospital_financial_stress_v1.parquet` (`warehouse/hospital_financial_stress_v1.parquet`) | 1,838 | 52 | ~246 KB |
| `data/rural_cpa_audit_market_v1.parquet` (`warehouse/rural_cpa_audit_market_v1.parquet`) | 117 | 21 | ~12 KB |
| `data/state_rhtp_vouchers_50of50_v1.parquet` (`warehouse/state_rhtp_vouchers_50of50_v1.parquet`) | 50 | 27 | ~133 KB |

```bash
pip install -r requirements.txt

# Run the reproducible Parquet analysis script
python examples/duckdb_rhtp_analysis.py

# Run the zero-dependency live REST API + MCP quickstart
python examples/python_api_quickstart.py

# Offline CI self-check of manifest, MCP descriptor, and OpenAPI spec
python examples/python_api_quickstart.py --selftest
```

Or rebuild the complete local SQLite, DuckDB, and Parquet warehouse from `data/`:

```bash
python scripts/sync_release.py --verify-only
python scripts/build_warehouse.py
python scripts/run_query.py queries/01_state_rhtp_pools.sql
```

You can also execute `scripts/build_duckdb.sql` directly with the DuckDB CLI:

```bash
duckdb warehouse/rural_health_desk.duckdb < scripts/build_duckdb.sql
```

## Ready-to-Run SQL Queries (`queries/`)

| Query | Audience | What It Answers |
| :--- | :--- | :--- |
| `queries/01_state_rhtp_pools.sql` | SORHs, Journalists | 50-state Year 1 and Year 2 RHTP allocations, federal outlays, and unspent percentages. |
| `queries/02_legal_entity_alias_awards.sql` | CPAs, Analysts | Governing-district and foundation awards matched to rural hospitals (`is_alias_entity = 1`). |
| `queries/03_million_plus_single_audit_review.sql` | Hospital CFOs, CPAs | Hospitals with $1,000,000+ in verified public facility awards for expenditure-period review under `2 CFR 200.501`. |
| `queries/04_unfunded_independent_cahs.sql` | SORHs, Hospital Leaders | Independent Critical Access Hospitals with no public award located through 2026-12-22, ranked by state Year 2 pool and CMS financial indicators. |
| `queries/05_replay_api_receipt.sql` | Engineers, Journalists | Template for replaying any `receipt.equivalent_sql` returned by the live public REST or MCP API. |
| `queries/06_cpa_single_audit_watch.sql` | External CPAs, CFOs | State-grouped $1M+ Single Audit exposure candidates with alias counts, system awards, and state outlay pace. |
| `queries/07_year2_rfa_urgent_targets.sql` | Hospital Leaders, SORHs | Unfunded independent CAHs across MO, WY, MS, CO, and KS ranked by Year 2 pool, HPSA score, and operating margin. |
| `queries/08_state_peer_benchmarks.sql` | Associations, Analysts | 50-state rural hospital peer benchmarks with funded vs. unmatched counts, award ranges, and CMS metric averages. |
| `queries/09_state_rural_safety_net_ecosystem.sql` | SORHs, Associations | Unified 50-state rural healthcare safety-net ecosystem combining RHTP allocations with Hospitals, FQHCs, RHCs, and Community Safety-Net Grantees. |
| `queries/10_cross_universe_single_audit_1m.sql` | External CPAs, CFOs | Cross-universe $1,000,000+ Single Audit threshold exposure ranked by state across all rural safety-net organization classes. |
| `queries/11_open_2027_rural_grant_deadlines.sql` | CFOs, Grant Writers, SORHs | Chronological 2027 State RHTP Year 2 RFAs and active federal rural healthcare NOFOs joined with state Year 2 pools and outlay pace. |
| `queries/12_grant_rulebook_conflicts.sql` | CFOs, CPAs, Grant Writers | Multi-layer federal/state grant rule conflicts, Worksheet A-8 offsets, and 2024 to 2026 threshold changes. |

## Public Read-Only REST API and MCP v3.1.0 Server (Toolkit v3.1.0, 45 OpenAPI Paths)

Every response from the live public API includes a `receipt` object with
`release_id`, `dataset_sha256`, `query_id`, `params`, `row_count`, and
`equivalent_sql` so any chart, table, or newsroom fact check can be replayed
natively in DuckDB against the immutable CSVs in `data/`.

- **Open Data Portal:** `https://ruralhealthdesk.com/open-data/`
- **Interactive-Free API Docs (strict CSP):** `https://api.ruralhealthdesk.com/docs`
- **OpenAPI 3.1.0 Spec:** `https://api.ruralhealthdesk.com/openapi.json` (alias: `/v1/openapi.json`)
- **MCP Discovery Card:** `https://api.ruralhealthdesk.com/.well-known/mcp.json`
- **Read-Only MCP Endpoint (Streamable HTTP, zero API key):**
  `https://api.ruralhealthdesk.com/mcp`

### REST Endpoints (v3.1.0, 45 OpenAPI 3.1.0 Paths)

- `GET /v1/health`, `GET /v1/summary`, `GET /v1/changelog`, `GET /v1/corrections`
- `GET /v1/stress-index`, `GET /v1/hospitals/{ccn}/stress` (5-year CMS HCRIS financial stress diagnostics across `1,838` active rural hospitals; zero negative days-cash artifacts)
- `GET /v1/cpa-market` (aggregated public GSA FAC rural CPA Single Audit market benchmarks across `117` firms; strictly zero PII; `no-store` when `firm` filtered)
- `GET /v1/state-vouchers`, `GET /v1/state-vouchers/{state}` (50-of-50 US states verified RHTP reimbursement portals, draw cadences, subrecipient admin/indirect caps, match rules, PoP windows, and scoring rubrics; zero fallback stubs)
- `GET /v1/benchmarks/peer-cohort/{ccn}` (live deterministic State + CAH/PPS + Independence peer-cohort benchmarking across operating margin, verified days cash, plant age, stress score, and RHTP award)
- `GET /v1/rulebook`, `GET /v1/rulebook/evaluate` (77-rule plain-English federal/50-state grant rulebook and deterministic scenario conflict evaluator, `no-store`)
- `GET /v1/deadlines` (canonical 95-record 2027 rural healthcare grant deadlines filterable by `state`, `org_type`, `program_scope`, `status`, `q`, `limit`, ordered chronologically with confirmed dates first, `no-store`)
- `GET /v1/organizations/{id}/match-grants` (tailored open 2027 state RHTP + eligible federal NOFO matching and `$1M` Single Audit readiness across all `6,816` tracked rural hospitals and safety-net orgs, `no-store`)
- `GET /v1/states/{code}/rfa-brief` (unified single-call 2027 State RHTP Year 2 RFA and Safety-Net Brief combining state RHTP pool, RFA windows, eligible federal NOFOs, safety-net org counts, and cross-universe `$1M+` Single Audit exposure)
- `GET /v1/universe/summary` (national and optional state-level totals across Rural Hospitals, FQHCs, RHCs, Behavioral Health, County Public Health, Rural EMS, and Tribal Health)
- `GET /v1/organizations` (filterable zero-PII directory of non-hospital safety-net orgs by `state`, `org_type`, `clinic_model`, `q`, `funded_only`, `single_audit_only`, `limit`; `no-store` when `q` filtered)
- `GET /v1/organizations/audit-exposure` (cross-universe `$1M+` Single Audit threshold exposure ranking across hospitals, FQHCs, RHCs, and community grantees by state)
- `GET /v1/states`, `GET /v1/states/{code}`, `GET /v1/states/{code}/benchmark`, `GET /v1/states/{code}/ecosystem` (unified single-call state rural safety-net briefing)
- `GET /v1/hospitals`, `GET /v1/hospitals/{id}`, `GET /v1/hospitals/{id}/quality-capital`, `GET /v1/hospitals/{id}/service-lines`, `GET /v1/compare?ccns=...` (2 to 5 hospitals, `no-store`)
- `GET /v1/multi-grant-match` (164-opportunity 2027 catalog, county-exact Regional Commissions, `no-store`)
- `GET /v1/grant-deadlines` (filterable 85-opportunity 2027 funding calendar, `no-store`)
- `GET /v1/compliance/pbc-crosswalk` (canonical 6-folder, 23-item CAH Single Audit PBC crosswalk, `no-store`)
- `GET /v1/compliance/pbc-readiness` (6-folder readiness % and open gap scorer across 7 CPA firms, `no-store`)
- `GET /v1/admin-cap-check` (exact integer-cent `2 CFR 200.414(f)` 15% de minimis vs. NICRA vs. 10% RHTP cap, `no-store`)
- `GET /v1/budget-shift-check` (exact integer-cent `2 CFR 200.308(i)` 10% cumulative budget-shift evaluator, `no-store`)
- `GET /v1/eligibility-check`, `GET /v1/procurement-check` (`no-store`)
- `GET /v1/national-benchmarks`, `GET /v1/signals`, `GET /v1/supplements`

### MCP v3.1.0 Read-Only Tools (31 Tools, All Annotated Read-Only)

All 31 tools declare `readOnlyHint: true`, `destructiveHint: false`,
`idempotentHint: true`, and `openWorldHint: false`.

| Tool | Purpose |
| :--- | :--- |
| `get_hospital` | Complete public dossier for one rural hospital by CCN or URL slug. |
| `search_hospitals` | Filter rural hospitals by state, independence, CAH status, award status, financial thresholds, or text query (limit up to 50). |
| `get_state_rhtp` | State RHTP Year 1 and Year 2 allocations, USAspending outlays, portal, barred uses, peer sizing, and top awards. |
| `compare_hospitals` | Side-by-side comparison of 2 to 5 distinct rural hospitals with Single Audit exposure and state RHTP context. |
| `list_state_signals` | Strictly state-level RHTP updates, outlay pace indicators, solicitation exclusions, and cohort benchmarks. |
| `check_procurement_rules` | Oct 1, 2025 `$15,000` MPT / `$350,000` SAT procurement rules, `2 CFR 180.220(b)`, `2 CFR 200.216`, `2 CFR 200.319(b)`, and 6-folder binder. |
| `get_state_peer_benchmark` | State cohort peer benchmarks (counts, award min/median/max, CMS medians, top 5 awards) with DuckDB SQL receipt. |
| `check_grant_eligibility` | Eligibility across CMS RHTP, HRSA Flex / SHIP, HRSA Network / RCORP, and USDA Community Facilities with statutory cap flags. |
| `get_national_benchmarks` | National 50-state cohort benchmarks with `QUANTILE_CONT` percentiles and top-10 state leaderboards. |
| `check_budget_shift` | Exact integer-cent `2 CFR 200.308(i)` transfer check and privacy-safe line-item screening (`no-store`, zero echo). |
| `check_admin_cap` | Exact integer-cent MTDC (`$50,000` subaward threshold), 15% de minimis (`2 CFR 200.414(f)`), NICRA, and 10% RHTP admin cap check. |
| `get_grant_deadlines` | Filterable 2027 RHTP, HRSA, USDA, FCC, and Grants.gov funding calendar by state, program, urgency, and status. |
| `get_cpa_pbc_checklist` | Canonical 6-folder, 23-item rural CAH Single Audit PBC crosswalk reconciled across 7 rural CPA audit firms. |
| `check_pbc_readiness` | Score folder-by-folder Single Audit readiness percentages and open gap lists (`no-store`, zero retention). |
| `match_hospital_grants` | Match a hospital or state/county FIPS against the 164-opportunity 2027 Multi-Grant Catalog (`no-store`). |
| `get_hospital_quality_and_capital` | Retrieve null-safe CMS Care Compare quality metrics and HCRIS plant-age, RHC, and swing-bed signals. |
| `get_hospital_service_deserts_and_foundations` | Retrieve null-safe CMS Q3 2026 POS service-line gaps and zero-PII IRS Form 990 supporting hospital foundations. |
| `get_rural_universe_summary` | National and optional state-level totals across all 5 rural healthcare safety-net organization classes. |
| `search_rural_organizations` | Search and filter FQHCs, Independent/Provider-Based RHCs, Behavioral Health/CMHCs, County Public Health, Rural EMS, and Tribal Health orgs. |
| `get_state_rural_ecosystem` | Single-call state rural healthcare safety-net briefing (RHTP + Hospitals + FQHCs + RHCs + Community Safety-Net + top funded orgs). |
| `get_rural_single_audit_exposure` | Cross-universe `$1,000,000+` Single Audit (`2 CFR 200.501`) threshold exposure ranking across all safety-net classes by state. |
| `search_rural_grant_deadlines` | Search the canonical 95-record 2027 rural healthcare grant deadlines table (50-state RHTP Year 2 RFAs and active federal NOFOs) chronologically. |
| `match_safety_net_org_grants` | Match any tracked hospital CCN/slug or safety-net org (`6,816` total) to open 2027 state RHTP windows, eligible federal NOFOs, and `$1M` Single Audit readiness. |
| `get_state_rfa_brief` | Unified single-call 2027 State RHTP Year 2 RFA and Safety-Net Brief combining allocations, RFA windows, federal NOFOs, org counts, and `$1M+` Single Audit exposure. |
| `search_grant_rulebook` | Search the 77-rule Plain-English Grant & Compliance Rulebook (incl. CAH Worksheet A-8 `RHD-AUDIT-005` and 50 state overlays). |
| `evaluate_grant_rulebook` | Evaluate a rural grant scenario deterministically for policy conflicts, state overrides, threshold changes, auditable Rule IDs, and CPA PBC codes (`no-store`). |
| `search_hospital_financial_stress` | Search and rank `1,838` active rural hospitals by 5-year CMS HCRIS stress score, verified liquidity percentile, aging plant gap, and care deserts. |
| `get_hospital_stress_diagnostic` | Retrieve the full 5-year CMS HCRIS financial stress diagnostic, liquidity peer rank, capital gap, and care deserts for one active hospital by CCN or slug. |
| `get_rural_cpa_audit_market` | Query aggregated public GSA FAC rural hospital Single Audit market benchmarks across `117` canonical CPA firms (strictly zero PII). |
| `get_state_rhtp_voucher_spec` | Retrieve verified 50-of-50 US state RHTP reimbursement portals, draw cadence, subrecipient indirect/admin caps, match rules, PoP dates, and scoring rubrics (zero fallback stubs). |
| `compare_hospital_peer_cohort` | Compute a live deterministic State + CAH/PPS + Independence peer-cohort benchmark for one active rural hospital alongside national class medians. |

### MCP v3.1.0 Workflow Prompts (5 Prompts)

- `hospital_executive_brief`: Board-ready factual brief for one rural hospital (`ccn_or_slug`).
- `single_audit_risk_assessment`: `2 CFR 200.501` readiness and PBC crosswalk assessment (`ccn_or_slug`, optional `fiscal_year_spend_usd`).
- `state_rhtp_landscape_brief`: State pool, outlay pace, barred uses, peer benchmarks, signals, and deadlines (`state`).
- `year2_grant_readiness_review`: Year 2 eligibility, urgent deadlines, and cap screening (`state`, optional `is_cah`, `project_need`).
- `cpa_rural_client_scan`: State scan of $1M+ funded rural hospitals and CFO-signoff PBC requests (`state`, optional `min_award_usd`).

Read-only MCP resources (7 resources): `rhd://summary`, `rhd://states`,
`rhd://statutory-rules`, `rhd://corrections`, `rhd://changelog`,
`rhd://rulebook`, and `rhd://stress-index-summary`.

### 1-Click AI Client Starter Configs (`mcp/`)

| Client | File |
| :--- | :--- |
| **Official MCP Registry Descriptor (v3.1.0 / API v3.1.0)** | `mcp/server.json` |
| **Claude Desktop** | `mcp/claude-desktop.json` |
| **Claude Code CLI** | `bash mcp/claude-code.sh` |
| **Cursor** | `mcp/cursor-mcp.json` |
| **VS Code Copilot** | `mcp/vscode-mcp.json` |
| **Windsurf** | `mcp/windsurf-mcp.json` |
| **Antigravity** | `mcp/antigravity-mcp.json` |
| **ChatGPT Custom GPT Actions (OpenAPI 3.1.0)** | `mcp/openapi-chatgpt.json` |

## CI, Weekly Release Diffs, and Test Suite

GitHub Actions (`.github/workflows/verify-release.yml`) runs on every push and
pull request to `main` using Python 3.12 with pinned dependencies
(`requirements.txt`) and byte-exact `.gitattributes` preservation for `data/`
and `warehouse/*.parquet`:

```bash
python scripts/sync_release.py --verify-only
python scripts/build_warehouse.py --out-dir /tmp/ci-warehouse
python scripts/weekly_release_check.py --current data/release-manifest.json
python examples/python_api_quickstart.py --selftest
python examples/duckdb_rhtp_analysis.py
pytest -v
```

## Contributing, Security, and Licensing

- **Data Dictionary:** See [DATA_DICTIONARY.md](DATA_DICTIONARY.md).
- **Methodology and Citations:** See [METHODOLOGY.md](METHODOLOGY.md).
- **Documentary Corrections and Contributions:** See [CONTRIBUTING.md](CONTRIBUTING.md).
- **Security and Zero-PII / Zero-PHI Policy:** See [SECURITY.md](SECURITY.md).
- **Release History:** See [CHANGELOG.md](CHANGELOG.md).
- **Code, scripts, SQL queries, examples, and configs:** MIT License ([LICENSE](LICENSE)).
- **Curated Rural Health Desk datasets (`data/` and `warehouse/*.parquet`):**
  CC BY 4.0 ([DATA_LICENSE.md](DATA_LICENSE.md)). Upstream CMS, HRSA, and
  USAspending federal files are U.S. public domain.
- **Scope notice:** Informational public-record synthesis only. Rural Health
  Desk is not a CPA firm or law firm. The pass-through agency makes the
  case-by-case subrecipient versus contractor determination (`2 CFR 200.331`),
  while hospital management and the hospital's external CPA determine Single
  Audit applicability (`2 CFR 200.501`) and verify SEFA reporting.
