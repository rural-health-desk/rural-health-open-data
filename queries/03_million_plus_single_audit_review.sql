-- 03_million_plus_single_audit_review.sql
-- Rural hospitals with $1,000,000 or more in verified public facility awards
-- for CFO and CPA expenditure-period verification.
--
-- IMPORTANT COMPLIANCE NOTICE (2 CFR 200.501):
-- Single Audit applicability is an expenditure-based test ($1,000,000 in federal
-- awards expended during the hospital's fiscal year for fiscal years beginning
-- on or after October 1, 2024), NOT an award-announcement test. Multi-year
-- awards may spread expenditures across fiscal years. The pass-through agency
-- makes the case-by-case subrecipient vs. contractor determination under
-- 2 CFR 200.331, while hospital management and the hospital's external CPA
-- determine Single Audit applicability (2 CFR 200.501) and verify SEFA reporting.

SELECT
    h.state,
    h.ccn,
    h.name AS hospital_name,
    h.city,
    h.county,
    h.is_cah,
    h.is_independent,
    h.ownership,
    h.cms_fy,
    h.verified_facility_award_count,
    h.total_verified_facility_awards_usd,
    COALESCE(al.alias_action_count, 0) AS alias_entity_actions,
    s.spend_window AS state_spend_window,
    h.profile_url
FROM rural_hospitals h
LEFT JOIN rhtp_states s
    ON s.state = h.state
LEFT JOIN (
    SELECT
        ccn,
        SUM(CASE WHEN is_alias_entity = 1 THEN 1 ELSE 0 END) AS alias_action_count
    FROM rhtp_award_actions
    GROUP BY ccn
) al
    ON al.ccn = h.ccn
WHERE h.total_verified_facility_awards_usd IS NOT NULL
  AND h.total_verified_facility_awards_usd >= 1000000
ORDER BY h.total_verified_facility_awards_usd DESC, h.state ASC, h.name ASC;
