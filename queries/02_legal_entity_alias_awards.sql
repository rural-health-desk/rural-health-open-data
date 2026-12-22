-- 02_legal_entity_alias_awards.sql
-- Governing-district, county, and hospital foundation awards matched to rural hospitals
-- where the legal awardee name differs from the hospital trade name (is_alias_entity = 1).
-- Useful for SEFA reconciliation, UEI verification, and pass-through entity tracking.

SELECT
    a.state,
    a.ccn,
    a.hospital_name,
    a.named_recipient AS legal_entity_recipient,
    a.is_independent,
    a.program_label,
    a.record_type,
    a.amount_usd,
    a.award_date,
    a.spend_by,
    a.match_basis,
    a.source_label,
    a.source_url
FROM rhtp_award_actions a
WHERE a.is_alias_entity = 1
ORDER BY a.amount_usd DESC, a.state ASC, a.hospital_name ASC;
