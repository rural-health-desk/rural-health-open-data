-- 06_cpa_single_audit_watch.sql
-- Rural hospitals with $1,000,000 or more in verified public facility awards
-- paired with legal-entity alias counts and state outlay context for external
-- CPA engagement planning under 2 CFR 200.501.
--
-- Scope notice: Operational reference only, not a CPA audit opinion or legal
-- advice. Single Audit applicability turns on aggregate federal expenditures
-- incurred during a hospital fiscal year, not multi-year award totals.

SELECT
    h.state,
    h.ccn,
    h.name AS hospital_name,
    h.ownership,
    h.is_cah,
    h.is_independent,
    h.cms_fy,
    h.verified_facility_award_count,
    h.total_verified_facility_awards_usd,
    COALESCE(al.alias_actions, 0) AS alias_entity_actions,
    COALESCE(al.system_actions, 0) AS system_award_actions,
    s.lead_agency,
    s.pct_outlaid AS state_pct_outlaid,
    s.spend_window AS state_spend_window
FROM rural_hospitals h
LEFT JOIN rhtp_states s
    ON s.state = h.state
LEFT JOIN (
    SELECT
        ccn,
        SUM(CASE WHEN is_alias_entity = 1 THEN 1 ELSE 0 END) AS alias_actions,
        SUM(CASE WHEN is_system_award = 1 THEN 1 ELSE 0 END) AS system_actions
    FROM rhtp_award_actions
    GROUP BY ccn
) al
    ON al.ccn = h.ccn
WHERE h.total_verified_facility_awards_usd IS NOT NULL
  AND h.total_verified_facility_awards_usd >= 1000000
ORDER BY h.state ASC, h.total_verified_facility_awards_usd DESC, h.name ASC;
