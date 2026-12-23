-- 11. Open and Upcoming 2027 Rural Healthcare Grant Deadlines (v2.1.0)
-- Works identically in SQLite 3 and DuckDB over the local warehouse.
-- Lists all verified upcoming 2027 State RHTP Year 2 RFAs and federal rural
-- healthcare NOFOs joined with state RHTP Year 2 allocation pools and outlay pace,
-- ordered chronologically with confirmed upcoming close dates first.

SELECT
    d.deadline_id,
    d.program_scope,
    d.agency_or_state,
    d.state_code,
    d.program_name,
    d.opportunity_number,
    d.close_date,
    d.window_label,
    d.status,
    d.eligible_org_types,
    d.estimated_funding_usd,
    s.y2_alloc_m AS state_rhtp_y2_alloc_m,
    s.unspent_pct AS state_rhtp_unspent_pct,
    d.source_url
FROM rural_grant_deadlines d
LEFT JOIN rhtp_states s
    ON d.state_code = s.state
WHERE d.close_date = '' OR d.close_date >= '2026-12-23'
ORDER BY
    CASE WHEN d.status = 'open_confirmed' THEN 0 WHEN d.close_date <> '' THEN 1 WHEN d.status = 'rolling_2027' THEN 2 ELSE 3 END ASC,
    CASE WHEN d.close_date <> '' THEN d.close_date ELSE '9999-12-31' END ASC,
    d.program_scope DESC,
    d.state_code ASC,
    d.deadline_id ASC;
