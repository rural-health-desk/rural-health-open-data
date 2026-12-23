-- Cross-universe $1,000,000+ Single Audit (2 CFR 200.501) threshold exposure by state and safety-net class
-- Note: Single Audit applicability depends on actual aggregate federal expenditures in a single fiscal year.
SELECT
    state,
    COUNT(*) AS total_1m_plus_orgs,
    SUM(CASE WHEN org_type = 'rural_hospital' THEN 1 ELSE 0 END) AS rural_hospitals_1m,
    SUM(CASE WHEN org_type = 'fqhc' THEN 1 ELSE 0 END) AS fqhcs_1m,
    SUM(CASE WHEN org_type = 'rhc' THEN 1 ELSE 0 END) AS rhcs_1m,
    SUM(CASE WHEN org_type IN ('behavioral_health_cmhc', 'county_public_health', 'rural_ems_fire_medical', 'tribal_ihs_health') THEN 1 ELSE 0 END) AS community_safety_net_1m,
    ROUND(SUM(total_disclosed_award_usd) / 1000000.0, 2) AS total_disclosed_usd_m
FROM rural_safety_net_universe
WHERE single_audit_1m_flag = 1
GROUP BY state
ORDER BY total_1m_plus_orgs DESC, total_disclosed_usd_m DESC, state ASC;
