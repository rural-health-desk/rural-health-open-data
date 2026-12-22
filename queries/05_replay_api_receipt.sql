-- 05_replay_api_receipt.sql
-- Exact template for replaying any receipt.equivalent_sql returned by the live
-- Rural Health Desk Open Data REST API or MCP server:
--   https://rhd-open-data.jbrilliant97.workers.dev
--
-- How to verify any API response locally:
--   1. Call any endpoint, for example:
--      GET https://rhd-open-data.jbrilliant97.workers.dev/v1/hospitals?state=KS&independent=true&sort=award_desc&limit=25
--   2. Confirm receipt.release_id matches data/release-manifest.json ("2026-12-22").
--   3. Paste receipt.equivalent_sql into scripts/run_query.py --replay-sql "..."
--      or run it directly in DuckDB against warehouse/*.parquet.
--
-- Example replay matching:
--   GET /v1/hospitals?state=KS&independent=true&sort=award_desc&limit=25&offset=0

SELECT
    ccn,
    slug,
    name,
    city,
    state,
    is_cah,
    is_independent,
    beds,
    fy_short,
    operating_margin_pct,
    days_cash,
    contract_labor_usd,
    hpsa_pc_score,
    total_verified_awards_usd
FROM 'rural_hospitals.parquet'
WHERE state = 'KS'
  AND is_independent = TRUE
ORDER BY total_verified_awards_usd DESC, name ASC
LIMIT 25 OFFSET 0;
