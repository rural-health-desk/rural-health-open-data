-- Rural Health Open Data: Native DuckDB and Apache Parquet Build Script
-- Run from the repository root:
--   duckdb warehouse/rural_health_desk.duckdb < scripts/build_duckdb.sql
--
-- Produces:
--   warehouse/rural_hospitals.parquet
--   warehouse/rhtp_award_actions.parquet
--   warehouse/rhtp_states.parquet
--   warehouse/state_signals.parquet

CREATE OR REPLACE TABLE release_meta AS
SELECT
    CAST(release_id AS VARCHAR) AS release_id,
    CAST(generated_at AS VARCHAR) AS generated_at,
    CAST(schema_version AS VARCHAR) AS schema_version,
    CAST(license_data AS VARCHAR) AS license_data,
    CAST(license_code AS VARCHAR) AS license_code,
    CAST(worker_snapshot_sha256 AS VARCHAR) AS worker_snapshot_sha256,
    CAST(notice AS VARCHAR) AS notice
FROM read_json_auto('data/release-manifest.json');

CREATE OR REPLACE TABLE rural_hospitals AS
SELECT
    CAST(ccn AS VARCHAR) AS ccn,
    COALESCE(
        NULLIF(TRIM(CAST(slug AS VARCHAR)), ''),
        regexp_extract(rtrim(CAST(profile_url AS VARCHAR), '/'), '([^/]+)$', 1)
    ) AS slug,
    CAST(name AS VARCHAR) AS name,
    CAST(city AS VARCHAR) AS city,
    CAST(county AS VARCHAR) AS county,
    UPPER(CAST(state AS VARCHAR)) AS state,
    CAST(hospital_type AS VARCHAR) AS hospital_type,
    CASE WHEN LOWER(CAST(is_cah AS VARCHAR)) IN ('true', '1') THEN 1 ELSE 0 END AS is_cah,
    CASE WHEN LOWER(CAST(is_independent AS VARCHAR)) IN ('true', '1') THEN 1 ELSE 0 END AS is_independent,
    CAST(ownership AS VARCHAR) AS ownership,
    TRY_CAST(NULLIF(TRIM(CAST(beds AS VARCHAR)), '') AS INTEGER) AS beds,
    TRY_CAST(NULLIF(TRIM(CAST(ftes AS VARCHAR)), '') AS DOUBLE) AS ftes,
    NULLIF(TRIM(CAST(cms_fy AS VARCHAR)), '') AS cms_fy,
    NULLIF(TRIM(CAST(cms_fy AS VARCHAR)), '') AS fy_short,
    TRY_CAST(NULLIF(TRIM(CAST(net_patient_rev_usd AS VARCHAR)), '') AS DOUBLE) AS net_patient_rev_usd,
    TRY_CAST(NULLIF(TRIM(CAST(operating_margin_pct AS VARCHAR)), '') AS DOUBLE) AS operating_margin_pct,
    TRY_CAST(NULLIF(TRIM(CAST(days_cash AS VARCHAR)), '') AS DOUBLE) AS days_cash,
    TRY_CAST(NULLIF(TRIM(CAST(contract_labor_usd AS VARCHAR)), '') AS DOUBLE) AS contract_labor_usd,
    TRY_CAST(NULLIF(TRIM(CAST(ed_transfer_min AS VARCHAR)), '') AS DOUBLE) AS ed_transfer_min,
    NULLIF(TRIM(CAST(ehr_vendor AS VARCHAR)), '') AS ehr_vendor,
    TRY_CAST(NULLIF(TRIM(CAST(hpsa_pc_score AS VARCHAR)), '') AS DOUBLE) AS hpsa_pc_score,
    TRY_CAST(NULLIF(TRIM(CAST(hpsa_mh_score AS VARCHAR)), '') AS DOUBLE) AS hpsa_mh_score,
    CASE WHEN LOWER(CAST(mua_designated AS VARCHAR)) IN ('true', '1') THEN 1 ELSE 0 END AS mua_designated,
    CASE WHEN LOWER(CAST(birthing_friendly AS VARCHAR)) IN ('true', '1') THEN 1 ELSE 0 END AS birthing_friendly,
    CAST(award_status_label AS VARCHAR) AS award_status_label,
    CASE WHEN COALESCE(TRY_CAST(verified_facility_award_count AS INTEGER), 0) > 0 THEN 1 ELSE 0 END AS has_facility_award,
    COALESCE(TRY_CAST(verified_facility_award_count AS INTEGER), 0) AS verified_facility_award_count,
    TRY_CAST(NULLIF(TRIM(CAST(total_verified_facility_awards_usd AS VARCHAR)), '') AS DOUBLE) AS total_verified_facility_awards_usd,
    TRY_CAST(NULLIF(TRIM(CAST(total_verified_facility_awards_usd AS VARCHAR)), '') AS DOUBLE) AS total_verified_awards_usd,
    CAST(profile_url AS VARCHAR) AS profile_url
FROM read_csv_auto('data/rural-hospitals-benchmark.csv', ALL_VARCHAR = TRUE, HEADER = TRUE);

CREATE OR REPLACE TABLE rhtp_award_actions AS
SELECT
    CAST(award_id AS VARCHAR) AS award_id,
    CAST(ccn AS VARCHAR) AS ccn,
    CAST(hospital_name AS VARCHAR) AS hospital_name,
    UPPER(CAST(state AS VARCHAR)) AS state,
    CASE WHEN LOWER(CAST(is_independent AS VARCHAR)) IN ('true', '1') THEN 1 ELSE 0 END AS is_independent,
    CAST(named_recipient AS VARCHAR) AS named_recipient,
    CASE WHEN LOWER(CAST(is_alias_entity AS VARCHAR)) IN ('true', '1') THEN 1 ELSE 0 END AS is_alias_entity,
    CASE WHEN LOWER(CAST(is_system_award AS VARCHAR)) IN ('true', '1') THEN 1 ELSE 0 END AS is_system_award,
    CAST(program_label AS VARCHAR) AS program_label,
    CAST(record_type AS VARCHAR) AS record_type,
    COALESCE(TRY_CAST(amount_usd AS DOUBLE), 0.0) AS amount_usd,
    NULLIF(TRIM(CAST(award_date AS VARCHAR)), '') AS award_date,
    NULLIF(TRIM(CAST(spend_by AS VARCHAR)), '') AS spend_by,
    CASE WHEN LOWER(CAST(spend_by_verified AS VARCHAR)) IN ('true', '1') THEN 1 ELSE 0 END AS spend_by_verified,
    CAST(verification_status AS VARCHAR) AS verification_status,
    CAST(match_basis AS VARCHAR) AS match_basis,
    CAST(source_url AS VARCHAR) AS source_url,
    CAST(source_label AS VARCHAR) AS source_label,
    CAST(checked_date AS VARCHAR) AS checked_date,
    CAST(profile_url AS VARCHAR) AS profile_url
FROM read_csv_auto('data/rhtp-award-actions.csv', ALL_VARCHAR = TRUE, HEADER = TRUE);

CREATE OR REPLACE TABLE rhtp_states AS
WITH state_csv AS (
    SELECT
        UPPER(TRIM("Code")) AS state,
        TRIM("State") AS state_name,
        TRIM("Administering Agency") AS lead_agency,
        TRY_CAST(NULLIF(TRIM("Year 1 Allocation ($M)"), '') AS DOUBLE) AS y1_alloc_m,
        TRY_CAST(NULLIF(TRIM("Year 2 Allocation ($M)"), '') AS DOUBLE) AS y2_alloc_m,
        TRY_CAST(NULLIF(TRIM("Federal Obligated ($M)"), '') AS DOUBLE) AS usa_oblig_m,
        TRY_CAST(NULLIF(TRIM("Federal Outlaid ($M)"), '') AS DOUBLE) AS usa_outlay_m,
        COALESCE(TRY_CAST(NULLIF(TRIM("Share Outlaid (%)"), '') AS DOUBLE), 0.0) AS pct_outlaid,
        COALESCE(TRY_CAST(NULLIF(TRIM("Filed Subawards"), '') AS INTEGER), 0) AS filed_subawards,
        COALESCE(TRY_CAST(NULLIF(TRIM("Tracked Rural Hospitals"), '') AS INTEGER), 0) AS total_hospitals,
        COALESCE(TRY_CAST(NULLIF(TRIM("Independent Rural Hospitals"), '') AS INTEGER), 0) AS independent_hospitals,
        COALESCE(TRY_CAST(NULLIF(TRIM("Hospitals with Verified Awards"), '') AS INTEGER), 0) AS awarded_hospitals_count,
        TRIM("Spend Window") AS spend_window,
        TRIM("Portal URL") AS portal_url
    FROM read_csv_auto('data/rhtp-50-state-summary.csv', ALL_VARCHAR = TRUE, HEADER = TRUE)
),
signal_states AS (
    SELECT
        UPPER(TRIM(st.state)) AS state,
        st.slug AS slug,
        TRY_CAST(st.unspent_pct AS DOUBLE) AS unspent_pct,
        TRY_CAST(st.spend_deadline AS DATE) AS spend_deadline
    FROM (
        SELECT unnest(states) AS st
        FROM read_json_auto('data/state-signals.json')
    )
)
SELECT
    c.state,
    c.state_name,
    COALESCE(NULLIF(TRIM(s.slug), ''), LOWER(REPLACE(c.state_name, ' ', '-'))) AS slug,
    c.lead_agency,
    c.y1_alloc_m,
    c.y2_alloc_m,
    c.usa_oblig_m,
    c.usa_outlay_m,
    c.pct_outlaid,
    COALESCE(s.unspent_pct, ROUND(100.0 - COALESCE(c.pct_outlaid, 0.0), 1)) AS unspent_pct,
    c.filed_subawards,
    c.total_hospitals,
    c.independent_hospitals,
    c.awarded_hospitals_count,
    s.spend_deadline AS spend_deadline,
    c.spend_window,
    c.portal_url
FROM state_csv c
LEFT JOIN signal_states s ON s.state = c.state;

CREATE OR REPLACE VIEW states_rhtp AS
SELECT * FROM rhtp_states;

CREATE OR REPLACE VIEW rhtp_states_csv AS
SELECT
    state_name AS "State",
    state AS "Code",
    lead_agency AS "Administering Agency",
    y1_alloc_m AS "Year 1 Allocation ($M)",
    y2_alloc_m AS "Year 2 Allocation ($M)",
    usa_oblig_m AS "Federal Obligated ($M)",
    usa_outlay_m AS "Federal Outlaid ($M)",
    pct_outlaid AS "Share Outlaid (%)",
    total_hospitals AS "Tracked Rural Hospitals",
    independent_hospitals AS "Independent Rural Hospitals",
    awarded_hospitals_count AS "Hospitals with Verified Awards",
    filed_subawards AS "Filed Subawards",
    spend_window AS "Spend Window",
    portal_url AS "Portal URL"
FROM rhtp_states;

CREATE OR REPLACE TABLE state_signals AS
WITH raw_states AS (
    SELECT unnest(states) AS st
    FROM read_json_auto('data/state-signals.json')
),
flat_signals AS (
    SELECT
        st.state AS state,
        st.state_name AS state_name,
        st.lead_agency AS lead_agency,
        unnest(st.signals) AS sig
    FROM raw_states
)
SELECT
    sig.signal_id AS signal_id,
    COALESCE(sig.state, state) AS state,
    state_name,
    sig.category AS category,
    TRY_CAST(sig.effective_date AS DATE) AS as_of_date,
    lead_agency,
    sig.headline AS headline,
    sig.detail AS summary,
    sig.rule_id AS rule_id,
    sig.source_url AS source_url
FROM flat_signals;

COPY rural_hospitals TO 'warehouse/rural_hospitals.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
COPY rhtp_award_actions TO 'warehouse/rhtp_award_actions.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
COPY rhtp_states TO 'warehouse/rhtp_states.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
COPY state_signals TO 'warehouse/state_signals.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);

CREATE OR REPLACE TABLE hospital_service_line_deserts AS
SELECT
    CAST(ccn AS VARCHAR) AS ccn,
    CAST(name AS VARCHAR) AS name,
    UPPER(CAST(state AS VARCHAR)) AS state,
    CAST(county AS VARCHAR) AS county,
    NULLIF(TRIM(CAST(county_fips AS VARCHAR)), '') AS county_fips,
    CAST(hospital_type AS VARCHAR) AS hospital_type,
    CASE WHEN LOWER(TRIM(CAST(is_cah AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(is_cah AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS is_cah,
    CASE WHEN LOWER(TRIM(CAST(is_independent AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(is_independent AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS is_independent,
    CAST(pos_dataset_release AS VARCHAR) AS pos_dataset_release,
    TRY_CAST(NULLIF(TRIM(CAST(bed_cnt AS VARCHAR)), '') AS INTEGER) AS bed_cnt,
    TRY_CAST(NULLIF(TRIM(CAST(crtfd_bed_cnt AS VARCHAR)), '') AS INTEGER) AS crtfd_bed_cnt,
    TRY_CAST(NULLIF(TRIM(CAST(operating_room_cnt AS VARCHAR)), '') AS INTEGER) AS operating_room_cnt,
    CASE WHEN LOWER(TRIM(CAST(cah_swing_bed_sw AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(cah_swing_bed_sw AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS cah_swing_bed_sw,
    CASE WHEN LOWER(TRIM(CAST(has_ob_services AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_ob_services AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_ob_services,
    NULLIF(TRIM(CAST(ob_srvc_mode AS VARCHAR)), '') AS ob_srvc_mode,
    CASE WHEN LOWER(TRIM(CAST(birthing_friendly_care_compare AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(birthing_friendly_care_compare AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS birthing_friendly_care_compare,
    CASE WHEN LOWER(TRIM(CAST(maternity_desert_candidate AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(maternity_desert_candidate AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS maternity_desert_candidate,
    CASE WHEN LOWER(TRIM(CAST(has_icu AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_icu AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_icu,
    CASE WHEN LOWER(TRIM(CAST(has_ccu AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_ccu AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_ccu,
    CASE WHEN LOWER(TRIM(CAST(has_icu_or_ccu AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_icu_or_ccu AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_icu_or_ccu,
    CASE WHEN LOWER(TRIM(CAST(has_nicu AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_nicu AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_nicu,
    CASE WHEN LOWER(TRIM(CAST(icu_gap_candidate AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(icu_gap_candidate AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS icu_gap_candidate,
    CASE WHEN LOWER(TRIM(CAST(has_inpatient_psych_srvc AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_inpatient_psych_srvc AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_inpatient_psych_srvc,
    CASE WHEN LOWER(TRIM(CAST(has_any_inpatient_psych_capability AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_any_inpatient_psych_capability AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_any_inpatient_psych_capability,
    CASE WHEN LOWER(TRIM(CAST(has_emergency_psych AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_emergency_psych AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_emergency_psych,
    CASE WHEN LOWER(TRIM(CAST(has_outpatient_psych AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_outpatient_psych AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_outpatient_psych,
    CASE WHEN LOWER(TRIM(CAST(has_alcohol_drug_sud_srvc AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_alcohol_drug_sud_srvc AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_alcohol_drug_sud_srvc,
    CASE WHEN LOWER(TRIM(CAST(behavioral_health_gap_candidate AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(behavioral_health_gap_candidate AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS behavioral_health_gap_candidate,
    CASE WHEN LOWER(TRIM(CAST(severe_bh_gap_no_ip_no_er_no_sud AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(severe_bh_gap_no_ip_no_er_no_sud AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS severe_bh_gap_no_ip_no_er_no_sud,
    CASE WHEN LOWER(TRIM(CAST(has_dedicated_er AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_dedicated_er AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_dedicated_er,
    CASE WHEN LOWER(TRIM(CAST(has_urgent_care AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_urgent_care AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_urgent_care,
    CASE WHEN LOWER(TRIM(CAST(has_ct_scan AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_ct_scan AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_ct_scan,
    NULLIF(TRIM(CAST(ct_scan_srvc_mode AS VARCHAR)), '') AS ct_scan_srvc_mode,
    CASE WHEN LOWER(TRIM(CAST(ct_gap_candidate AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(ct_gap_candidate AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS ct_gap_candidate,
    CASE WHEN LOWER(TRIM(CAST(has_mri AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_mri AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_mri,
    NULLIF(TRIM(CAST(mri_srvc_mode AS VARCHAR)), '') AS mri_srvc_mode,
    CASE WHEN LOWER(TRIM(CAST(mri_gap_candidate AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(mri_gap_candidate AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS mri_gap_candidate,
    CASE WHEN LOWER(TRIM(CAST(has_chemotherapy AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_chemotherapy AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_chemotherapy,
    NULLIF(TRIM(CAST(chemotherapy_srvc_mode AS VARCHAR)), '') AS chemotherapy_srvc_mode,
    CASE WHEN LOWER(TRIM(CAST(oncology_chemo_gap_candidate AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(oncology_chemo_gap_candidate AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS oncology_chemo_gap_candidate,
    CASE WHEN LOWER(TRIM(CAST(has_cardiac_cath_lab AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_cardiac_cath_lab AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_cardiac_cath_lab,
    CASE WHEN LOWER(TRIM(CAST(has_pediatrics AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_pediatrics AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_pediatrics,
    CASE WHEN LOWER(TRIM(CAST(has_acute_renal_dialysis AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_acute_renal_dialysis AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_acute_renal_dialysis,
    TRY_CAST(NULLIF(TRIM(CAST(affiliated_rhc_cnt AS VARCHAR)), '') AS INTEGER) AS affiliated_rhc_cnt,
    TRY_CAST(NULLIF(TRIM(CAST(affiliated_hha_cnt AS VARCHAR)), '') AS INTEGER) AS affiliated_hha_cnt,
    TRY_CAST(NULLIF(TRIM(CAST(affiliated_hospice_cnt AS VARCHAR)), '') AS INTEGER) AS affiliated_hospice_cnt,
    TRY_CAST(NULLIF(TRIM(CAST(affiliated_fqhc_cnt AS VARCHAR)), '') AS INTEGER) AS affiliated_fqhc_cnt,
    TRY_CAST(NULLIF(TRIM(CAST(affiliated_ambulance_cnt AS VARCHAR)), '') AS INTEGER) AS affiliated_ambulance_cnt,
    CASE WHEN LOWER(TRIM(CAST(home_health_hospice_gap AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(home_health_hospice_gap AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS home_health_hospice_gap,
    TRY_CAST(NULLIF(TRIM(CAST(service_line_gap_count AS VARCHAR)), '') AS INTEGER) AS service_line_gap_count,
    NULLIF(TRIM(CAST(care_desert_tags AS VARCHAR)), '') AS care_desert_tags,
    NULLIF(TRIM(CAST(aligned_grant_tracks AS VARCHAR)), '') AS aligned_grant_tracks
FROM read_csv_auto('data/supplements/hospital_service_line_deserts.csv', ALL_VARCHAR = TRUE, HEADER = TRUE);

CREATE OR REPLACE TABLE hospital_supporting_foundations AS
SELECT
    CAST(ccn AS VARCHAR) AS ccn,
    CAST(hospital_name AS VARCHAR) AS hospital_name,
    UPPER(CAST(state AS VARCHAR)) AS state,
    CAST(county AS VARCHAR) AS county,
    CASE WHEN LOWER(TRIM(CAST(hospital_is_independent AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(hospital_is_independent AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS hospital_is_independent,
    NULLIF(TRIM(CAST(hospital_primary_ein AS VARCHAR)), '') AS hospital_primary_ein,
    CASE WHEN LOWER(TRIM(CAST(hospital_primary_ein_is_foundation AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(hospital_primary_ein_is_foundation AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS hospital_primary_ein_is_foundation,
    CAST(foundation_ein AS VARCHAR) AS foundation_ein,
    CAST(foundation_irs_legal_name AS VARCHAR) AS foundation_irs_legal_name,
    NULLIF(TRIM(CAST(foundation_city AS VARCHAR)), '') AS foundation_city,
    NULLIF(TRIM(CAST(foundation_state AS VARCHAR)), '') AS foundation_state,
    NULLIF(TRIM(CAST(foundation_zip5 AS VARCHAR)), '') AS foundation_zip5,
    NULLIF(TRIM(CAST(ntee_cd AS VARCHAR)), '') AS ntee_cd,
    NULLIF(TRIM(CAST(subsection AS VARCHAR)), '') AS subsection,
    NULLIF(TRIM(CAST(foundation_cd AS VARCHAR)), '') AS foundation_cd,
    NULLIF(TRIM(CAST(tax_period AS VARCHAR)), '') AS tax_period,
    TRY_CAST(NULLIF(TRIM(CAST(asset_amt_usd AS VARCHAR)), '') AS BIGINT) AS asset_amt_usd,
    TRY_CAST(NULLIF(TRIM(CAST(revenue_amt_usd AS VARCHAR)), '') AS BIGINT) AS revenue_amt_usd,
    CASE WHEN LOWER(TRIM(CAST(has_990_extract AS VARCHAR))) = 'true' THEN TRUE WHEN LOWER(TRIM(CAST(has_990_extract AS VARCHAR))) = 'false' THEN FALSE ELSE NULL END AS has_990_extract,
    TRY_CAST(NULLIF(TRIM(CAST(fdn_990_tax_year AS VARCHAR)), '') AS INTEGER) AS fdn_990_tax_year,
    TRY_CAST(NULLIF(TRIM(CAST(fdn_990_total_revenue_usd AS VARCHAR)), '') AS BIGINT) AS fdn_990_total_revenue_usd,
    TRY_CAST(NULLIF(TRIM(CAST(fdn_990_net_assets_usd AS VARCHAR)), '') AS BIGINT) AS fdn_990_net_assets_usd,
    TRY_CAST(NULLIF(TRIM(CAST(fdn_990_unrestricted_net_assets_usd AS VARCHAR)), '') AS BIGINT) AS fdn_990_unrestricted_net_assets_usd,
    TRY_CAST(NULLIF(TRIM(CAST(fdn_990_grants_to_govt_usd AS VARCHAR)), '') AS BIGINT) AS fdn_990_grants_to_govt_usd
FROM read_csv_auto('data/supplements/hospital_supporting_foundations.csv', ALL_VARCHAR = TRUE, HEADER = TRUE);

COPY hospital_service_line_deserts TO 'warehouse/hospital_service_line_deserts.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
COPY hospital_supporting_foundations TO 'warehouse/hospital_supporting_foundations.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);

CREATE OR REPLACE TABLE rural_fqhcs AS
SELECT * FROM read_parquet('data/rural_fqhcs.parquet');

CREATE OR REPLACE TABLE rural_rhcs AS
SELECT * FROM read_parquet('data/rural_rhcs.parquet');

CREATE OR REPLACE TABLE rural_safety_net_orgs AS
SELECT * FROM read_parquet('data/rural_safety_net_orgs.parquet');

CREATE OR REPLACE TABLE rural_grant_deadlines AS
SELECT * FROM read_parquet('data/rural_grant_deadlines.parquet');

CREATE OR REPLACE TABLE rural_grant_rulebook AS
SELECT * FROM read_parquet('data/rural_grant_rulebook.parquet');

CREATE OR REPLACE TABLE hospital_financial_stress_v1 AS
SELECT * FROM read_parquet('data/hospital_financial_stress_v1.parquet');

CREATE OR REPLACE TABLE rural_cpa_audit_market_v1 AS
SELECT * FROM read_parquet('data/rural_cpa_audit_market_v1.parquet');

CREATE OR REPLACE TABLE state_rhtp_vouchers_50of50_v1 AS
SELECT * FROM read_parquet('data/state_rhtp_vouchers_50of50_v1.parquet');

CREATE OR REPLACE VIEW rural_safety_net_universe AS
SELECT
    ccn AS org_key,
    name AS organization_name,
    'rural_hospital' AS org_type,
    state,
    city AS primary_city,
    1 AS site_count,
    verified_facility_award_count AS verified_award_count,
    total_verified_facility_awards_usd AS total_disclosed_award_usd,
    CASE WHEN total_verified_facility_awards_usd >= 1000000 THEN 1 ELSE 0 END AS single_audit_1m_flag
FROM rural_hospitals
UNION ALL
SELECT
    org_key,
    organization_name,
    'fqhc' AS org_type,
    state,
    primary_city,
    site_count,
    verified_award_count,
    total_disclosed_award_usd,
    single_audit_1m_flag
FROM rural_fqhcs
UNION ALL
SELECT
    org_key,
    organization_name,
    'rhc' AS org_type,
    state,
    primary_city,
    clinic_count AS site_count,
    verified_award_count,
    total_disclosed_award_usd,
    single_audit_1m_flag
FROM rural_rhcs
UNION ALL
SELECT
    org_key,
    organization_name,
    org_type,
    state,
    primary_city,
    1 AS site_count,
    verified_award_count,
    total_disclosed_award_usd,
    single_audit_1m_flag
FROM rural_safety_net_orgs;

COPY rural_fqhcs TO 'warehouse/rural_fqhcs.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
COPY rural_rhcs TO 'warehouse/rural_rhcs.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
COPY rural_safety_net_orgs TO 'warehouse/rural_safety_net_orgs.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
COPY rural_grant_deadlines TO 'warehouse/rural_grant_deadlines.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
COPY rural_grant_rulebook TO 'warehouse/rural_grant_rulebook.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
COPY hospital_financial_stress_v1 TO 'warehouse/hospital_financial_stress_v1.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
COPY rural_cpa_audit_market_v1 TO 'warehouse/rural_cpa_audit_market_v1.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
COPY state_rhtp_vouchers_50of50_v1 TO 'warehouse/state_rhtp_vouchers_50of50_v1.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
