-- 01_state_rhtp_pools.sql
-- 50-state RHTP Year 1 and Year 2 allocations, federal outlays, and unspent percentages.
-- Sources: CMS RHTP state notices and USAspending.gov (Release 2026-12-22).
-- Note: Federal outlay records lag state reimbursement and drawdown schedules.

SELECT
    state,
    state_name,
    lead_agency,
    y1_alloc_m,
    y2_alloc_m,
    ROUND(COALESCE(y1_alloc_m, 0) + COALESCE(y2_alloc_m, 0), 1) AS y1_y2_combined_m,
    usa_oblig_m,
    usa_outlay_m,
    pct_outlaid,
    unspent_pct,
    total_hospitals,
    independent_hospitals,
    awarded_hospitals_count,
    spend_window,
    portal_url
FROM rhtp_states
ORDER BY y2_alloc_m DESC NULLS LAST, state ASC;
