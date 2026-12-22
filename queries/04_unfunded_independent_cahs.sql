-- 04_unfunded_independent_cahs.sql
-- Independent Critical Access Hospitals with no public facility award located
-- through 2026-12-22, ranked by state Year 2 RHTP allocation and CMS HCRIS
-- financial stress indicators (days cash on hand, operating margin, contract labor).
-- Note: Unreported CMS filing fields remain NULL and are never coerced to zero.

SELECT
    h.state,
    s.y2_alloc_m AS state_y2_pool_m,
    s.unspent_pct AS state_unspent_pct,
    h.ccn,
    h.name AS hospital_name,
    h.city,
    h.county,
    h.beds,
    h.cms_fy,
    h.operating_margin_pct,
    h.days_cash,
    h.contract_labor_usd,
    h.hpsa_pc_score,
    h.award_status_label,
    h.profile_url
FROM rural_hospitals h
JOIN rhtp_states s
    ON s.state = h.state
WHERE h.is_independent = 1
  AND h.is_cah = 1
  AND h.has_facility_award = 0
ORDER BY
    s.y2_alloc_m DESC NULLS LAST,
    CASE WHEN h.days_cash IS NULL THEN 1 ELSE 0 END ASC,
    h.days_cash ASC,
    h.operating_margin_pct ASC NULLS LAST,
    h.name ASC;
