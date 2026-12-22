# Rural Health Open Data Toolkit

<a href="https://github.com/rural-health-desk/rural-health-open-data/actions/workflows/verify-release.yml"><img src="https://github.com/rural-health-desk/rural-health-open-data/actions/workflows/verify-release.yml/badge.svg" alt="Verify Open Data Release" /></a>

Native Apache Parquet tables, DuckDB and SQLite local warehouse builders,
cryptographically verified release files, and drop-in MCP v1.3 client
configurations for the **Rural Health Desk** public rural hospital and Rural
Health Transformation Program (RHTP) dataset.

Built for rural hospital CFOs, healthcare CPAs, State Offices of Rural Health
(SORHs), state hospital associations, researchers, and journalists who want
reproducible, cryptographically verified public numbers with zero login and
zero vendor lock-in.

## Dataset Coverage (Release `2026-12-22`, API/MCP v1.3.0)

- **50 US states** (`data/rhtp-50-state-summary.csv`,
  `warehouse/rhtp_states.parquet`): Year 1 and Year 2 RHTP allocations ($20.0B
  obligated), USAspending federal outlays, unspent share, filed subawards
  (`TX: 333`, `AK: 239`), funded hospital counts across 35 states (including
  Wave-2 Georgia GREAT Health Year 1 Annual Report `GA: 51`, `WI: 21`,
  `WY: 17`, and `MO: 13`), lead agencies, portals, and spend windows.
- **1,839 rural hospitals** (`data/rural-hospitals-benchmark.csv`,
  `warehouse/rural_hospitals.parquet`): CMS HCRIS Form 2552-10 fiscal-year
  metrics (operating margin, days cash, net patient revenue, contract labor),
  EHR vendor, URL slug, HRSA HPSA/MUA designations, Critical Access Hospital
  and independence flags, and verified public facility award totals across 683
  funded hospitals ($1,146,843,187 total verified facility awards, 368 at
  $1M+, 427 independent funded; all 1,156 unmatched hospitals preserve strict
  blank / SQL `NULL` for `total_verified_facility_awards_usd`, never `0`).
- **1,277 verified public award actions** (`data/rhtp-award-actions.csv`,
  `warehouse/rhtp_award_actions.parquet`): 100% source-URL verified facility
  and system awards (`1,277 / 1,277` direct source URLs, `0` Alaska Letters of
  Interest, `0` Oregon pending notices, `0` Michigan CMS-review-contingent
  entries, and `0` unverified spend-by assumptions), including 790 legal-entity
  alias matches across 424 hospitals (county hospital districts, health service
  districts, and hospital foundations).
- **204 state-level RHTP signals** (`data/state-signals.json`,
  `warehouse/state_signals.parquet`): State funding windows, outlay pace
  indicators, statutory cap summaries, and cohort sizing.
- **Worker API snapshot and immutable manifest** (`data/rhd-worker-snapshot.json`,
  `data/release-manifest.json`): Exact byte counts and SHA-256 digests for every
  file in the release (`worker_snapshot_sha256`:
  `cfd93ef705fb5faa1e206f79f9a38f77feca029cc3be41ce936a029c10d227ba`).

## Apache Parquet and DuckDB Quickstart

Four ZSTD-compressed Apache Parquet tables (~207 KB total) are shipped directly
in `warehouse/` for instant columnar queries in DuckDB, PyArrow, Polars, or
Pandas without a build step:

| Parquet Table | Rows | Columns | Size |
| :--- | ---: | ---: | ---: |
| `warehouse/rural_hospitals.parquet` | 1,839 | 30 | ~128 KB |
| `warehouse/rhtp_award_actions.parquet` | 1,277 | 20 | ~60 KB |
| `warehouse/rhtp_states.parquet` | 50 | 17 | ~7 KB |
| `warehouse/state_signals.parquet` | 204 | 10 | ~12 KB |

### Query Directly with DuckDB (Python or CLI)

```bash
pip install -r requirements.txt
```

```python
import duckdb

con = duckdb.connect()
print(
    con.execute(
        """
        SELECT state, COUNT(*) AS hospitals,
               SUM(CASE WHEN total_verified_facility_awards_usd IS NOT NULL THEN 1 ELSE 0 END) AS funded
        FROM read_parquet('warehouse/rural_hospitals.parquet')
        GROUP BY state
        ORDER BY funded DESC, state ASC
        LIMIT 10
        """
    ).fetchall()
)
```

Or rebuild the complete local SQLite, DuckDB, and Parquet warehouse from the
verified source files in `data/`:

```bash
# 1. Verify SHA-256 hashes and zero-PII hygiene of data/
python scripts/sync_release.py --verify-only

# 2. Build warehouse/rural_health_desk.sqlite, rural_health_desk.duckdb, 4 .parquet files, and warehouse/manifest.json
python scripts/build_warehouse.py

# 3. Run any ready-made CFO, CPA, SORH, or journalist SQL query (zero third-party deps via SQLite)
python scripts/run_query.py queries/01_state_rhtp_pools.sql
```

You can also execute `scripts/build_duckdb.sql` directly with the DuckDB CLI:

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

## Public Read-Only REST API and MCP v1.3.0 Server

Every response from the live public API includes a `receipt` object with
`release_id`, `dataset_sha256`, `query_id`, `params`, `row_count`, and
`equivalent_sql` so any chart, table, or newsroom fact check can be replayed
natively in DuckDB against the immutable CSVs in `data/`.

- **Open Data Portal:** `https://ruralhealthdesk.com/open-data/`
- **Budget Shift Calculator (Tool #4):** `https://ruralhealthdesk.com/tools/budget-shift-calculator/`
- **REST API Base URL:** `https://rhd-open-data.jbrilliant97.workers.dev`
- **API Docs Redirect:** `https://rhd-open-data.jbrilliant97.workers.dev/docs`
- **OpenAPI Spec:** `https://rhd-open-data.jbrilliant97.workers.dev/v1/openapi.json`
- **MCP Discovery Card:** `https://rhd-open-data.jbrilliant97.workers.dev/.well-known/mcp.json`
- **Read-Only MCP Endpoint (Streamable HTTP, zero API key):**
  `https://rhd-open-data.jbrilliant97.workers.dev/mcp`

### Key REST Endpoints (v1.3.0)

- `GET /v1/health`, `GET /v1/summary`, `GET /v1/changelog`, `GET /v1/corrections`
- `GET /v1/states`, `GET /v1/states/{code}`, `GET /v1/states/{code}/benchmark`
- `GET /v1/hospitals`, `GET /v1/hospitals/{id}`, `GET /v1/compare?ccns=061313,171362`
- `GET /v1/procurement-check?amount_usd=75000&state=KS&purchase_type=clinical_equipment`
- `GET /v1/eligibility-check?state=KS&is_cah=true&is_independent=true`
- `GET /v1/national-benchmarks?cah_only=true&independent_only=true`
- `GET /v1/budget-shift-check` (2 CFR 200.308(i) 10% cumulative budget-shift evaluator)
- `GET /v1/signals`

### MCP v1.3.0 Read-Only Tools (10 Tools, Zero Auth)

| Tool | Read-Only | Purpose |
| :--- | :---: | :--- |
| `get_hospital` | Yes | Complete public dossier for one rural hospital by 6-character CCN or URL slug, including CMS HCRIS metrics, HRSA scores, verified awards, and eligible grant tracks. |
| `search_hospitals` | Yes | Filter and search rural hospitals by state, independence, CAH status, award status, financial thresholds, or text query across name, city, county, CCN, slug, and EHR vendor. |
| `get_state_rhtp` | Yes | State RHTP Year 1 and Year 2 allocations, USAspending obligations and outlays, administering agency portal, barred uses, peer award sizing, and top verified hospital awards. |
| `compare_hospitals` | Yes | Side-by-side comparison of 2 to 4 distinct rural hospitals across CMS HCRIS metrics, HRSA shortage indicators, and verified public awards with explicit missing-value labels. |
| `list_state_signals` | Yes | Strictly state-level RHTP updates, outlay pace indicators, solicitation exclusions, and cohort benchmarks. |
| `check_procurement_rules` | Yes | Evaluate a rural hospital grant purchase against 2 CFR Part 200 thresholds and controls, the P.L. 119-21 Section 71401 10% state administrative limit, CMS RHTP Program Guidance budget-period caps and prohibitions, state exclusions, and a 6-folder Single Audit structure. |
| `get_state_peer_benchmark` | Yes | State cohort peer benchmarks (funded/unmatched counts, award min/median/max, median CMS operating margin, days cash, contract labor, top 5 awards) with replayable DuckDB CSV SQL. |
| `check_grant_eligibility` | Yes | Evaluate rural hospital grant track eligibility across CMS RHTP, HRSA Flex / SHIP, HRSA Rural Health Network / RCORP, and USDA Rural Development Community Facilities with statutory cap flags and top 5 in-state peer winners. |
| `get_national_benchmarks` | Yes | National 50-state rural hospital cohort benchmarks with optional CAH and independent filters (counts, funded states, award min/p25/median/p75/max/total, CMS HCRIS medians) with replayable DuckDB CSV SQL. |
| `check_budget_shift` | Yes | Evaluate cumulative direct-cost budget transfers on an executed award using integer-cent arithmetic against 2 CFR 200.308(i) (10.00% above $350,000 SAT) and stricter state limits, plus line-item screening for MPT, SAM.gov exclusions, equipment tagging, state food rules, and barred Category J keywords. |

Read-only MCP resources: `rhd://summary`, `rhd://states`,
`rhd://statutory-rules`, `rhd://corrections`, and `rhd://changelog`.

### Drop-In MCP Client Configurations (`mcp/`)

- **MCP Registry Descriptor:** `mcp/server.json`
- **Claude Desktop:** `mcp/claude-desktop.json`
- **Cursor:** `mcp/cursor-mcp.json`
- **Claude Code CLI:** `bash mcp/claude-code.sh`

### Replaying an Untouched API Receipt Natively in DuckDB

Run any `receipt.equivalent_sql` returned by the live Worker directly inside
`data/` with zero SQL translation:

```bash
cd data
python -c "
import duckdb
sql = '''SELECT \"Code\", \"State\", \"Filed Subawards\" FROM read_csv_auto('rhtp-50-state-summary.csv') ORDER BY \"Filed Subawards\" DESC, \"Code\" ASC LIMIT 5'''
print(duckdb.connect().execute(sql).fetchall())
"
```

Or replay via the zero-dependency SQLite runner from the repository root:

```bash
python scripts/run_query.py queries/05_replay_api_receipt.sql
```

## CI, Weekly Release Diffs, and Test Suite

GitHub Actions (`.github/workflows/verify-release.yml`) runs on every push and
pull request to `main` using Python 3.12 with pinned dependencies
(`requirements.txt`) and byte-exact `.gitattributes` preservation for `data/`
and `warehouse/*.parquet`:

```bash
python scripts/sync_release.py --verify-only
python scripts/build_warehouse.py --out-dir /tmp/ci-warehouse
python scripts/weekly_release_check.py --current data/release-manifest.json
pytest -v
```

For weekly Friday data refreshes, compare a newly synced release against the
prior baseline commit or manifest and emit a Markdown diff report:

```bash
python scripts/weekly_release_check.py --previous-git-ref HEAD~1
```

## Contributing, Security, and Licensing

- **Documentary Corrections and Contributions:** See [CONTRIBUTING.md](CONTRIBUTING.md).
- **Security and Zero-PII / Zero-PHI Policy:** See [SECURITY.md](SECURITY.md).
- **Release History:** See [CHANGELOG.md](CHANGELOG.md).
- **Code, scripts, SQL queries, and configs:** MIT License ([LICENSE](LICENSE)).
- **Curated Rural Health Desk datasets (`data/` and `warehouse/*.parquet`):**
  CC BY 4.0 ([DATA_LICENSE.md](DATA_LICENSE.md)). Upstream CMS, HRSA, and
  USAspending federal files are U.S. public domain.
- **Scope notice:** Informational public-record synthesis only. Rural Health
  Desk is not a CPA firm or law firm. The pass-through agency makes the
  case-by-case subrecipient versus contractor determination (`2 CFR 200.331`),
  while hospital management and the hospital's external CPA determine Single
  Audit applicability (`2 CFR 200.501`) and verify SEFA reporting.
