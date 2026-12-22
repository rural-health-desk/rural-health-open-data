# Rural Health Open Data Toolkit

Local SQLite and DuckDB analytics toolkit, verified release files, and drop-in
MCP client configurations for the **Rural Health Desk** public rural hospital
and Rural Health Transformation Program (RHTP) dataset.

Built for rural hospital CFOs, healthcare CPAs, State Offices of Rural Health
(SORHs), state hospital associations, and journalists who want reproducible,
cryptographically verified public numbers with zero login and zero vendor lock-in.

## Dataset Coverage (Release `2026-12-22`)

- **50 US states** (`data/rhtp-50-state-summary.csv`): Year 1 and Year 2 RHTP
  allocations ($20.0B obligated), USAspending federal outlays, unspent share,
  lead agencies, portals, and spend windows.
- **1,839 rural hospitals** (`data/rural-hospitals-benchmark.csv`): CMS HCRIS
  Form 2552-10 fiscal-year metrics (operating margin, days cash, net patient
  revenue, contract labor), HRSA HPSA/MUA designations, Critical Access Hospital
  and independence flags, and verified public facility award totals across 643
  funded hospitals (unmatched hospitals leave `total_verified_facility_awards_usd`
  blank / `NULL`, never zero).
- **1,229 verified public award actions** (`data/rhtp-award-actions.csv`):
  100% source-URL verified facility and system awards (`1,229 / 1,229` direct
  source URLs, `0` Alaska Letters of Interest, `0` Oregon pending notices, and
  `0` unverified spend-by assumptions), including 740 legal-entity alias matches
  across 388 hospitals (county hospital districts, health service districts, and
  hospital foundations).
- **204 state-level RHTP signals** (`data/state-signals.json`): State funding
  windows, outlay pace indicators, statutory cap summaries, and cohort sizing.
- **Worker API snapshot and immutable manifest** (`data/rhd-worker-snapshot.json`,
  `data/release-manifest.json`): Exact byte counts and SHA-256 digests for every
  file in the release (`worker_snapshot_sha256`:
  `5e9027f045e97ab22615e6530505ec236132e2341de4c2d5362774a8c94232bc`).

## Quickstart (3 Commands)

Requires Python 3.10 or newer. Zero third-party Python packages are required to
verify the release and query the local SQLite warehouse. If `duckdb` or
`pyarrow` is installed, the build script also generates Parquet files and a
local DuckDB database automatically.

```bash
# 1. Verify SHA-256 hashes and zero-PII hygiene of the release files in data/
python scripts/sync_release.py --verify-only

# 2. Build the local warehouse (SQLite always; Parquet + DuckDB if installed)
python scripts/build_warehouse.py

# 3. Run any ready-made CFO, CPA, SORH, or journalist SQL query
python scripts/run_query.py queries/01_state_rhtp_pools.sql
```

If you have the DuckDB CLI installed, you can also build the DuckDB database
and Parquet tables directly from the verified CSV and JSON files:

```bash
duckdb warehouse/rural_health_desk.duckdb < scripts/build_duckdb.sql
```

## Ready-to-Run SQL Queries (`queries/`)

| Query | Audience | What It Answers |
| :--- | :--- | :--- |
| `queries/01_state_rhtp_pools.sql` | SORHs, Journalists | 50-state Year 1 and Year 2 RHTP allocations, federal outlays, and unspent percentages. |
| `queries/02_legal_entity_alias_awards.sql` | CPAs, Analysts | Governing-district and foundation awards matched to rural hospitals (`is_alias_entity = 1`). |
| `queries/03_million_plus_single_audit_review.sql` | Hospital CFOs, CPAs | Hospitals with $1,000,000+ in verified public facility awards for expenditure-period review under 2 CFR 200.501. |
| `queries/04_unfunded_independent_cahs.sql` | SORHs, Hospital Leaders | Independent Critical Access Hospitals with no public award located through 2026-12-22, ranked by state Year 2 pool and CMS financial indicators. |
| `queries/05_replay_api_receipt.sql` | Engineers, Journalists | Template for replaying any `receipt.equivalent_sql` returned by the live public REST or MCP API. |

## Public Read-Only REST API and MCP Server

Every response from the live public API includes a `receipt` object with
`release_id`, `dataset_sha256`, `query_id`, `params`, `row_count`, and
`equivalent_sql` so any chart, table, or newsroom fact check can be replayed
locally against the immutable files in this repository.

- **Open Data Portal:** `https://ruralhealthdesk.com/open-data/`
- **REST API Base URL:** `https://rhd-open-data.jbrilliant97.workers.dev`
- **OpenAPI Spec:** `https://rhd-open-data.jbrilliant97.workers.dev/v1/openapi.json`
- **Read-Only MCP Endpoint (Streamable HTTP, zero API key):**
  `https://rhd-open-data.jbrilliant97.workers.dev/mcp`

### Replaying an API Receipt Locally

```bash
# Fetch a live query and inspect receipt.equivalent_sql
curl -s "https://rhd-open-data.jbrilliant97.workers.dev/v1/hospitals?state=KS&independent=true&limit=25"

# Replay against the shipped rural_hospitals schema (NULL preserved for unmatched rows)
python scripts/run_query.py queries/05_replay_api_receipt.sql

# Or replay receipt.equivalent_sql directly from any API response
python scripts/run_query.py --replay-sql "SELECT ccn, slug, name, city, state, is_cah, is_independent, beds, cms_fy, operating_margin_pct, days_cash, contract_labor_usd, hpsa_pc_score, total_verified_facility_awards_usd FROM rural_hospitals WHERE state = 'KS' AND is_independent = 1 ORDER BY total_verified_facility_awards_usd DESC NULLS LAST, name ASC LIMIT 25 OFFSET 0"
```

### Drop-In MCP Client Configurations (`mcp/`)

- **Claude Desktop:** `mcp/claude-desktop.json`
- **Cursor:** `mcp/cursor-mcp.json`
- **Claude Code CLI:** `bash mcp/claude-code.sh`

Available read-only MCP tools: `get_hospital`, `search_hospitals`,
`get_state_rhtp`, `compare_hospitals`, and `list_state_signals`.

## Verification and Test Suite

```bash
pytest -v
```

The automated test suite verifies SHA-256 parity against
`data/release-manifest.json`, builds the local warehouse, executes all five
queries in `queries/`, verifies zero PII and hygiene constraints across the
repository, and checks 100% receipt replay parity.

## Licensing and Scope Notice

- **Code, scripts, SQL queries, and configs:** MIT License (`LICENSE`).
- **Curated Rural Health Desk datasets (`data/`):** CC BY 4.0 (`DATA_LICENSE.md`).
  Upstream CMS, HRSA, and USAspending federal files are U.S. public domain.
- **Scope notice:** Informational public-record synthesis only. Rural Health
  Desk is not a CPA firm or law firm. The pass-through agency makes the
  case-by-case subrecipient versus contractor determination (`2 CFR 200.331`),
  while hospital management and the hospital's external CPA determine Single
  Audit applicability (`2 CFR 200.501`) and verify SEFA reporting.
