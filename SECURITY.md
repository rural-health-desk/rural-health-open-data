# Security and Data Privacy Policy

## Public-Records-Only Guarantee

This repository distributes strictly institutional public records compiled from
CMS Medicare Cost Reports (HCRIS Form 2552-10), HRSA Data Warehouse shortage
designations, USAspending.gov obligation and subaward filings, and official
state RHTP agency notices.

This repository and the companion read-only API contain:

- **Zero Protected Health Information (PHI):** No patient-level, claims-level,
  or clinical encounter data.
- **Zero Executive or Personal PII:** No hospital executive names, staff email
  addresses, personal phone numbers, or residential addresses.
- **Zero Credentials or Secrets:** No `.env` files, API keys, authentication
  tokens, or write endpoints.

Automated tests in `scripts/sync_release.py` and `tests/test_receipt_replay.py`
enforce zero email addresses, zero disallowed PII columns, and cryptographic
SHA-256 parity on every release and CI run.

## Read-Only API and MCP Server Posture

The public REST API and Streamable HTTP MCP server
(`https://rhd-open-data.jbrilliant97.workers.dev`) operate in strictly
read-only mode with zero authentication required, bounded request sizes,
immutable embedded release snapshots, and zero client IP or user-agent logging.

## Reporting a Security or Privacy Concern

If you believe this repository or the public API inadvertently exposes personal
contact information, protected health data, credentials, or a software
vulnerability:

1. **Private Report (Preferred):** Use GitHub Security Advisories via the
   **Security** tab (**Report a vulnerability**) on this repository so the issue
   can be reviewed and remediated before public disclosure.
2. **Portal Contact:** You may also submit a privacy or security notice through
   the Rural Health Desk Open Data Portal at
   `https://ruralhealthdesk.com/open-data/`.

Please include the affected file path, record identifier (CCN or `award_id`),
or API endpoint along with a concise description of the concern.

## Response Commitments

- **Acknowledgment:** Within 2 business days of receipt.
- **Remediation:** Confirmed PII exposure or high-severity security issues are
  remediated promptly, followed by an updated verified release manifest and a
  transparent entry in the public correction register when published data is
  affected.
- **No Sensitive Data in Public Issues:** Please do not paste personal contact
  details, credentials, or sensitive records into public GitHub issues.
