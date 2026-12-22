-- 08_state_peer_benchmarks.sql
-- 50-state rural hospital peer cohort summary combining tracked hospital
-- counts, funded vs. unmatched counts, verified facility award ranges,
-- average CMS operating margin and days cash across reporting hospitals,
-- and state-level RHTP allocations and USAspending outlay pace.
-- Compatible with both SQLite 3 and DuckDB.

SELECT
    s.state,
    s.state_name,
    s.y1_alloc_m,
    s.y2_alloc_m,
    s.pct_outlaid,
    s.unspent_pct,
    COUNT(h.ccn) AS tracked_hospitals,
    SUM(CASE WHEN h.is_independent = 1 THEN 1 ELSE 0 END) AS independent_hospitals,
    SUM(CASE WHEN h.is_cah = 1 THEN 1 ELSE 0 END) AS cah_hospitals,
    SUM(CASE WHEN h.has_facility_award = 1 THEN 1 ELSE 0 END) AS funded_hospitals,
    SUM(CASE WHEN h.has_facility_award = 0 THEN 1 ELSE 0 END) AS unmatched_hospitals,
    MIN(CASE WHEN h.has_facility_award = 1 THEN h.total_verified_facility_awards_usd END) AS min_facility_award_usd,
    MAX(CASE WHEN h.has_facility_award = 1 THEN h.total_verified_facility_awards_usd END) AS max_facility_award_usd,
    ROUND(AVG(h.operating_margin_pct), 1) AS avg_operating_margin_pct,
    ROUND(AVG(h.days_cash), 1) AS avg_days_cash,
    ROUND(AVG(h.contract_labor_usd), 0) AS avg_contract_labor_usd
FROM rhtp_states s
LEFT JOIN rural_hospitals h
    ON h.state = s.state
GROUP BY
    s.state,
    s.state_name,
    s.y1_alloc_m,
    s.y2_alloc_m,
    s.pct_outlaid,
    s.unspent_pct
ORDER BY funded_hospitals DESC, s.y2_alloc_m DESC NULLS LAST, s.state ASC;
