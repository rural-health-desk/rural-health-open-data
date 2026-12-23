-- Unified 50-state rural healthcare safety-net ecosystem summary
-- Combines RHTP state allocations with Rural Hospitals, FQHCs, RHCs, and Community Safety-Net Grantees.
SELECT
    s.state,
    s.state_name,
    s.y2_alloc_m,
    s.total_hospitals,
    COALESCE(f.fqhc_orgs, 0) AS fqhc_orgs,
    COALESCE(f.fqhc_sites, 0) AS fqhc_sites,
    COALESCE(r.rhc_orgs, 0) AS rhc_orgs,
    COALESCE(r.rhc_clinics, 0) AS rhc_clinics,
    COALESCE(sn.community_safety_net_orgs, 0) AS community_safety_net_orgs,
    (s.total_hospitals + COALESCE(f.fqhc_orgs, 0) + COALESCE(r.rhc_orgs, 0) + COALESCE(sn.community_safety_net_orgs, 0)) AS total_safety_net_orgs
FROM rhtp_states s
LEFT JOIN (
    SELECT state, COUNT(*) AS fqhc_orgs, SUM(site_count) AS fqhc_sites
    FROM rural_fqhcs
    GROUP BY state
) f ON f.state = s.state
LEFT JOIN (
    SELECT state, COUNT(*) AS rhc_orgs, SUM(clinic_count) AS rhc_clinics
    FROM rural_rhcs
    GROUP BY state
) r ON r.state = s.state
LEFT JOIN (
    SELECT state, COUNT(*) AS community_safety_net_orgs
    FROM rural_safety_net_orgs
    GROUP BY state
) sn ON sn.state = s.state
ORDER BY total_safety_net_orgs DESC, s.state ASC;
