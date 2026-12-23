"""Verification tests for v1.4.0 AI client configs, SQL queries, examples, and docs."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import duckdb
import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
MCP_DIR = REPO_ROOT / "mcp"
QUERIES_DIR = REPO_ROOT / "queries"
EXAMPLES_DIR = REPO_ROOT / "examples"
WAREHOUSE_DIR = REPO_ROOT / "warehouse"
SCRIPTS_DIR = REPO_ROOT / "scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from run_query import execute_local_sql

CANONICAL_MCP_URL = "https://rhd-open-data.jbrilliant97.workers.dev/mcp"
EXPECTED_SHA = "4f5a72750cf749f47333bc49bae0b91f43b64a4bb79dfc48c562307204be3738"


def test_all_ai_client_configs_and_chatgpt_openapi() -> None:
    expected_json_files = [
        "claude-desktop.json",
        "cursor-mcp.json",
        "vscode-mcp.json",
        "windsurf-mcp.json",
        "antigravity-mcp.json",
    ]
    for fname in expected_json_files:
        p = MCP_DIR / fname
        assert p.is_file(), f"Missing {fname}"
        raw = p.read_text(encoding="utf-8")
        obj = json.loads(raw)
        assert CANONICAL_MCP_URL in json.dumps(obj), f"{fname} missing canonical MCP URL"

    sh_path = MCP_DIR / "claude-code.sh"
    assert sh_path.is_file()
    assert CANONICAL_MCP_URL in sh_path.read_text(encoding="utf-8")

    oa_path = MCP_DIR / "openapi-chatgpt.json"
    assert oa_path.is_file()
    oa = json.loads(oa_path.read_text(encoding="utf-8"))
    assert oa["openapi"] == "3.1.0"
    assert oa["info"]["version"] == "1.8.0"
    assert oa["servers"][0]["url"] == "https://rhd-open-data.jbrilliant97.workers.dev"
    for route in (
        "/v1/health",
        "/v1/hospitals/{id}/quality-capital",
        "/v1/hospitals/{id}/service-lines",
        "/v1/multi-grant-match",
        "/v1/compare",
        "/v1/grant-deadlines",
        "/v1/compliance/pbc-crosswalk",
        "/v1/compliance/pbc-readiness",
        "/v1/admin-cap-check",
        "/v1/budget-shift-check",
        "/v1/eligibility-check",
        "/v1/procurement-check",
        "/v1/supplements",
        "/openapi.json",
        "/docs",
        "/.well-known/mcp.json",
        "/mcp",
    ):
        assert route in oa["paths"], f"openapi-chatgpt.json missing {route}"

    server = json.loads((MCP_DIR / "server.json").read_text(encoding="utf-8"))
    meta = server["_meta"]["com.ruralhealthdesk/open-data"]
    assert server["version"] == "1.7.0"
    assert meta["api_version"] == "1.8.0"
    assert meta["dataset_sha256"] == EXPECTED_SHA
    assert len(meta["grant_calendar_sha256"]) == 64
    assert len(meta["pbc_crosswalk_sha256"]) == 64
    assert len(meta["tools"]) == 17
    assert len(meta["prompts"]) == 5
    assert len(meta["resources"]) == 5


@pytest.mark.parametrize(
    "sql_name",
    [
        "01_state_rhtp_pools.sql",
        "02_legal_entity_alias_awards.sql",
        "03_million_plus_single_audit_review.sql",
        "04_unfunded_independent_cahs.sql",
        "05_replay_api_receipt.sql",
        "06_cpa_single_audit_watch.sql",
        "07_year2_rfa_urgent_targets.sql",
        "08_state_peer_benchmarks.sql",
    ],
)
def test_all_eight_sql_queries_run_in_sqlite_and_duckdb(sql_name: str) -> None:
    sql_text = (QUERIES_DIR / sql_name).read_text(encoding="utf-8")

    cols, sqlite_rows = execute_local_sql(sql_text)
    assert len(cols) >= 4
    assert len(sqlite_rows) > 0, f"{sql_name} returned 0 rows in SQLite"

    con = duckdb.connect()
    for tbl in ("rural_hospitals", "rhtp_award_actions", "rhtp_states", "state_signals"):
        pq_path = (WAREHOUSE_DIR / f"{tbl}.parquet").as_posix()
        con.execute(f"CREATE VIEW {tbl} AS SELECT * FROM read_parquet('{pq_path}')")
    duck_rows = con.execute(sql_text).fetchall()
    assert len(duck_rows) == len(sqlite_rows), (
        f"{sql_name}: DuckDB rows {len(duck_rows)} vs SQLite rows {len(sqlite_rows)}"
    )


def test_python_and_duckdb_examples_execute_cleanly() -> None:
    res_quick = subprocess.run(
        [sys.executable, str(EXAMPLES_DIR / "python_api_quickstart.py"), "--selftest"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(res_quick.stdout)
    assert payload["ok"] is True
    assert payload["mcp_tools"] == 17
    assert payload["mcp_prompts"] == 5

    res_duck = subprocess.run(
        [sys.executable, str(EXAMPLES_DIR / "duckdb_rhtp_analysis.py")],
        capture_output=True,
        text=True,
        check=True,
    )
    assert EXPECTED_SHA in res_duck.stdout
    assert "total_actions=1435" in res_duck.stdout


def test_institutional_docs_completeness_and_hygiene() -> None:
    for doc_name in ("README.md", "DATA_DICTIONARY.md", "METHODOLOGY.md", "CHANGELOG.md"):
        doc_path = REPO_ROOT / doc_name
        assert doc_path.is_file(), f"Missing {doc_name}"
        text = doc_path.read_text(encoding="utf-8")
        assert "200.501(h)" not in text.lower(), f"Obsolete 200.501(h) in {doc_name}"
        assert "glenview" not in text.lower(), f"Location tag in {doc_name}"
        assert "san antonio" not in text.lower(), f"Location tag in {doc_name}"
        assert "1.7.0" in text, f"{doc_name} missing 1.7.0 reference"


def test_supplements_manifest_sha256_and_hygiene() -> None:
    import hashlib

    sup_dir = REPO_ROOT / "data" / "supplements"
    manifest_path = sup_dir / "supplements-manifest.json"
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["core_worker_snapshot_sha256"] == EXPECTED_SHA
    assert len(manifest["files"]) == 6

    for fname, meta in manifest["files"].items():
        fp = sup_dir / fname
        assert fp.is_file(), f"Missing supplement {fname}"
        raw = fp.read_bytes()
        assert len(raw) == meta["bytes"], f"Byte mismatch on {fname}"
        assert hashlib.sha256(raw).hexdigest() == meta["sha256"], f"SHA mismatch on {fname}"
        txt = raw.decode("utf-8")
        assert "reg074" not in txt.lower(), f"Internal suppression label leaked in {fname}"


def test_v5_service_lines_and_foundations_parquets() -> None:
    import pyarrow.parquet as pq

    sl_pq = WAREHOUSE_DIR / "hospital_service_line_deserts.parquet"
    fdn_pq = WAREHOUSE_DIR / "hospital_supporting_foundations.parquet"
    assert sl_pq.is_file() and fdn_pq.is_file()

    sl_tbl = pq.read_table(sl_pq)
    assert sl_tbl.num_rows == 1839
    sl_cols_lower = {c.lower() for c in sl_tbl.column_names}
    for forbidden in ("suppressed_reg074", "suppression_reason", "is_zack_5_firewall", "cold_outreach_allowed"):
        assert forbidden not in sl_cols_lower

    con = duckdb.connect()
    ob_nulls = con.execute(
        f"SELECT COUNT(*) FROM read_parquet('{sl_pq.as_posix()}') WHERE has_ob_services IS NULL"
    ).fetchone()[0]
    assert ob_nulls == 6, f"Expected exactly 6 unreported CMS Q3 2026 POS OB rows as NULL, got {ob_nulls}"

    fdn_tbl = pq.read_table(fdn_pq)
    assert fdn_tbl.num_rows == 640
    fdn_cols_lower = {c.lower() for c in fdn_tbl.column_names}
    for forbidden in ("officer_name", "compensation", "contact_email", "person_name", "suppressed_reg074"):
        assert forbidden not in fdn_cols_lower
    distinct_ccns = con.execute(
        f"SELECT COUNT(DISTINCT ccn) FROM read_parquet('{fdn_pq.as_posix()}')"
    ).fetchone()[0]
    assert distinct_ccns == 570
