"""Automated verification and receipt replay parity test suite."""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tokenize
from io import StringIO

import duckdb
import pyarrow.parquet as pq
import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
DATA_DIR = REPO_ROOT / "data"
QUERIES_DIR = REPO_ROOT / "queries"
WAREHOUSE_DIR = REPO_ROOT / "warehouse"
MCP_DIR = REPO_ROOT / "mcp"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_warehouse import _build_pyarrow_parquets, _load_source_rows, build_warehouse, main as build_warehouse_main
from run_query import execute_local_sql
from sync_release import RELEASE_FILES, sha256_file, verify_release_dir
from weekly_release_check import compute_release_diff, render_markdown_report

EXPECTED_WORKER_SNAPSHOT_SHA256 = (
    "c0010bacbd4da33cb291c2e3b52d70385922d5d45015363666073fb339c5d7a1"
)
LOCAL_WORKER_SNAPSHOT = DATA_DIR / "rhd-worker-snapshot.json"
SOURCE_WORKER_SNAPSHOT = pathlib.Path(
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


def test_release_manifest_and_worker_snapshot_sha256_parity() -> None:
    report = verify_release_dir(DATA_DIR)
    assert report["release_id"] == "2026-12-26-batch7"
    assert report["license_data"] == "CC-BY-4.0"
    manifest_sha = report["worker_snapshot_sha256"]
    assert re.fullmatch(r"[a-f0-9]{64}", manifest_sha)
    assert manifest_sha == EXPECTED_WORKER_SNAPSHOT_SHA256

    v = report["verified_files"]
    assert v["rhtp-50-state-summary.csv"]["rows"] == 50
    assert v["rural-hospitals-benchmark.csv"]["rows"] == 1839
    assert v["rhtp-award-actions.csv"]["rows"] == 1286
    assert v["state-signals.json"]["rows"] == 204
    assert v["rhd-worker-snapshot.json"]["rows"] == 1839
    assert v["rhd-worker-snapshot.json"]["sha256"] == manifest_sha

    if SOURCE_WORKER_SNAPSHOT.is_file():
        assert sha256_file(SOURCE_WORKER_SNAPSHOT) == manifest_sha


def test_git_head_data_blobs_match_release_manifest_byte_for_byte() -> None:
    """Ensure Git blobs in HEAD:data/* match data/release-manifest.json byte-for-byte on Linux/Windows."""
    if not (REPO_ROOT / ".git").exists():
        pytest.skip(".git directory is absent")

    manifest_raw = (DATA_DIR / "release-manifest.json").read_bytes()
    manifest = json.loads(manifest_raw.decode("utf-8"))
    files_meta = manifest["files"]

    for local_name, _rel_src, manifest_key in RELEASE_FILES:
        proc = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "show", f"HEAD:data/{local_name}"],
            capture_output=True,
            check=True,
        )
        blob = proc.stdout
        blob_sha = hashlib.sha256(blob).hexdigest()
        blob_len = len(blob)

        if manifest_key is None:
            assert blob == manifest_raw, f"Git blob HEAD:data/{local_name} differs from working tree manifest"
        else:
            expected = files_meta[manifest_key]
            assert blob_len == expected["bytes"], (
                f"Git blob byte length mismatch for HEAD:data/{local_name}: "
                f"git={blob_len} expected={expected['bytes']}"
            )
            assert blob_sha == expected["sha256"], (
                f"Git blob SHA-256 mismatch for HEAD:data/{local_name}: "
                f"git={blob_sha} expected={expected['sha256']}"
            )
            if local_name == "rhd-worker-snapshot.json":
                assert blob_sha == manifest["worker_snapshot_sha256"] == EXPECTED_WORKER_SNAPSHOT_SHA256


def test_warehouse_manifest_and_hashes(built_warehouse: dict) -> None:
    manifest_path = WAREHOUSE_DIR / "manifest.json"
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rel_manifest = json.loads((DATA_DIR / "release-manifest.json").read_text(encoding="utf-8"))
    assert manifest["release_id"] == "2026-12-26-batch7"
    assert manifest["worker_snapshot_sha256"] == rel_manifest["worker_snapshot_sha256"]
    assert manifest["engines"]["sqlite3"] is True
    assert manifest["engines"]["duckdb_installed"] is True
    assert manifest["engines"]["pyarrow_installed"] is True
    assert manifest["table_counts"] == {
        "rhtp_states": 50,
        "rural_hospitals": 1839,
        "rhtp_award_actions": 1286,
        "state_signals": 204,
    }
    expected_artifacts = {
        "rural_health_desk.sqlite",
        "rural_health_desk.duckdb",
        "rural_hospitals.parquet",
        "rhtp_award_actions.parquet",
        "rhtp_states.parquet",
        "state_signals.parquet",
    }
    assert expected_artifacts.issubset(set(manifest["files"].keys()))
    for fname, meta in manifest["files"].items():
        fpath = WAREHOUSE_DIR / fname
        assert fpath.is_file()
        assert fpath.stat().st_size == meta["bytes"]
        assert meta["bytes"] > 0
        assert sha256_file(fpath) == meta["sha256"]


def test_p0_p1_data_hygiene_and_null_conventions(built_warehouse: dict) -> None:
    db_path = WAREHOUSE_DIR / "rural_health_desk.sqlite"

    # 1. Exact cleaned funded hospital and award action totals
    _, counts = execute_local_sql(
        """
        SELECT
            COUNT(*) AS total_hospitals,
            SUM(CASE WHEN has_facility_award = 1 THEN 1 ELSE 0 END) AS funded_hospitals,
            SUM(CASE WHEN has_facility_award = 0 THEN 1 ELSE 0 END) AS unmatched_hospitals,
            SUM(CASE WHEN has_facility_award = 0 AND total_verified_facility_awards_usd IS NULL THEN 1 ELSE 0 END) AS unmatched_null_usd,
            SUM(CASE WHEN has_facility_award = 0 AND total_verified_awards_usd IS NULL THEN 1 ELSE 0 END) AS unmatched_null_alias_usd
        FROM rural_hospitals
        """,
        db_path=db_path,
    )
    row = counts[0]
    assert row["total_hospitals"] == 1839
    assert row["funded_hospitals"] == 775
    assert row["unmatched_hospitals"] == 1064
    assert row["unmatched_null_usd"] == 1064
    assert row["unmatched_null_alias_usd"] == 1064

    # 2. Zero AK Letters of Interest, zero OR pending notices, zero unverified spend_by dates
    _, bad_actions = execute_local_sql(
        """
        SELECT
            COUNT(*) AS total_actions,
            SUM(CASE WHEN verification_status = 'verified_source_url' AND source_url LIKE 'http%' THEN 1 ELSE 0 END) AS verified_urls,
            SUM(CASE WHEN LOWER(program_label || ' ' || record_type || ' ' || source_label || ' ' || source_url) LIKE '%letter%interest%' THEN 1 ELSE 0 END) AS ak_lois,
            SUM(CASE WHEN state = 'OR' AND LOWER(program_label || ' ' || record_type || ' ' || verification_status || ' ' || source_label) LIKE '%pending%' THEN 1 ELSE 0 END) AS or_pending,
            SUM(CASE WHEN spend_by IS NOT NULL AND spend_by_verified = 0 THEN 1 ELSE 0 END) AS unverified_spend_by
        FROM rhtp_award_actions
        """,
        db_path=db_path,
    )
    a = bad_actions[0]
    assert a["total_actions"] == 1286
    assert a["verified_urls"] == 1286
    assert a["ak_lois"] == 0
    assert a["or_pending"] == 0
    assert a["unverified_spend_by"] == 0

    # 3. Bartlett Regional Hospital (020008): $341,943 once, zero LOI duplicate
    _, bart_h = execute_local_sql(
        "SELECT ccn, verified_facility_award_count, total_verified_facility_awards_usd FROM rural_hospitals WHERE ccn = '020008'",
        db_path=db_path,
    )
    assert len(bart_h) == 1
    assert bart_h[0]["verified_facility_award_count"] == 1
    assert float(bart_h[0]["total_verified_facility_awards_usd"]) == 341943.0

    _, bart_a = execute_local_sql(
        "SELECT award_id, amount_usd FROM rhtp_award_actions WHERE ccn = '020008'",
        db_path=db_path,
    )
    assert len(bart_a) == 1
    assert float(bart_a[0]["amount_usd"]) == 341943.0


def test_all_five_analyst_sql_queries_execute(built_warehouse: dict) -> None:
    db_path = WAREHOUSE_DIR / "rural_health_desk.sqlite"
    expected_sqls = sorted(QUERIES_DIR.glob("*.sql"))
    assert len(expected_sqls) == 12

    results: dict[str, list[dict]] = {}
    for sql_file in expected_sqls:
        cols, rows = execute_local_sql(sql_file.read_text(encoding="utf-8"), db_path=db_path)
        assert len(cols) >= 5
        assert len(rows) > 0, f"Query returned zero rows: {sql_file.name}"
        results[sql_file.name] = rows

    assert len(results["01_state_rhtp_pools.sql"]) == 50
    assert len(results["02_legal_entity_alias_awards.sql"]) >= 750
    assert len(results["03_million_plus_single_audit_review.sql"]) == 403
    assert len(results["06_cpa_single_audit_watch.sql"]) == 403
    assert len(results["07_year2_rfa_urgent_targets.sql"]) > 0
    assert len(results["08_state_peer_benchmarks.sql"]) == 50
    assert len(results["12_grant_rulebook_conflicts.sql"]) >= 30

    # Direct replay of exact Worker DuckDB read_csv_auto() SQL receipts (q=Bartlett + subawards_desc)
    _, bart_replay = execute_local_sql(
        "SELECT ccn, name, state, total_verified_facility_awards_usd FROM read_csv_auto('rural-hospitals-benchmark.csv') "
        "WHERE (LOWER(COALESCE(name, '')) LIKE '%bartlett%' ESCAPE '\\' OR LOWER(COALESCE(slug, '')) LIKE '%bartlett%' ESCAPE '\\' OR LOWER(COALESCE(ehr_vendor, '')) LIKE '%bartlett%' ESCAPE '\\') "
        "ORDER BY total_verified_facility_awards_usd DESC NULLS LAST, name ASC LIMIT 25 OFFSET 0",
        db_path=db_path,
    )
    assert any(r["ccn"] == "020008" for r in bart_replay)
    _, st_replay = execute_local_sql(
        'SELECT "Code", "State", "Filed Subawards" FROM read_csv_auto(\'rhtp-50-state-summary.csv\') ORDER BY "Filed Subawards" DESC, "Code" ASC LIMIT 5',
        db_path=db_path,
    )
    assert len(st_replay) == 5 and st_replay[0]["Filed Subawards"] > 0
    assert all(
        r["total_verified_facility_awards_usd"] >= 1_000_000
        for r in results["03_million_plus_single_audit_review.sql"]
    )
    assert len(results["04_unfunded_independent_cahs.sql"]) == 319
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
    assert LOCAL_WORKER_SNAPSHOT.is_file()
    snap = json.loads(LOCAL_WORKER_SNAPSHOT.read_text(encoding="utf-8"))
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
    assert sum_rows[0]["total_hospitals"] == snap["summary"]["total_hospitals"] == 1839
    assert sum_rows[0]["independent_hospitals"] == snap["summary"]["independent_hospitals"] == 847
    assert sum_rows[0]["cah_hospitals"] == snap["summary"]["cah_hospitals"] == 1384
    assert sum_rows[0]["awarded_hospitals"] == snap["summary"]["awarded_hospitals"] == 775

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

    # 3. Kansas independent hospitals count and ordered top-25 receipt replay parity (NULLS LAST)
    ks_all_sql = (
        "SELECT ccn, name, total_verified_facility_awards_usd FROM rural_hospitals "
        "WHERE state = 'KS' AND is_independent = 1 "
        "ORDER BY total_verified_facility_awards_usd DESC NULLS LAST, name ASC"
    )
    _, ks_local = execute_local_sql(ks_all_sql, db_path=db_path)
    ks_snap = [
        h for h in snap["hospitals"] if h["state"] == "KS" and h["is_independent"] is True
    ]
    ks_snap.sort(key=lambda h: (-(h.get("total_verified_awards_usd") or 0), h["name"]))
    assert len(ks_local) == len(ks_snap) == 59
    assert [r["ccn"] for r in ks_local[:25]] == [h["ccn"] for h in ks_snap[:25]]
    for local_row, snap_row in zip(ks_local[:25], ks_snap[:25]):
        exp_val = snap_row.get("total_verified_awards_usd")
        if exp_val is None:
            assert local_row["total_verified_facility_awards_usd"] is None
        else:
            assert float(local_row["total_verified_facility_awards_usd"]) == float(exp_val)

    # Also verify queries/05_replay_api_receipt.sql matches exact same top-25 CCN order
    _, q5_rows = execute_local_sql((QUERIES_DIR / "05_replay_api_receipt.sql").read_text(encoding="utf-8"), db_path=db_path)
    assert [r["ccn"] for r in q5_rows] == [h["ccn"] for h in ks_snap[:25]]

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


def test_native_duckdb_replay_bartlett_receipt(monkeypatch: pytest.MonkeyPatch) -> None:
    """Execute untouched Worker receipt.equivalent_sql for q=Bartlett natively in DuckDB."""
    monkeypatch.chdir(DATA_DIR)
    exact_sql = (
        "SELECT ccn, name, city, county, state, is_cah, is_independent, beds, cms_fy, "
        "operating_margin_pct, days_cash, contract_labor_usd, hpsa_pc_score, "
        "verified_facility_award_count, total_verified_facility_awards_usd "
        "FROM read_csv_auto('rural-hospitals-benchmark.csv') "
        "WHERE (LOWER(COALESCE(name, '')) LIKE '%bartlett%' ESCAPE '\\' "
        "OR LOWER(COALESCE(city, '')) LIKE '%bartlett%' ESCAPE '\\' "
        "OR LOWER(COALESCE(county, '')) LIKE '%bartlett%' ESCAPE '\\' "
        "OR LOWER(COALESCE(state, '')) LIKE '%bartlett%' ESCAPE '\\' "
        "OR LOWER(COALESCE(ccn, '')) LIKE '%bartlett%' ESCAPE '\\' "
        "OR LOWER(COALESCE(slug, '')) LIKE '%bartlett%' ESCAPE '\\' "
        "OR LOWER(COALESCE(ehr_vendor, '')) LIKE '%bartlett%' ESCAPE '\\') "
        "ORDER BY total_verified_facility_awards_usd DESC NULLS LAST, name ASC LIMIT 25 OFFSET 0"
    )
    con = duckdb.connect()
    try:
        rel = con.execute(exact_sql)
        cols = [d[0] for d in rel.description]
        rows = [dict(zip(cols, r)) for r in rel.fetchall()]
    finally:
        con.close()

    assert len(rows) == 1
    row = rows[0]
    assert row["ccn"] == "020008"
    assert row["name"] == "Bartlett Regional Hospital"
    assert row["state"] == "AK"
    assert int(row["verified_facility_award_count"]) == 1
    assert float(row["total_verified_facility_awards_usd"]) == 341943.0


def test_native_duckdb_replay_epic_ehr_receipt(monkeypatch: pytest.MonkeyPatch) -> None:
    """Execute untouched Worker receipt.equivalent_sql for q=epic natively in DuckDB."""
    monkeypatch.chdir(DATA_DIR)
    exact_sql = (
        "SELECT ccn, name, city, county, state, is_cah, is_independent, beds, cms_fy, "
        "operating_margin_pct, days_cash, contract_labor_usd, hpsa_pc_score, "
        "verified_facility_award_count, total_verified_facility_awards_usd "
        "FROM read_csv_auto('rural-hospitals-benchmark.csv') "
        "WHERE (LOWER(COALESCE(name, '')) LIKE '%epic%' ESCAPE '\\' "
        "OR LOWER(COALESCE(city, '')) LIKE '%epic%' ESCAPE '\\' "
        "OR LOWER(COALESCE(county, '')) LIKE '%epic%' ESCAPE '\\' "
        "OR LOWER(COALESCE(state, '')) LIKE '%epic%' ESCAPE '\\' "
        "OR LOWER(COALESCE(ccn, '')) LIKE '%epic%' ESCAPE '\\' "
        "OR LOWER(COALESCE(slug, '')) LIKE '%epic%' ESCAPE '\\' "
        "OR LOWER(COALESCE(ehr_vendor, '')) LIKE '%epic%' ESCAPE '\\') "
        "ORDER BY total_verified_facility_awards_usd DESC NULLS LAST, name ASC LIMIT 25 OFFSET 0"
    )
    con = duckdb.connect()
    try:
        rel = con.execute(exact_sql)
        cols = [d[0] for d in rel.description]
        rows = [dict(zip(cols, r)) for r in rel.fetchall()]
        total_epic = con.execute(
            "SELECT COUNT(*) FROM read_csv_auto('rural-hospitals-benchmark.csv') "
            "WHERE LOWER(COALESCE(ehr_vendor, '')) LIKE '%epic%' ESCAPE '\\'"
        ).fetchone()[0]
    finally:
        con.close()

    assert len(rows) == 25
    assert total_epic >= 590
    assert rows[0]["ccn"] == "241368"
    assert float(rows[0]["total_verified_facility_awards_usd"]) == 7689287.0
    amounts = [float(r["total_verified_facility_awards_usd"]) for r in rows if r["total_verified_facility_awards_usd"] is not None]
    assert amounts == sorted(amounts, reverse=True)


def test_native_duckdb_replay_subawards_desc_50_state_receipt(monkeypatch: pytest.MonkeyPatch) -> None:
    """Execute untouched Worker receipt.equivalent_sql for sort=subawards_desc natively in DuckDB."""
    monkeypatch.chdir(DATA_DIR)
    exact_sql = (
        'SELECT "Code", "State", "Administering Agency", "Year 1 Allocation ($M)", '
        '"Year 2 Allocation ($M)", "Federal Obligated ($M)", "Federal Outlaid ($M)", '
        '"Share Outlaid (%)", "Tracked Rural Hospitals", "Independent Rural Hospitals", '
        '"Hospitals with Verified Awards", "Filed Subawards", "Spend Window", "Portal URL" '
        "FROM read_csv_auto('rhtp-50-state-summary.csv') "
        'ORDER BY "Filed Subawards" DESC, "Code" ASC'
    )
    con = duckdb.connect()
    try:
        rel = con.execute(exact_sql)
        cols = [d[0] for d in rel.description]
        rows = [dict(zip(cols, r)) for r in rel.fetchall()]
    finally:
        con.close()

    assert len(rows) == 50
    assert rows[0]["Code"] == "TX"
    assert rows[0]["State"] == "Texas"
    assert int(rows[0]["Filed Subawards"]) == 333
    subaward_counts = [int(r["Filed Subawards"]) for r in rows]
    assert subaward_counts == sorted(subaward_counts, reverse=True)


def test_parquet_and_duckdb_warehouse_tables_and_null_preservation(built_warehouse: dict) -> None:
    """Verify all 4 Parquet files and DuckDB database load cleanly with strict NULL preservation."""
    expected_parquet = {
        "rural_hospitals.parquet": 1839,
        "rhtp_award_actions.parquet": 1286,
        "rhtp_states.parquet": 50,
        "state_signals.parquet": 204,
    }
    duck_path = WAREHOUSE_DIR / "rural_health_desk.duckdb"
    assert duck_path.is_file()

    con = duckdb.connect(str(duck_path), read_only=True)
    try:
        for fname, exp_rows in expected_parquet.items():
            fpath = WAREHOUSE_DIR / fname
            assert fpath.is_file(), f"Missing Parquet output: {fname}"
            # Verify PyArrow readability
            arrow_tbl = pq.read_table(fpath)
            assert arrow_tbl.num_rows == exp_rows
            # Verify DuckDB native Parquet readability
            pq_posix = fpath.resolve().as_posix().replace("'", "''")
            duck_rows = con.execute(f"SELECT COUNT(*) FROM read_parquet('{pq_posix}')").fetchone()[0]
            assert duck_rows == exp_rows

        # Strict SQL NULL preservation for all 1,196 unmatched hospitals in Parquet
        hosp_pq = (WAREHOUSE_DIR / "rural_hospitals.parquet").resolve().as_posix().replace("'", "''")
        total_h, funded_h, unmatched_h, null_fac_usd, null_alias_usd, zero_unmatched = con.execute(
            f"""
            SELECT
                COUNT(*) AS total_h,
                SUM(CASE WHEN has_facility_award = 1 THEN 1 ELSE 0 END) AS funded_h,
                SUM(CASE WHEN has_facility_award = 0 THEN 1 ELSE 0 END) AS unmatched_h,
                SUM(CASE WHEN has_facility_award = 0 AND total_verified_facility_awards_usd IS NULL THEN 1 ELSE 0 END) AS null_fac_usd,
                SUM(CASE WHEN has_facility_award = 0 AND total_verified_awards_usd IS NULL THEN 1 ELSE 0 END) AS null_alias_usd,
                SUM(CASE WHEN has_facility_award = 0 AND total_verified_facility_awards_usd = 0 THEN 1 ELSE 0 END) AS zero_unmatched
            FROM read_parquet('{hosp_pq}')
            """
        ).fetchone()
        assert total_h == 1839
        assert funded_h == 775
        assert unmatched_h == 1064
        assert null_fac_usd == 1064
        assert null_alias_usd == 1064
        assert zero_unmatched == 0

        # Confirm slug and ehr_vendor columns exist and populate in rural_hospitals.parquet
        bart_slug, bart_ehr = con.execute(
            f"SELECT slug, ehr_vendor FROM read_parquet('{hosp_pq}') WHERE ccn = '020008'"
        ).fetchone()
        assert bart_slug == "bartlett-regional-hospital-ak"
        assert bart_ehr and "MEDITECH" in bart_ehr

        # Confirm Filed Subawards matches CSV in rhtp_states.parquet (TX = 333) plus Wave-2 GA & post-audit state counts
        states_pq = (WAREHOUSE_DIR / "rhtp_states.parquet").resolve().as_posix().replace("'", "''")
        top_state, top_subawards = con.execute(
            f"SELECT state, filed_subawards FROM read_parquet('{states_pq}') ORDER BY filed_subawards DESC, state ASC LIMIT 1"
        ).fetchone()
        assert top_state == "TX"
        assert top_subawards == 333
        audited_states = dict(
            con.execute(
                f"SELECT state, awarded_hospitals_count FROM read_parquet('{states_pq}') WHERE state IN ('GA', 'WI', 'MO', 'WY', 'MI', 'SC')"
            ).fetchall()
        )
        assert audited_states == {"GA": 51, "WI": 21, "MO": 13, "WY": 17, "MI": 0, "SC": 3}

        # Confirm all 5 shipped analyst SQL queries also run cleanly inside native DuckDB
        for sql_file in sorted(QUERIES_DIR.glob("*.sql")):
            duck_res = con.execute(sql_file.read_text(encoding="utf-8")).fetchall()
            assert len(duck_res) > 0, f"DuckDB query returned zero rows: {sql_file.name}"
    finally:
        con.close()


def test_native_duckdb_replay_state_peer_benchmark_v1_1_1_receipts(monkeypatch: pytest.MonkeyPatch) -> None:
    """Execute untouched v1.1.1 Worker get_state_peer_benchmark SQL natively in DuckDB."""
    monkeypatch.chdir(DATA_DIR)

    def build_benchmark_sql(where_sql: str) -> str:
        return (
            "SELECT COUNT(*) AS hospital_count, "
            "COUNT(*) FILTER (WHERE verified_facility_award_count > 0) AS funded_facility_count, "
            "COUNT(*) FILTER (WHERE verified_facility_award_count IS NULL OR verified_facility_award_count = 0) AS unmatched_count, "
            "MIN(total_verified_facility_awards_usd) FILTER (WHERE verified_facility_award_count > 0) AS award_min_usd, "
            "ROUND(MEDIAN(total_verified_facility_awards_usd) FILTER (WHERE verified_facility_award_count > 0), 0) AS award_median_usd, "
            "MAX(total_verified_facility_awards_usd) FILTER (WHERE verified_facility_award_count > 0) AS award_max_usd, "
            "ROUND(MEDIAN(operating_margin_pct), 1) AS median_operating_margin_pct, "
            "ROUND(MEDIAN(days_cash), 1) AS median_days_cash, "
            "ROUND(MEDIAN(contract_labor_usd), 0) AS median_contract_labor_usd "
            f"FROM read_csv_auto('rural-hospitals-benchmark.csv') WHERE {where_sql}"
        )

    con = duckdb.connect()
    try:
        # 1. KS independent Critical Access Hospitals
        ks_rel = con.execute(build_benchmark_sql("state = 'KS' AND is_cah = TRUE AND is_independent = TRUE"))
        ks_cols = [d[0] for d in ks_rel.description]
        ks = dict(zip(ks_cols, ks_rel.fetchone()))
        assert ks["hospital_count"] == 53
        assert ks["funded_facility_count"] == 13
        assert ks["unmatched_count"] == 40
        assert float(ks["award_min_usd"]) == 141099.0
        assert float(ks["award_median_usd"]) == 1555143.0
        assert float(ks["award_max_usd"]) == 2978899.0
        assert float(ks["median_operating_margin_pct"]) == -18.0
        assert float(ks["median_days_cash"]) == 73.5
        assert ks["median_contract_labor_usd"] is None

        # 2. CT CAH-only empty cohort: counts MUST be 0 (not NULL), medians/min/max NULL
        ct_rel = con.execute(build_benchmark_sql("state = 'CT' AND is_cah = TRUE"))
        ct_cols = [d[0] for d in ct_rel.description]
        ct = dict(zip(ct_cols, ct_rel.fetchone()))
        assert ct["hospital_count"] == 0
        assert ct["funded_facility_count"] == 0
        assert ct["unmatched_count"] == 0
        assert ct["funded_facility_count"] is not None
        assert ct["unmatched_count"] is not None
        assert ct["award_min_usd"] is None
        assert ct["award_median_usd"] is None
        assert ct["award_max_usd"] is None
        assert ct["median_operating_margin_pct"] is None
        assert ct["median_days_cash"] is None
        assert ct["median_contract_labor_usd"] is None

        # 3. AZ all rural hospitals: median days cash rounded to tenths = 220.2
        az_rel = con.execute(build_benchmark_sql("state = 'AZ'"))
        az_cols = [d[0] for d in az_rel.description]
        az = dict(zip(az_cols, az_rel.fetchone()))
        assert az["hospital_count"] == 23
        assert az["funded_facility_count"] == 0
        assert az["unmatched_count"] == 23
        assert float(az["median_days_cash"]) == 213.7
    finally:
        con.close()


def test_native_duckdb_replay_v1_2_0_eligibility_and_national_benchmarks_receipts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Execute untouched v1.2.0 Worker check_grant_eligibility and get_national_benchmarks SQL in DuckDB 2.0.1."""
    monkeypatch.chdir(DATA_DIR)

    elig_ks_sql = (
        "SELECT ccn, slug, name, city, is_cah, is_independent, total_verified_facility_awards_usd, profile_url "
        "FROM read_csv_auto('rural-hospitals-benchmark.csv') "
        "WHERE state = 'KS' AND verified_facility_award_count > 0 AND total_verified_facility_awards_usd IS NOT NULL "
        "ORDER BY total_verified_facility_awards_usd DESC, name ASC, ccn ASC LIMIT 5"
    )

    def build_national_sql(where_sql: str = "") -> str:
        return (
            "SELECT COUNT(*) AS hospital_count, "
            "COUNT(*) FILTER (WHERE verified_facility_award_count > 0) AS funded_facility_count, "
            "COUNT(*) FILTER (WHERE verified_facility_award_count IS NULL OR verified_facility_award_count = 0) AS unmatched_count, "
            "COUNT(DISTINCT state) FILTER (WHERE verified_facility_award_count > 0) AS states_with_funded_facilities, "
            "MIN(total_verified_facility_awards_usd) FILTER (WHERE verified_facility_award_count > 0) AS award_min_usd, "
            "ROUND(QUANTILE_CONT(total_verified_facility_awards_usd, 0.25) FILTER (WHERE verified_facility_award_count > 0), 0) AS award_p25_usd, "
            "ROUND(MEDIAN(total_verified_facility_awards_usd) FILTER (WHERE verified_facility_award_count > 0), 0) AS award_median_usd, "
            "ROUND(QUANTILE_CONT(total_verified_facility_awards_usd, 0.75) FILTER (WHERE verified_facility_award_count > 0), 0) AS award_p75_usd, "
            "MAX(total_verified_facility_awards_usd) FILTER (WHERE verified_facility_award_count > 0) AS award_max_usd, "
            "SUM(total_verified_facility_awards_usd) FILTER (WHERE verified_facility_award_count > 0) AS award_total_usd, "
            "ROUND(MEDIAN(operating_margin_pct), 1) AS median_operating_margin_pct, "
            "ROUND(MEDIAN(days_cash), 1) AS median_days_cash, "
            "ROUND(MEDIAN(contract_labor_usd), 0) AS median_contract_labor_usd "
            f"FROM read_csv_auto('rural-hospitals-benchmark.csv'){where_sql}"
        )

    con = duckdb.connect()
    try:
        # 1. check_grant_eligibility KS top-5 verified facility awards (excluding system-only awards)
        ks_rel = con.execute(elig_ks_sql)
        ks_cols = [d[0] for d in ks_rel.description]
        ks_rows = [dict(zip(ks_cols, r)) for r in ks_rel.fetchall()]
        assert len(ks_rows) == 5
        assert [r["ccn"] for r in ks_rows] == ["170120", "171367", "171362", "171333", "170027"]
        ks_amounts = [float(r["total_verified_facility_awards_usd"]) for r in ks_rows]
        assert ks_amounts == sorted(ks_amounts, reverse=True)
        assert ks_amounts[0] == 3853966.0

        # Confirm zero parent-system-only rows slipped into KS top 5
        ks_sys_only_ccns = {
            r[0]
            for r in con.execute(
                "SELECT ccn FROM read_csv_auto('rural-hospitals-benchmark.csv') "
                "WHERE state = 'KS' AND (verified_facility_award_count = 0 OR total_verified_facility_awards_usd IS NULL)"
            ).fetchall()
        }
        assert all(r["ccn"] not in ks_sys_only_ccns for r in ks_rows)

        # 2. get_national_benchmarks across ALL FOUR (cah_only, independent_only) combinations
        cohort_cases = [
            (
                False,
                False,
                "",
                {
                    "hospital_count": 1839,
                    "funded_facility_count": 775,
                    "unmatched_count": 1064,
                    "states_with_funded_facilities": 37,
                    "award_min_usd": 500.0,
                    "award_p25_usd": 372277.0,
                    "award_median_usd": 1110146.0,
                    "award_p75_usd": 2231864.0,
                    "award_max_usd": 17122625.0,
                    "award_total_usd": 1246135883.7,
                    "median_operating_margin_pct": -4.2,
                    "median_days_cash": 109.9,
                    "median_contract_labor_usd": 837660.0,
                },
            ),
            (
                True,
                False,
                " WHERE is_cah = TRUE",
                {
                    "hospital_count": 1384,
                    "funded_facility_count": 613,
                    "unmatched_count": 771,
                    "states_with_funded_facilities": 35,
                    "award_min_usd": 500.0,
                    "award_p25_usd": 356853.0,
                    "award_median_usd": 1043942.0,
                    "award_p75_usd": 2186202.0,
                    "award_max_usd": 17122625.0,
                    "award_total_usd": 943170558.04,
                    "median_operating_margin_pct": -4.1,
                    "median_days_cash": 118.0,
                    "median_contract_labor_usd": 333776.0,
                },
            ),
            (
                False,
                True,
                " WHERE is_independent = TRUE",
                {
                    "hospital_count": 847,
                    "funded_facility_count": 472,
                    "unmatched_count": 375,
                    "states_with_funded_facilities": 34,
                    "award_min_usd": 500.0,
                    "award_p25_usd": 522408.0,
                    "award_median_usd": 1301534.0,
                    "award_p75_usd": 2453396.0,
                    "award_max_usd": 13438749.0,
                    "award_total_usd": 819077822.23,
                    "median_operating_margin_pct": -9.1,
                    "median_days_cash": 122.5,
                    "median_contract_labor_usd": 1315225.0,
                },
            ),
            (
                True,
                True,
                " WHERE is_cah = TRUE AND is_independent = TRUE",
                {
                    "hospital_count": 697,
                    "funded_facility_count": 390,
                    "unmatched_count": 307,
                    "states_with_funded_facilities": 33,
                    "award_min_usd": 500.0,
                    "award_p25_usd": 398022.0,
                    "award_median_usd": 1382261.0,
                    "award_p75_usd": 2410612.0,
                    "award_max_usd": 11657685.0,
                    "award_total_usd": 665830529.51,
                    "median_operating_margin_pct": -9.4,
                    "median_days_cash": 126.5,
                    "median_contract_labor_usd": 3445397.0,
                },
            ),
        ]

        for cah_only, indep_only, where_sql, expected in cohort_cases:
            rel = con.execute(build_national_sql(where_sql))
            cols = [d[0] for d in rel.description]
            row = dict(zip(cols, rel.fetchone()))
            for key, exp_val in expected.items():
                actual = row[key]
                if exp_val is None:
                    assert actual is None, f"({cah_only}, {indep_only}) {key}: expected None, got {actual}"
                elif isinstance(exp_val, float):
                    assert float(actual) == pytest.approx(exp_val, abs=0.01), f"({cah_only}, {indep_only}) {key}: {actual} vs {exp_val}"
                else:
                    assert actual == exp_val, f"({cah_only}, {indep_only}) {key}: {actual} vs {exp_val}"
            assert (
                row["award_min_usd"]
                <= row["award_p25_usd"]
                <= row["award_median_usd"]
                <= row["award_p75_usd"]
                <= row["award_max_usd"]
            )
    finally:
        con.close()


def test_pyarrow_fallback_schemas_match_duckdb_parquet_identically(
    tmp_path: pathlib.Path, built_warehouse: dict
) -> None:
    """Ensure PyArrow fallback writer produces exact identical Arrow schemas to DuckDB."""
    rows_bundle = _load_source_rows(DATA_DIR)
    pa_dir = tmp_path / "pyarrow_out"
    written = _build_pyarrow_parquets(rows_bundle, pa_dir)
    assert len(written) == 4

    for fname in (
        "rural_hospitals.parquet",
        "rhtp_award_actions.parquet",
        "rhtp_states.parquet",
        "state_signals.parquet",
    ):
        duck_tbl = pq.read_table(WAREHOUSE_DIR / fname)
        pa_tbl = pq.read_table(pa_dir / fname)
        assert pa_tbl.num_rows == duck_tbl.num_rows
        assert pa_tbl.column_names == duck_tbl.column_names
        assert pa_tbl.schema.equals(duck_tbl.schema), (
            f"Arrow schema mismatch for {fname}: PyArrow={pa_tbl.schema} vs DuckDB={duck_tbl.schema}"
        )


def test_build_warehouse_out_dir_cli_flag(tmp_path: pathlib.Path, built_warehouse: dict) -> None:
    """Verify --out-dir builds complete warehouse into an isolated directory with exact schema parity."""
    out_dir = tmp_path / "ci-warehouse"
    rc = build_warehouse_main(["--out-dir", str(out_dir)])
    assert rc == 0
    assert (out_dir / "rural_health_desk.sqlite").is_file()
    assert (out_dir / "rural_health_desk.duckdb").is_file()
    assert (out_dir / "manifest.json").is_file()
    for fname in (
        "rural_hospitals.parquet",
        "rhtp_award_actions.parquet",
        "rhtp_states.parquet",
        "state_signals.parquet",
    ):
        committed = pq.read_table(WAREHOUSE_DIR / fname)
        rebuilt = pq.read_table(out_dir / fname)
        assert committed.num_rows == rebuilt.num_rows
        assert committed.column_names == rebuilt.column_names
        assert committed.schema.equals(rebuilt.schema)


def test_weekly_release_check_diff_and_markdown(tmp_path: pathlib.Path) -> None:
    # 1. Baseline report with --previous omitted (initial release mode)
    diff_baseline = compute_release_diff(
        current_manifest_path=DATA_DIR / "release-manifest.json",
    )
    assert diff_baseline["current_release_id"] == "2026-12-26-batch7"
    assert diff_baseline["previous_release_id"] is None
    assert diff_baseline["worker_snapshot_changed"] is None
    assert all(fd["status"] == "baseline" for fd in diff_baseline["file_diffs"])
    md_base = render_markdown_report(diff_baseline)
    assert "# Weekly Release Check: 2026-12-26-batch7" in md_base
    assert "Local Data Checksum Audit:** PASS" in md_base

    # 2. Verify --current verifies its own parent directory (fail-closed on tampered copy)
    tampered_dir = tmp_path / "tampered_release"
    shutil.copytree(DATA_DIR, tampered_dir)
    # Tamper a CSV in tampered_dir while REPO_ROOT/data remains valid
    csv_path = tampered_dir / "rhtp-50-state-summary.csv"
    csv_path.write_bytes(csv_path.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Release verification failed"):
        compute_release_diff(current_manifest_path=tampered_dir / "release-manifest.json")

    # 3. Identical baseline check against current release-manifest.json
    diff_same = compute_release_diff(
        current_manifest_path=DATA_DIR / "release-manifest.json",
        previous_manifest_path=DATA_DIR / "release-manifest.json",
        data_dir=DATA_DIR,
        previous_data_dir=DATA_DIR,
    )
    assert diff_same["current_release_id"] == "2026-12-26-batch7"
    assert diff_same["worker_snapshot_changed"] is False
    assert diff_same["awards_diff"]["added_count"] == 0
    assert diff_same["awards_diff"]["removed_count"] == 0
    assert diff_same["states_diff"] == []

    # 4. Simulated prior manifest + prior CSVs to verify added award and updated state diffing
    prev_dir = tmp_path / "prev"
    prev_dir.mkdir()
    prev_manifest = json.loads((DATA_DIR / "release-manifest.json").read_text(encoding="utf-8"))
    prev_manifest["release_id"] = "2026-12-15"
    prev_manifest["counts"]["verified_award_actions"] = 1285
    prev_manifest_path = prev_dir / "release-manifest.json"
    prev_manifest_path.write_text(json.dumps(prev_manifest, indent=2), encoding="utf-8")

    # Drop the last award row to simulate 1 newly added award in current release
    awards_lines = (DATA_DIR / "rhtp-award-actions.csv").read_text(encoding="utf-8").splitlines()
    (prev_dir / "rhtp-award-actions.csv").write_text("\n".join(awards_lines[:-1]) + "\n", encoding="utf-8")

    # Modify AK Filed Subawards in prior CSV to simulate a state update
    states_text = (DATA_DIR / "rhtp-50-state-summary.csv").read_text(encoding="utf-8")
    (prev_dir / "rhtp-50-state-summary.csv").write_text(
        states_text.replace(",9,239,", ",9,230,", 1),
        encoding="utf-8",
    )

    diff_changed = compute_release_diff(
        current_manifest_path=DATA_DIR / "release-manifest.json",
        previous_manifest_path=prev_manifest_path,
        data_dir=DATA_DIR,
        previous_data_dir=prev_dir,
    )
    assert diff_changed["count_deltas"]["verified_award_actions"]["delta"] == 1
    assert diff_changed["awards_diff"]["added_count"] == 1
    assert any(s["state"] == "AK" for s in diff_changed["states_diff"])
    md_changed = render_markdown_report(diff_changed)
    assert "Added: **1**" in md_changed
    assert "**AK (Alaska):**" in md_changed


def test_mcp_configs_valid() -> None:
    expected_url = "https://api.ruralhealthdesk.com/mcp"
    expected_well_known = "https://api.ruralhealthdesk.com/.well-known/mcp.json"
    claude_cfg = json.loads((MCP_DIR / "claude-desktop.json").read_text(encoding="utf-8"))
    cursor_cfg = json.loads((MCP_DIR / "cursor-mcp.json").read_text(encoding="utf-8"))
    server_cfg = json.loads((MCP_DIR / "server.json").read_text(encoding="utf-8"))
    sh_text = (MCP_DIR / "claude-code.sh").read_text(encoding="utf-8")

    assert expected_url in json.dumps(claude_cfg)
    assert cursor_cfg["mcpServers"]["rural-health-desk"]["url"] == expected_url
    assert expected_url in sh_text

    # Top-level keys strictly conform to MCP Registry ServerDetail (2025-12-11)
    allowed_top_keys = {
        "$schema",
        "_meta",
        "description",
        "icons",
        "name",
        "packages",
        "remotes",
        "repository",
        "title",
        "version",
        "websiteUrl",
    }
    assert set(server_cfg.keys()).issubset(allowed_top_keys)
    assert server_cfg["version"] == "3.1.0"
    assert 1 <= len(server_cfg["description"]) <= 100
    assert server_cfg["remotes"][0]["type"] == "streamable-http"
    assert server_cfg["remotes"][0]["url"] == expected_url

    meta = server_cfg["_meta"]["com.ruralhealthdesk/open-data"]
    assert meta["server_id"] == "rural-health-desk-open-data"
    assert meta["endpoint"] == expected_url
    assert meta["discovery_url"] == expected_well_known
    assert meta["authentication"]["required"] is False
    assert meta["read_only"] is True
    assert meta["dataset_sha256"] == EXPECTED_WORKER_SNAPSHOT_SHA256
    assert meta["grant_deadlines_tracked"] == 95
    tool_names = [t["name"] for t in meta["tools"]]
    assert tool_names == [
        "get_hospital",
        "search_hospitals",
        "get_state_rhtp",
        "compare_hospitals",
        "list_state_signals",
        "check_procurement_rules",
        "get_state_peer_benchmark",
        "check_grant_eligibility",
        "get_national_benchmarks",
        "check_budget_shift",
        "check_admin_cap",
        "get_grant_deadlines",
        "get_cpa_pbc_checklist",
        "check_pbc_readiness",
        "match_hospital_grants",
        "get_hospital_quality_and_capital",
        "get_hospital_service_deserts_and_foundations",
        "get_rural_universe_summary",
        "search_rural_organizations",
        "get_state_rural_ecosystem",
        "get_rural_single_audit_exposure",
        "search_rural_grant_deadlines",
        "match_safety_net_org_grants",
        "get_state_rfa_brief",
        "search_grant_rulebook",
        "evaluate_grant_rulebook",
        "search_hospital_financial_stress",
        "get_hospital_stress_diagnostic",
        "get_rural_cpa_audit_market",
        "get_state_rhtp_voucher_spec",
        "compare_hospital_peer_cohort",
    ]
    assert len(meta["prompts"]) == 5
    assert len(meta["resources"]) == 7
    assert meta["verified_state_vouchers_count"] == 50
    assert meta["baseline_pending_state_vouchers_count"] == 0
    assert meta["rulebook_rules_tracked"] == 77
    stat_res = next(r for r in meta["resources"] if r["uri"] == "rhd://statutory-rules")
    assert "10%" in stat_res["description"]
    assert "CMS RHTP Program Guidance" in stat_res["description"]
    assert all(
        t["readOnlyHint"] is True
        and t["destructiveHint"] is False
        and t["idempotentHint"] is True
        and t["openWorldHint"] is False
        for t in meta["tools"]
    )


def test_zero_pii_prices_em_dashes_and_exclamations_repo_wide() -> None:
    skip_dirs = {".git", "__pycache__", ".pytest_cache", "warehouse"}
    text_exts = {".md", ".sql", ".json", ".csv", ".sh", ".py", ".txt", ".yml", ".yaml", ""}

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
            for tok in tokenize.generate_tokens(StringIO(text).readline):
                if tok.type in (tokenize.STRING, tokenize.COMMENT):
                    assert EXCLAMATION_CHAR not in tok.string, (
                        f"Exclamation mark in Python string/comment in {rel}:{tok.start[0]}"
                    )
        else:
            assert EXCLAMATION_CHAR not in text, f"Exclamation mark found in {rel}"
