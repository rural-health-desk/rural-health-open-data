"""Automated verification and receipt replay parity test suite."""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys
import tokenize
from io import StringIO

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
DATA_DIR = REPO_ROOT / "data"
QUERIES_DIR = REPO_ROOT / "queries"
WAREHOUSE_DIR = REPO_ROOT / "warehouse"
MCP_DIR = REPO_ROOT / "mcp"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_warehouse import build_warehouse
from run_query import execute_local_sql
from sync_release import sha256_file, verify_release_dir

DEFAULT_WORKER_SNAPSHOT = pathlib.Path(
    os.environ.get(
        "RHD_WORKER_SNAPSHOT_PATH",
        r"C:\Users\jbril\.gemini\antigravity\scratch\rhd-astro-site\public\data\rhd-worker-snapshot.json",
    )
)

BANNED_PRICE_RE = re.compile(r"\$(?:3,500|1,500|7,000|12,500|14,500)\b")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EXCLAMATION_CHAR = chr(33)
EM_DASH_CHAR = "\u2014"


@pytest.fixture(scope="module")
def built_warehouse() -> dict:
    return build_warehouse(DATA_DIR, WAREHOUSE_DIR)


def test_release_manifest_sha256_parity() -> None:
    report = verify_release_dir(DATA_DIR)
    assert report["release_id"] == "2026-12-22"
    assert report["license_data"] == "CC-BY-4.0"
    v = report["verified_files"]
    assert v["rhtp-50-state-summary.csv"]["rows"] == 50
    assert v["rural-hospitals-benchmark.csv"]["rows"] == 1839
    assert v["rhtp-award-actions.csv"]["rows"] == 1304
    assert v["state-signals.json"]["rows"] == 204


def test_warehouse_manifest_and_hashes(built_warehouse: dict) -> None:
    manifest_path = WAREHOUSE_DIR / "manifest.json"
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["release_id"] == "2026-12-22"
    assert manifest["table_counts"] == {
        "rhtp_states": 50,
        "rural_hospitals": 1839,
        "rhtp_award_actions": 1304,
        "state_signals": 204,
    }
    assert "rural_health_desk.sqlite" in manifest["files"]
    for fname, meta in manifest["files"].items():
        fpath = WAREHOUSE_DIR / fname
        assert fpath.is_file()
        assert fpath.stat().st_size == meta["bytes"]
        assert sha256_file(fpath) == meta["sha256"]


def test_all_five_analyst_sql_queries_execute(built_warehouse: dict) -> None:
    db_path = WAREHOUSE_DIR / "rural_health_desk.sqlite"
    expected_sqls = sorted(QUERIES_DIR.glob("*.sql"))
    assert len(expected_sqls) == 5

    results: dict[str, list[dict]] = {}
    for sql_file in expected_sqls:
        cols, rows = execute_local_sql(sql_file.read_text(encoding="utf-8"), db_path=db_path)
        assert len(cols) >= 5
        assert len(rows) > 0, f"Query returned zero rows: {sql_file.name}"
        results[sql_file.name] = rows

    assert len(results["01_state_rhtp_pools.sql"]) == 50
    assert all(r["is_independent"] in (0, 1) for r in results["02_legal_entity_alias_awards.sql"])
    assert len(results["02_legal_entity_alias_awards.sql"]) > 500
    assert all(
        r["total_verified_facility_awards_usd"] >= 1_000_000
        for r in results["03_million_plus_single_audit_review.sql"]
    )
    assert all(
        r["award_status_label"].startswith("No public award located")
        for r in results["04_unfunded_independent_cahs.sql"]
    )
    assert len(results["05_replay_api_receipt.sql"]) == 25
    assert all(
        r["state"] == "KS" and r["is_independent"] == 1
        for r in results["05_replay_api_receipt.sql"]
    )


def test_receipt_replay_parity_against_worker_snapshot(built_warehouse: dict) -> None:
    assert DEFAULT_WORKER_SNAPSHOT.is_file(), f"Worker snapshot missing: {DEFAULT_WORKER_SNAPSHOT}"
    snap = json.loads(DEFAULT_WORKER_SNAPSHOT.read_text(encoding="utf-8"))
    db_path = WAREHOUSE_DIR / "rural_health_desk.sqlite"

    # 1. National summary equivalent_sql replay
    summary_sql = (
        "SELECT COUNT(*) AS total_hospitals, "
        "SUM(CASE WHEN is_independent THEN 1 ELSE 0 END) AS independent_hospitals, "
        "SUM(CASE WHEN is_cah THEN 1 ELSE 0 END) AS cah_hospitals, "
        "SUM(CASE WHEN has_facility_award THEN 1 ELSE 0 END) AS awarded_hospitals "
        "FROM 'rural_hospitals.parquet'"
    )
    _, sum_rows = execute_local_sql(summary_sql, db_path=db_path)
    assert len(sum_rows) == 1
    assert sum_rows[0]["total_hospitals"] == snap["summary"]["total_hospitals"]
    assert sum_rows[0]["independent_hospitals"] == snap["summary"]["independent_hospitals"]
    assert sum_rows[0]["cah_hospitals"] == snap["summary"]["cah_hospitals"]
    assert sum_rows[0]["awarded_hospitals"] == snap["summary"]["awarded_hospitals"]

    # 2. 50-state totals parity
    state_totals_sql = (
        "SELECT COUNT(*) AS states_count, "
        "ROUND(SUM(y1_alloc_m), 1) AS total_y1_alloc_m, "
        "ROUND(SUM(y2_alloc_m), 1) AS total_y2_alloc_m, "
        "ROUND(SUM(usa_oblig_m), 1) AS total_oblig_m, "
        "ROUND(SUM(usa_outlay_m), 1) AS total_outlay_m "
        "FROM 'states_rhtp.parquet'"
    )
    _, st_tot = execute_local_sql(state_totals_sql, db_path=db_path)
    assert st_tot[0]["states_count"] == 50
    assert st_tot[0]["total_y1_alloc_m"] == snap["summary"]["total_y1_alloc_m"]
    assert st_tot[0]["total_y2_alloc_m"] == snap["summary"]["total_y2_alloc_m"]
    assert st_tot[0]["total_oblig_m"] == snap["summary"]["total_oblig_m"]
    assert st_tot[0]["total_outlay_m"] == snap["summary"]["total_outlay_m"]

    # 3. Kansas independent hospitals count and ordered top-25 receipt replay parity
    ks_all_sql = (
        "SELECT ccn, name, total_verified_awards_usd FROM 'rural_hospitals.parquet' "
        "WHERE state = 'KS' AND is_independent = TRUE "
        "ORDER BY total_verified_awards_usd DESC, name ASC"
    )
    _, ks_local = execute_local_sql(ks_all_sql, db_path=db_path)
    ks_snap = [
        h for h in snap["hospitals"] if h["state"] == "KS" and h["is_independent"] is True
    ]
    ks_snap.sort(key=lambda h: (-(h.get("total_verified_awards_usd") or 0), h["name"]))
    assert len(ks_local) == len(ks_snap) == 59
    assert [r["ccn"] for r in ks_local[:25]] == [h["ccn"] for h in ks_snap[:25]]
    assert [float(r["total_verified_awards_usd"]) for r in ks_local[:25]] == [
        float(h.get("total_verified_awards_usd") or 0) for h in ks_snap[:25]
    ]

    # 4. Kit Carson County Memorial Hospital (CCN 061313) exact parity
    kc_sql = "SELECT * FROM 'rural_hospitals.parquet' WHERE ccn = '061313'"
    _, kc_local_rows = execute_local_sql(kc_sql, db_path=db_path)
    assert len(kc_local_rows) == 1
    kc_local = kc_local_rows[0]
    kc_snap = next(h for h in snap["hospitals"] if h["ccn"] == "061313")
    assert kc_local["ccn"] == kc_snap["ccn"] == "061313"
    assert kc_local["slug"] == kc_snap["slug"]
    assert kc_local["name"] == kc_snap["name"]
    assert kc_local["city"] == kc_snap["city"]
    assert kc_local["state"] == kc_snap["state"] == "CO"
    assert bool(kc_local["is_cah"]) is bool(kc_snap["is_cah"]) is True
    assert bool(kc_local["is_independent"]) is bool(kc_snap["is_independent"]) is True
    assert kc_local["beds"] == kc_snap["beds"]
    assert kc_local["fy_short"] == kc_snap["fy_short"]
    assert kc_local["operating_margin_pct"] == kc_snap["operating_margin_pct"]
    assert kc_local["days_cash"] == kc_snap["days_cash"]
    assert float(kc_local["total_verified_awards_usd"]) == float(kc_snap["total_verified_awards_usd"])
    assert kc_local["verified_facility_award_count"] == kc_snap["verified_facility_award_count"]


def test_mcp_configs_valid() -> None:
    expected_url = "https://rhd-open-data.jbrilliant97.workers.dev/mcp"
    claude_cfg = json.loads((MCP_DIR / "claude-desktop.json").read_text(encoding="utf-8"))
    cursor_cfg = json.loads((MCP_DIR / "cursor-mcp.json").read_text(encoding="utf-8"))
    sh_text = (MCP_DIR / "claude-code.sh").read_text(encoding="utf-8")

    assert expected_url in json.dumps(claude_cfg)
    assert cursor_cfg["mcpServers"]["rural-health-desk"]["url"] == expected_url
    assert expected_url in sh_text


def test_zero_pii_prices_em_dashes_and_exclamations_repo_wide() -> None:
    skip_dirs = {".git", "__pycache__", ".pytest_cache", "warehouse"}
    text_exts = {".md", ".sql", ".json", ".csv", ".sh", ".py", ".txt", ""}

    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in skip_dirs for part in path.parts):
            continue
        if path.suffix.lower() not in text_exts:
            continue

        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(REPO_ROOT).as_posix()

        assert EM_DASH_CHAR not in text, f"Em dash found in {rel}"
        assert BANNED_PRICE_RE.search(text) is None, f"Service price found in {rel}"
        assert EMAIL_RE.search(text) is None, f"Email address found in {rel}"

        if path.suffix.lower() == ".py":
            # Verify Python comments and string literals contain zero exclamation marks
            for tok in tokenize.generate_tokens(StringIO(text).readline):
                if tok.type in (tokenize.STRING, tokenize.COMMENT):
                    assert EXCLAMATION_CHAR not in tok.string, (
                        f"Exclamation mark in Python string/comment in {rel}:{tok.start[0]}"
                    )
        else:
            assert EXCLAMATION_CHAR not in text, f"Exclamation mark found in {rel}"
