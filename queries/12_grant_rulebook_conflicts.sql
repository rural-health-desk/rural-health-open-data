-- Plain-English Rural Healthcare Grant & Compliance Rulebook: Active Policy Conflicts & Recent 2024-2026 Changes
SELECT
    rule_id,
    domain,
    state,
    title,
    authority_citation,
    effective_date,
    conflict_layer_a,
    conflict_layer_b,
    controlling_resolution,
    pbc_codes
FROM rural_grant_rulebook
WHERE has_policy_conflict = 1 OR has_recent_change = 1
ORDER BY scope_kind ASC, domain ASC, rule_id ASC;
