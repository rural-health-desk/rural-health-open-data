-- Rural Health Open Data: Native DuckDB and Parquet Build Script
-- Run from the repository root:
--   duckdb warehouse/rural_health_desk.duckdb < scripts/build_duckdb.sql
--
-- Produces:
--   warehouse/rural_hospitals.parquet
--   warehouse/rhtp_award_actions.parquet
--   warehouse/rhtp_states.parquet
--   warehouse/states_rhtp.parquet
--   warehouse/state_signals.parquet

CREATE OR REPLACE TABLE rural_hospitals AS
SELECT
    CAST(ccn AS VARCHAR) AS ccn,
    regexp_extract(rtrim(profile_url, '/'), '([^/]+)$', 1) AS slug,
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
FROM read_csv_auto('data/rural-hospitals-benchmark.csv', ALL_VARCHAR = TRUE);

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
FROM read_csv_auto('data/rhtp-award-actions.csv', ALL_VARCHAR = TRUE);

CREATE OR REPLACE TABLE rhtp_states AS
WITH state_csv AS (
    SELECT
        UPPER(TRIM("Code")) AS state,
        TRIM("State") AS state_name,
        TRIM("Administering Agency") AS lead_agency,
        TRY_CAST("Year 1 Allocation ($M)" AS DOUBLE) AS y1_alloc_m,
        TRY_CAST("Year 2 Allocation ($M)" AS DOUBLE) AS y2_alloc_m,
        TRY_CAST("Federal Obligated ($M)" AS DOUBLE) AS usa_oblig_m,
        TRY_CAST("Federal Outlaid ($M)" AS DOUBLE) AS usa_outlay_m,
        TRY_CAST("Share Outlaid (%)" AS DOUBLE) AS pct_outlaid,
        TRY_CAST("Tracked Rural Hospitals" AS INTEGER) AS total_hospitals,
        TRY_CAST("Independent Rural Hospitals" AS INTEGER) AS independent_hospitals,
        TRY_CAST("Hospitals with Verified Awards" AS INTEGER) AS awarded_hospitals_count,
        TRIM("Spend Window") AS spend_window,
        TRIM("Portal URL") AS portal_url
    FROM read_csv_auto('data/rhtp-50-state-summary.csv', ALL_VARCHAR = TRUE)
),
award_counts AS (
    SELECT state, COUNT(*) AS filed_subawards
    FROM rhtp_award_actions
    GROUP BY state
)
SELECT
    c.state,
    c.state_name,
    LOWER(REPLACE(c.state_name, ' ', '-')) AS slug,
    c.lead_agency,
    c.y1_alloc_m,
    c.y2_alloc_m,
    c.usa_oblig_m,
    c.usa_outlay_m,
    c.pct_outlaid,
    ROUND(100.0 - COALESCE(c.pct_outlaid, 0.0), 1) AS unspent_pct,
    COALESCE(a.filed_subawards, 0) AS filed_subawards,
    c.total_hospitals,
    c.independent_hospitals,
    c.awarded_hospitals_count,
    c.spend_window,
    c.portal_url
FROM state_csv c
LEFT JOIN award_counts a ON a.state = c.state;

CREATE OR REPLACE VIEW states_rhtp AS
SELECT * FROM rhtp_states;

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
    sig.effective_date AS as_of_date,
    lead_agency,
    sig.headline AS headline,
    sig.detail AS summary,
    sig.rule_id AS rule_id,
    sig.source_url AS source_url
FROM flat_signals;

COPY rural_hospitals TO 'warehouse/rural_hospitals.parquet' (FORMAT PARQUET);
COPY rhtp_award_actions TO 'warehouse/rhtp_award_actions.parquet' (FORMAT PARQUET);
COPY rhtp_states TO 'warehouse/rhtp_states.parquet' (FORMAT PARQUET);
COPY states_rhtp TO 'warehouse/states_rhtp.parquet' (FORMAT PARQUET);
COPY state_signals TO 'warehouse/state_signals.parquet' (FORMAT PARQUET);
