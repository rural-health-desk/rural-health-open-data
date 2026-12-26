# Data Dictionary

Release: `2026-12-26-batch56` + `2026-12-23-universe-v1` + `2026-12-23-deadlines-v1` + `2026-12-24-rulebook-v1` + `2026-12-26-v3.1-intel` (plus v5 supplements) | Toolkit Version: `3.1.0` | API Version: `3.1.0` | Data License: CC BY 4.0

Every table shipped in `data/` (CSV and JSON) and `warehouse/` (ZSTD-compressed Apache Parquet, DuckDB, and SQLite) follows a strict missing-value convention: unreported public-filing fields and unmatched hospital award totals remain blank (SQL `NULL`), never coerced to `0`.

## 1. `rural_hospitals` (`warehouse/rural_hospitals.parquet`, `data/rural-hospitals-benchmark.csv`)

1,839 rows | 30 Parquet columns | Primary key: `ccn`

| Column | Type | Nullable | Definition |
| :--- | :--- | :---: | :--- |
| `ccn` | VARCHAR | No | 6-character CMS Certification Number. |
| `slug` | VARCHAR | No | Canonical lowercase URL slug on `ruralhealthdesk.com/hospital/{slug}/`. |
| `name` | VARCHAR | No | Official hospital name from CMS public records. |
| `city` | VARCHAR | No | City from CMS facility roster. |
| `county` | VARCHAR | No | County or parish name. |
| `state` | VARCHAR | No | 2-letter US state postal code. |
| `hospital_type` | VARCHAR | No | Rural hospital classification (for example, CAH or PPS). |
| `is_cah` | INT32 | No | `1` if designated Critical Access Hospital, `0` otherwise. |
| `is_independent` | INT32 | No | `1` if independent rural hospital, `0` if health-system affiliated. |
| `ownership` | VARCHAR | No | Institutional ownership category from CMS public filings. |
| `beds` | INT32 | Yes | Certified or staffed bed count; `NULL` if unreported. |
| `ftes` | DOUBLE | Yes | Reported full-time equivalents from CMS HCRIS; `NULL` if unreported. |
| `cms_fy` | VARCHAR | Yes | CMS Medicare Cost Report fiscal year label (for example, `FY24`); `NULL` if unreported. |
| `fy_short` | VARCHAR | Yes | Short alias of `cms_fy` for SQL receipt compatibility. |
| `net_patient_rev_usd` | DOUBLE | Yes | Net patient revenue in USD from CMS HCRIS Form 2552-10; `NULL` if unreported. |
| `operating_margin_pct` | DOUBLE | Yes | Reported operating margin percentage; `NULL` if unreported. |
| `days_cash` | DOUBLE | Yes | Reported days cash on hand; `NULL` if unreported. |
| `contract_labor_usd` | DOUBLE | Yes | Reported contract labor expense in USD; `NULL` if unreported. |
| `ed_transfer_min` | DOUBLE | Yes | Median ED transfer time in minutes from CMS quality files; `NULL` if unreported. |
| `ehr_vendor` | VARCHAR | Yes | Publicly reported EHR vendor name; `NULL` if unreported. |
| `hpsa_pc_score` | DOUBLE | Yes | HRSA Primary Care Health Professional Shortage Area score (0 to 25); `NULL` if none. |
| `hpsa_mh_score` | DOUBLE | Yes | HRSA Mental Health HPSA score (0 to 25); `NULL` if none. |
| `mua_designated` | INT32 | No | `1` if located in a HRSA Medically Underserved Area/Population, `0` otherwise. |
| `birthing_friendly` | INT32 | No | `1` if designated CMS Birthing-Friendly hospital, `0` otherwise. |
| `award_status_label` | VARCHAR | No | Plain-English verified award status label as of release date. |
| `has_facility_award` | INT32 | No | `1` if at least one verified facility-level public award is recorded, `0` otherwise. |
| `verified_facility_award_count` | INT32 | No | Count of verified facility-level award actions matched to this hospital. |
| `total_verified_facility_awards_usd` | DOUBLE | Yes | Sum of verified facility-level awards in USD; strictly `NULL` when `has_facility_award = 0`. |
| `total_verified_awards_usd` | DOUBLE | Yes | Mirror of `total_verified_facility_awards_usd` for query convenience. |
| `profile_url` | VARCHAR | No | Canonical public hospital profile URL on `ruralhealthdesk.com`. |

## 2. `rhtp_award_actions` (`warehouse/rhtp_award_actions.parquet`, `data/rhtp-award-actions.csv`)

1,435 rows | 20 Parquet columns | Primary key: `award_id`

| Column | Type | Nullable | Definition |
| :--- | :--- | :---: | :--- |
| `award_id` | VARCHAR | No | Deterministic unique award action identifier. |
| `ccn` | VARCHAR | No | Matched 6-character CMS Certification Number. |
| `hospital_name` | VARCHAR | No | Canonical hospital name matching `rural_hospitals.name`. |
| `state` | VARCHAR | No | 2-letter US state postal code. |
| `is_independent` | INT32 | No | `1` if matched hospital is independent, `0` otherwise. |
| `named_recipient` | VARCHAR | No | Exact recipient entity name printed in the official public award record. |
| `is_alias_entity` | INT32 | No | `1` if awardee is a governing district, county authority, or foundation alias linked to the hospital. |
| `is_system_award` | INT32 | No | `1` if award is a parent health-system award rather than facility-specific. |
| `program_label` | VARCHAR | No | Official funding program or state RHTP track name. |
| `record_type` | VARCHAR | No | Award action type from the source publication. |
| `amount_usd` | DOUBLE | No | Published award amount in USD. |
| `award_date` | VARCHAR | Yes | Award publication or execution date (`YYYY-MM-DD`); `NULL` if unstated. |
| `spend_by` | VARCHAR | Yes | Verified spend-by deadline (`YYYY-MM-DD`); `NULL` if not explicitly verified on source. |
| `spend_by_verified` | INT32 | No | `1` only when `spend_by` traces directly to a verified primary source; `0` otherwise. |
| `verification_status` | VARCHAR | No | Provenance verification status code (for example, `verified_exact_ccn` or `verified_legal_entity_alias`). |
| `match_basis` | VARCHAR | No | Plain-English explanation of how the award record matched the hospital CCN. |
| `source_url` | VARCHAR | No | Direct HTTPS URL to the primary public `.gov` or official state portal record (`1,435 / 1,435` populated). |
| `source_label` | VARCHAR | No | Short institutional label for the primary source document. |
| `checked_date` | VARCHAR | No | ISO date when Rural Health Desk last verified the source URL. |
| `profile_url` | VARCHAR | No | Canonical hospital profile URL on `ruralhealthdesk.com`. |

## 3. `rhtp_states` (`warehouse/rhtp_states.parquet`, `data/rhtp-50-state-summary.csv`)

50 rows | 17 Parquet columns | Primary key: `state`

| Column | Type | Nullable | Definition |
| :--- | :--- | :---: | :--- |
| `state` | VARCHAR | No | 2-letter US state postal code. |
| `state_name` | VARCHAR | No | Full US state name. |
| `slug` | VARCHAR | No | Lowercase URL slug on `ruralhealthdesk.com/rhtp-guide/{slug}/`. |
| `lead_agency` | VARCHAR | No | State agency administering RHTP funds. |
| `y1_alloc_m` | DOUBLE | No | Year 1 RHTP allocation in millions of USD. |
| `y2_alloc_m` | DOUBLE | No | Year 2 RHTP allocation in millions of USD. |
| `usa_oblig_m` | DOUBLE | No | Cumulative federal obligated amount in millions of USD from USAspending.gov. |
| `usa_outlay_m` | DOUBLE | No | Cumulative federal outlaid amount in millions of USD from USAspending.gov. |
| `pct_outlaid` | DOUBLE | No | Percentage of obligated federal dollars reported as outlaid. |
| `unspent_pct` | DOUBLE | No | Remaining undrawn percentage (`100.0 - pct_outlaid`). |
| `filed_subawards` | INT32 | No | Count of public subaward filings recorded for the state. |
| `total_hospitals` | INT32 | No | Count of tracked rural hospitals in the state. |
| `independent_hospitals` | INT32 | No | Count of tracked independent rural hospitals in the state. |
| `awarded_hospitals_count` | INT32 | No | Count of rural hospitals in the state with verified public awards. |
| `spend_deadline` | DATE | No | Programmatic spend-window end date (`date32` in Parquet). |
| `spend_window` | VARCHAR | No | Human-readable spend window description. |
| `portal_url` | VARCHAR | No | Official administering state RHTP portal URL. |

## 4. `state_signals` (`warehouse/state_signals.parquet`, `data/state-signals.json`)

204 rows | 10 Parquet columns | Primary key: `signal_id`

| Column | Type | Nullable | Definition |
| :--- | :--- | :---: | :--- |
| `signal_id` | VARCHAR | No | Unique state-level signal identifier. |
| `state` | VARCHAR | No | 2-letter US state postal code. |
| `state_name` | VARCHAR | No | Full US state name. |
| `category` | VARCHAR | No | Signal category (`pool_allocation`, `outlay_pace`, `cost_exclusion`, `subaward_publication`). |
| `as_of_date` | DATE | No | Effective or verified date (`date32` in Parquet). |
| `lead_agency` | VARCHAR | No | State agency administering RHTP funds. |
| `headline` | VARCHAR | No | Short factual summary headline (strictly state-level). |
| `summary` | VARCHAR | No | Supporting factual context paragraph. |
| `rule_id` | VARCHAR | No | Deterministic rule identifier that produced the signal. |
| `source_url` | VARCHAR | No | Primary public source or state portal URL. |

## 5. Additional Live API Datasets (API v1.7.0 / Toolkit v1.6.0)

Four immutable, zero-PII reference datasets are served directly by the live Cloudflare Worker (`https://api.ruralhealthdesk.com`) alongside the core Release `2026-12-22-v2` bundle:

- **CMS Care Compare Quality & HCRIS Capital Signals** (`GET /v1/hospitals/{id}/quality-capital`, MCP `get_hospital_quality_and_capital`): Null-safe Star Rating, Birthing-Friendly, OP-18b ED median wait, SEP-1, HCAHPS, CEHRT, HRRP, HCRIS Average Age of Plant (`15+` yr modernization flag), provider-based RHC/FQHC counts, swing-bed days, and HIT assets across 1,839 rural hospitals.
- **164-Opportunity National 2027 Multi-Grant Catalog** (`GET /v1/multi-grant-match`, MCP `match_hospital_grants`): County-exact Federal Regional Commission matching (ARC, DRA, NBRC, SBRC, Denali, SCRC) and 38 rural health foundations (`no-store`).

- **2027 Multi-Grant Funding Calendar** (`GET /v1/grant-deadlines`, MCP `get_grant_deadlines`): 85 active and upcoming opportunities spanning state RHTP RFAs, 50-state Year 2 RHTP cycles, HRSA FORHP, HHS-HRSA, USDA Rural Development, FCC RHC, and live Grants.gov postings (`grant_calendar_sha256`: `e5a2c62e943b1fe8119fbd97f9278b490be57e17cb8ab8fd759207f9c2c45d1f`).
- **Rural CAH Single Audit PBC Crosswalk** (`GET /v1/compliance/pbc-crosswalk`, MCP `get_cpa_pbc_checklist`): Canonical 6-folder, 23-item Prepared By Client crosswalk reconciled across 7 rural CPA audit firms (`pbc_crosswalk_sha256`: `f7c0c09328bc656a90c3adddf115179367f107300fbfa82909cd6c78be3b64b2`).
- **Additive CC BY 4.0 Supplements** (`data/supplements/`, `GET /v1/supplements`, verified by `data/supplements/supplements-manifest.json`): `fac-cpa-national-summary.json` (aggregate GSA FAC CPA firm graph), `rhtp-state-delta-watch.json` (post-snapshot OR/WA/VA/CA delta watch), `cah-cpa-pbc-crosswalk.json`, and `national-2027-grant-calendar.csv`.

## 6. Expanded Rural Healthcare Safety-Net Universe Tables (v2.0.0, Release `2026-12-23-universe-v1`)

Three strictly zero-PII ZSTD-compressed Apache Parquet tables are committed in `data/` and mirrored into `warehouse/` alongside a unified `rural_safety_net_universe` DuckDB/SQLite view and `data/rural_universe_summary.json` (`universe_sha256`: `1be3513dab9a9b1ad072ea7f8ed9a5ea5a0cc87232385c943977cc144fbe4a89`):

### 6.1 `rural_fqhcs` (`data/rural_fqhcs.parquet`, `warehouse/rural_fqhcs.parquet`)

1,542 rows (covering 11,136 CMS PECOS sites) | 17 Parquet columns | Primary key: `org_key`

| Column | Type | Nullable | Definition |
| :--- | :--- | :---: | :--- |
| `org_key` | VARCHAR | No | Deterministic normalized organization key (`name\|state`). |
| `organization_name` | VARCHAR | No | Cleaned institutional organization name from CMS PECOS FQHC enrollments. |
| `state` | VARCHAR | No | Primary 2-letter US state or territory postal code (most sites). |
| `primary_city` | VARCHAR | No | Primary city in the primary state. |
| `site_count` | INT32 | No | Total CMS PECOS certified FQHC sites operated by the organization. |
| `states_served` | VARCHAR | No | Comma-separated sorted list of 2-letter states/territories served. |
| `sample_ccn` | VARCHAR | Yes | Representative 6-character CMS Certification Number. |
| `sample_npi` | VARCHAR | Yes | Representative 10-digit institutional NPI. |
| `verified_award_count` | INT32 | No | Count of deduplicated recent FY2024-FY2027 verified public healthcare awards. |
| `total_disclosed_award_usd` | DOUBLE | Yes | Total disclosed recent public award USD; strictly `NULL` when `verified_award_count = 0`. |
| `latest_award_date` | VARCHAR | Yes | Latest ISO award date (`YYYY-MM-DD`); `NULL` when source file reports fiscal year only. |
| `has_rhtp_award` | INT32 | No | `1` if matched to an executed CMS RHTP (`ALN 93.798`) subaward, `0` otherwise. |
| `has_hrsa_award` | INT32 | No | `1` if matched to a recent HRSA Health Center (`H80`/`93.224`/`93.527`/`93.526`) or FORHP award. |
| `has_usda_award` | INT32 | No | `1` if matched to a USDA Rural Development healthcare award (`10.766`/`10.855`). |
| `programs_summary` | VARCHAR | Yes | Comma-separated summary of matched federal/state funding families. |
| `single_audit_1m_flag` | INT32 | No | `1` if `total_disclosed_award_usd >= 1,000,000`, `0` otherwise (`2 CFR 200.501` indicator). |
| `source_url` | VARCHAR | No | Primary public `.gov` award or CMS PECOS source URL. |

### 6.2 `rural_rhcs` (`data/rural_rhcs.parquet`, `warehouse/rural_rhcs.parquet`)

2,449 institutional organizations (covering 5,581 CMS-certified Rural Health Clinics; 42 sole-proprietor physician PII records excluded and 88 mapped to institutional clinic DBA names) | 20 Parquet columns | Primary key: `org_key`

| Column | Type | Nullable | Definition |
| :--- | :--- | :---: | :--- |
| `org_key` | VARCHAR | No | Deterministic normalized organization key (`name\|state`). |
| `organization_name` | VARCHAR | No | Cleaned institutional organization or clinic DBA name (zero personal-only physician names). |
| `clinic_model` | VARCHAR | No | `provider_based` (CMS PB-RHC CCN ranges `3400-3499`/`3975-3999`/`8500-8999` or hospital-matched) vs. `independent_or_group`. |
| `hospital_affiliated` | INT32 | No | `1` if `provider_based`, `0` otherwise. |
| `linked_hospital_ccn` | VARCHAR | Yes | Matched CCN in `rural_hospitals` when directly affiliated with a tracked rural hospital (prevents cross-table double counting). |
| `state` | VARCHAR | No | Primary 2-letter US state or territory postal code. |
| `primary_city` | VARCHAR | No | Primary clinic city. |
| `clinic_count` | INT32 | No | Count of CMS-certified RHC sites operated by the organization. |
| `states_served` | VARCHAR | No | Comma-separated sorted states served. |
| `sample_ccn` | VARCHAR | Yes | Representative CMS Certification Number. |
| `sample_npi` | VARCHAR | Yes | Representative institutional NPI. |
| `verified_award_count` | INT32 | No | Count of deduplicated recent public healthcare awards (non-hospital-linked RHC awards). |
| `total_disclosed_award_usd` | DOUBLE | Yes | Total disclosed award USD; strictly `NULL` when unmatched. |
| `latest_award_date` | VARCHAR | Yes | Latest ISO award date; `NULL` if fiscal-year only. |
| `has_rhtp_award` | INT32 | No | `1` if matched to an executed CMS RHTP award. |
| `has_hrsa_award` | INT32 | No | `1` if matched to a recent HRSA award. |
| `has_usda_award` | INT32 | No | `1` if matched to a recent USDA Rural Development award. |
| `programs_summary` | VARCHAR | Yes | Comma-separated funding families. |
| `single_audit_1m_flag` | INT32 | No | `1` if `total_disclosed_award_usd >= 1,000,000`, `0` otherwise. |
| `source_url` | VARCHAR | No | Primary public `.gov` award or CMS PECOS URL. |

### 6.3 `rural_safety_net_orgs` (`data/rural_safety_net_orgs.parquet`, `warehouse/rural_safety_net_orgs.parquet`)

986 curated funded non-hospital, non-FQHC, non-RHC rural healthcare safety-net grantees across 49 states | 18 Parquet columns | Primary key: `org_key`

| Column | Type | Nullable | Definition |
| :--- | :--- | :---: | :--- |
| `org_key` | VARCHAR | No | Deterministic normalized organization key (`name\|state`). |
| `organization_name` | VARCHAR | No | Clean institutional name (excludes urban universities, consulting firms, state prime agencies, commercial chains, K-12 districts, and non-healthcare agencies). |
| `org_type` | VARCHAR | No | Institutional class: `behavioral_health_cmhc`, `county_public_health`, `rural_ems_fire_medical`, or `tribal_ihs_health`. |
| `state` | VARCHAR | No | 2-letter US state postal code. |
| `primary_city` | VARCHAR | Yes | City reported in public award records; `NULL` if absent. |
| `verified_award_count` | INT32 | No | Count of deduplicated recent verified public healthcare awards. |
| `total_disclosed_award_usd` | DOUBLE | No | Sum of deduplicated recent verified public awards in USD (`> 0`). |
| `latest_award_date` | VARCHAR | Yes | Latest ISO award date (`YYYY-MM-DD`). |
| `has_rhtp_award` | INT32 | No | `1` if funded under CMS RHTP (`ALN 93.798`). |
| `has_hrsa_award` | INT32 | No | `1` if funded under HRSA programs. |
| `has_samhsa_award` | INT32 | No | `1` if funded under SAMHSA behavioral health/CCBHC/SUD programs. |
| `has_ihs_award` | INT32 | No | `1` if funded under Indian Health Service (IHS) compacts or tribal health grants. |
| `has_cdc_award` | INT32 | No | `1` if funded under CDC public health grants. |
| `has_usda_award` | INT32 | No | `1` if funded under USDA Rural Development Community Facilities or Telemedicine (`10.766`/`10.855`). |
| `programs_summary` | VARCHAR | No | Comma-separated funding families. |
| `single_audit_1m_flag` | INT32 | No | `1` if `total_disclosed_award_usd >= 1,000,000`, `0` otherwise. |
| `dataset_provenance` | VARCHAR | No | Public registry lineage label (for example, `CMS RHTP / USAspending`, `HRSA Data Warehouse`). |
| `source_url` | VARCHAR | No | Direct HTTPS public `.gov` or official portal source URL. |

## 7. Canonical 2027 Rural Grant Deadlines Table (v2.1.0, Release `2026-12-23-deadlines-v1`)

### 7.1 `rural_grant_deadlines` (`data/rural_grant_deadlines.parquet`, `warehouse/rural_grant_deadlines.parquet`)

95 verified active and upcoming 2027 opportunities (`54` `state_rhtp` covering all 50 states + `41` `federal_nofo`, zero expired dates prior to `2026-12-23`) | 13 Parquet columns | Primary key: `deadline_id` | `deadlines_sha256`: `837ff37483bc5ce3fa85e3af0fa93f148fa8d33a82cf8c2c002e25e81619a5d6`

| Column | Type | Nullable | Definition |
| :--- | :--- | :---: | :--- |
| `deadline_id` | VARCHAR | No | Deterministic unique opportunity identifier (for example, `RHTP-MO-CAT3-CAT4-2027`, `RHTP-Y2-KS`, `FED-HRSA-27-019`). |
| `program_scope` | VARCHAR | No | Funding tier scope: `state_rhtp` or `federal_nofo`. |
| `agency_or_state` | VARCHAR | No | Administering state RHTP agency or federal agency/operating division (for example, `HRSA FORHP`, `USDA Rural Development`). |
| `state_code` | VARCHAR | No | 2-letter US state postal code for state RHTP RFAs, or `ALL` for national federal NOFOs. |
| `program_name` | VARCHAR | No | Official funding program or Year 2 RFA title. |
| `opportunity_number` | VARCHAR | No | Published NOFO / RFA / ALN identifier (empty string if state portal has not yet posted a solicitation number). |
| `close_date` | VARCHAR | No | Confirmed or projected ISO close date (`YYYY-MM-DD`, strictly `>= 2026-12-23`), or empty string `""` for rolling or quarterly forecast windows. |
| `window_label` | VARCHAR | No | Plain-English deadline or expected cycle label (for example, `January 13, 2027` or `Q1 2027 Forecast`). |
| `status` | VARCHAR | No | Verified schedule status: `open_confirmed`, `forecast_2027`, or `rolling_2027`. |
| `eligible_org_types` | VARCHAR | No | Pipe-delimited subset of tracked rural safety-net classes (`rural_hospital`, `fqhc`, `rhc`, `behavioral_health_cmhc`, `county_public_health`, `rural_ems_fire_medical`, `tribal_ihs_health`). |
| `estimated_funding_usd` | DOUBLE | Yes | Published total pool or estimated funding amount in USD; `NULL` when unstated in official notice. |
| `focus_areas` | VARCHAR | No | Concise scope and eligible project summary. |
| `source_url` | VARCHAR | No | Direct verified HTTPS `.gov` or official administering state portal URL. |

## 8. v3.1.0 National Intelligence Tables (Release `2026-12-26-v3.1-intel`, Manifest `data/v3-intelligence-manifest.json`)

Three strictly zero-PII ZSTD-compressed Apache Parquet tables are committed in `data/` and mirrored into `warehouse/`, SQLite, and DuckDB (`14` total ZSTD Parquet tables):

### 8.1 `hospital_financial_stress_v1` (`data/hospital_financial_stress_v1.parquet`, `warehouse/hospital_financial_stress_v1.parquet`)

1,838 active rural hospitals | 52 Parquet columns | Primary key: `ccn`

- Covers 5-year CMS HCRIS Form 2552-10 operating margin trajectories (`operating_margin_latest_pct`, `operating_margin_5yr_avg_pct`, `operating_margin_change_bps`, `negative_margin_years_count`, `chronic_negative_margin`, `margin_trajectory`), composite stress scoring (`stress_tier`, `composite_stress_score`, plus 5 component point columns), verified liquidity (`days_cash_on_hand`, strictly `NULL` when `days_cash_status` is not `verified`; zero negative days-cash artifacts), aging plant and capital gap (`avg_age_of_plant_years`, `aging_plant_15yr_plus`, `aging_plant_unfunded_mismatch`, `has_facility_award`, `verified_rhtp_award_usd`), contract labor stress (`contract_labor_latest_usd`, `contract_labor_pct_op_exp`, `contract_labor_spike`, `contract_labor_stress_level`), CMS POS clinical care deserts (`active_desert_flags`, `active_desert_count`), strategic door track (`door_recommendation`), and plain-English diagnostic (`cfo_diagnostic_sentence`).

### 8.2 `rural_cpa_audit_market_v1` (`data/rural_cpa_audit_market_v1.parquet`, `warehouse/rural_cpa_audit_market_v1.parquet`)

117 canonical public GSA Federal Audit Clearinghouse (FAC) rural CPA firms | 21 Parquet columns | Primary key: `direct_rank`

- Strictly firm-level public GSA FAC aggregates (`direct_rank`, `cpa_firm`, `states`, `states_count`, `direct_rural_hospitals`, `consolidated_parent_hospitals`, `total_matched_hospitals`, `independent_direct_hospitals`, `funded_direct_hospitals`, `funded_total_hospitals`, `verified_rhtp_direct_usd`, `verified_rhtp_total_usd`, `hospitals_with_findings`, `finding_rate_pct`, `unique_findings_total`, `material_weakness_findings`, `significant_deficiency_findings`, `questioned_cost_findings`, `repeat_findings`, `modified_opinion_findings`, `top_compliance_areas_summary`). Strictly zero individual partner names, emails, phone numbers, or hospital-level client lists.

### 8.3 `state_rhtp_vouchers_50of50_v1` (`data/state_rhtp_vouchers_50of50_v1.parquet`, `warehouse/state_rhtp_vouchers_50of50_v1.parquet`)

50 of 50 US states verified (zero fallback stubs) | 27 Parquet columns | Primary key: `state_code`

- Covers all 50 US states (`state_code`, `state_name`, `verification_status` = `verified` across all 50 states, `verification_wave` across `core6_deep_spec`, `baseline_verified`, `wave1_verified`, `wave2_verified`, and `wave3_verified`), `administering_agency`, `official_rhtp_url`, `reimbursement_portal_name`, `portal_url`, `portal_status`, `draw_cadence`, `progress_report_cadence`, `admin_cap_federal_pct`, `admin_cap_subrecipient_pct` (strictly `NULL` when no state cap below 10 percent is posted), `indirect_allowed` (`1` allowed, `0` disallowed, `NULL` where unstated), `admin_indirect_guidance`, `match_cost_share_rule`, `budget_mod_guidance`, `prime_spend_window_label`, `executed_subaward_pop_dates`, `executed_subaward_template_url`, `state_food_rule`, `capital_exclusions`, `rubric_summary`, `foia_law`, `foia_portal_url`, `foia_note`, and `source_urls`.

## Scope and Boundary Notice

Informational public-record synthesis only. Rural Health Desk is not a CPA firm or law firm and does not issue CPA audit opinions or legal advice. Pass-through agencies make case-by-case `2 CFR 200.331` subrecipient determinations, and hospital management with its external CPA determines `2 CFR 200.501` Single Audit applicability based on aggregate federal expenditures in each fiscal year.
