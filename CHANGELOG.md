# Changelog

All notable releases and schema updates for the Rural Health Open Data Toolkit
and public dataset bundle are documented in this file.

## [1.1.0] - Release `2026-12-22`

### Added
- **Native Apache Parquet and DuckDB Warehouse:** Built and verified ZSTD-compressed
  Apache Parquet tables (`warehouse/rural_hospitals.parquet`,
  `warehouse/rhtp_award_actions.parquet`, `warehouse/rhtp_states.parquet`,
  `warehouse/state_signals.parquet`) totaling ~203 KB, alongside full
  `warehouse/rural_health_desk.duckdb` and zero-dependency
  `warehouse/rural_health_desk.sqlite` builds and SHA-256 warehouse manifests.
- **Native DuckDB Receipt Replay Parity Tests:** Added automated `duckdb.connect()`
  tests in `tests/test_receipt_replay.py` that execute untouched live Worker
  `receipt.equivalent_sql` statements (`q=Bartlett`, `q=epic`, and
  `sort=subawards_desc`) directly against `data/*.csv` with zero SQL translation,
  plus Parquet schema and strict `NULL` preservation verification across all
  1,196 unmatched hospitals.
- **Live Public REST API and MCP v1.1 Packaging:** Added MCP Registry descriptor
  (`mcp/server.json`) documenting `rural-health-desk-open-data` v1.1.0,
  `/.well-known/mcp.json` discovery, all 7 read-only MCP tools (adding
  `check_procurement_rules` and `get_state_peer_benchmark`), 5 read-only MCP
  resources (adding `rhd://changelog`), and new REST endpoints
  (`/v1/procurement-check`, `/v1/states/{code}/benchmark`, `/v1/changelog`, and
  `/docs`).
- **Automated CI and Weekly Release Verification:** Added GitHub Actions workflow
  (`.github/workflows/verify-release.yml`) for Python 3.12 verification and
  `scripts/weekly_release_check.py` to verify manifest hashes and generate
  Markdown release diffs for weekly Friday refreshes.
- **Open-Source Governance Documentation:** Added `CONTRIBUTING.md` (documentary
  correction workflow for SORHs, hospital CFOs, and external CPAs) and
  `SECURITY.md` (public-records-only, zero-PHI, zero-PII disclosure policy).

### Changed
- **Updated `scripts/build_duckdb.sql` for Full Schema Parity:** Added `slug`
  and `ehr_vendor` directly from `data/rural-hospitals-benchmark.csv`, read
  `"Filed Subawards"` directly from `data/rhtp-50-state-summary.csv` (matching
  TX = 333 and AK = 239), added `rhtp_states_csv` and `release_meta`, and
  aligned all DuckDB columns 1-for-1 with SQLite.
- **Synced Canonical Snapshot Hash:** Verified Release `2026-12-22`
  `worker_snapshot_sha256`
  (`53c8f5a5f3d09a53d4ebb7cb59410c025982cca17ceefb8b833fff3aed4c4d78`) across
  `data/release-manifest.json`, `data/rhd-worker-snapshot.json`, `README.md`,
  `mcp/server.json`, and `tests/test_receipt_replay.py`.

## [1.0.0] - Release `2026-12-22` (Initial Audited Open Release)

### Added
- Initial zero-PII Rural Health Open Data release bundle covering 50 US states,
  1,839 rural hospitals (643 funded, 1,196 unmatched with strict SQL `NULL`
  totals), 1,229 verified public award actions (`1,229 / 1,229` direct source
  URLs, `0` Alaska Letters of Interest, `0` Oregon pending notices, and `0`
  unverified spend-by assumptions), and 204 state-level RHTP signals.
- Zero-dependency local SQLite warehouse builder (`scripts/build_warehouse.py`),
  manifest and hygiene verifier (`scripts/sync_release.py`), local query runner
  (`scripts/run_query.py`), 5 ready-to-run CFO/CPA/SORH/journalist SQL queries
  (`queries/`), drop-in MCP client configurations (`mcp/`), and automated pytest
  verification suite (`tests/test_receipt_replay.py`).
- MIT code license (`LICENSE`) and CC BY 4.0 curated data license
  (`DATA_LICENSE.md`).
