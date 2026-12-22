-- 05_replay_api_receipt.sql
-- Exact template for replaying public API responses locally against the shipped
-- rural-hospitals-benchmark.csv / SQLite rural_hospitals schema.
--
-- Live Public API and MCP Server:
--   https://rhd-open-data.jbrilliant97.workers.dev
--
-- Missing-value convention:
--   Unmatched hospitals (verified_facility_award_count = 0) store NULL (blank in
--   rural-hospitals-benchmark.csv) for total_verified_facility_awards_usd rather
--   than 0, so ORDER BY uses DESC NULLS LAST to preserve exact API sort parity.
--
-- How to verify any API response locally:
--   1. Call any endpoint, for example:
--      GET https://rhd-open-data.jbrilliant97.workers.dev/v1/hospitals?state=KS&independent=true&sort=award_desc&limit=25
--   2. Confirm receipt.release_id ("2026-12-22") and receipt.dataset_sha256
--      match data/release-manifest.json worker_snapshot_sha256.
--   3. Run this query via scripts/run_query.py queries/05_replay_api_receipt.sql
--      or pass receipt.equivalent_sql directly to scripts/run_query.py --replay-sql "...".

SELECT
    ccn,
    slug,
    name,
    city,
    county,
    state,
    hospital_type,
    is_cah,
    is_independent,
    ownership,
    beds,
    cms_fy,
    operating_margin_pct,
    days_cash,
    contract_labor_usd,
    hpsa_pc_score,
    award_status_label,
    verified_facility_award_count,
    total_verified_facility_awards_usd,
    profile_url
FROM rural_hospitals
WHERE state = 'KS'
  AND is_independent = 1
ORDER BY total_verified_facility_awards_usd DESC NULLS LAST, name ASC
LIMIT 25 OFFSET 0;
