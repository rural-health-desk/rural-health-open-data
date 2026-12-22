-- 07_year2_rfa_urgent_targets.sql
-- Unfunded independent Critical Access Hospitals in key early-2027 RHTP Year 2
-- RFA states (MO, WY, MS, CO, KS), ranked by state Year 2 pool, primary care
-- shortage score, and CMS operating margin to support grant readiness review.
--
-- Missing-value convention: Unmatched hospital award totals remain SQL NULL,
-- never coerced to 0. Zero invented win probabilities.

SELECT
    h.state,
    h.ccn,
    h.name AS hospital_name,
    h.city,
    h.county,
    h.beds,
    h.cms_fy,
    h.operating_margin_pct,
    h.days_cash,
    h.hpsa_pc_score,
    h.ehr_vendor,
    s.y2_alloc_m AS state_y2_pool_m,
    s.unspent_pct AS state_unspent_pct,
    s.portal_url AS state_rhtp_portal,
    h.profile_url
FROM rural_hospitals h
JOIN rhtp_states s
    ON s.state = h.state
WHERE h.state IN ('MO', 'WY', 'MS', 'CO', 'KS')
  AND h.is_independent = 1
  AND h.is_cah = 1
  AND h.has_facility_award = 0
ORDER BY s.y2_alloc_m DESC NULLS LAST,
         h.hpsa_pc_score DESC NULLS LAST,
         h.operating_margin_pct ASC NULLS LAST,
         h.name ASC;
