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

CANONICAL_MCP_URL = "https://api.ruralhealthdesk.com/mcp"
EXPECTED_SHA = "c0010bacbd4da33cb291c2e3b52d70385922d5d45015363666073fb339c5d7a1"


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
    assert oa["info"]["version"] == "3.1.0"
    assert len(oa["paths"]) == 45
    assert oa["servers"][0]["url"] == "https://api.ruralhealthdesk.com"
    for route in (
        "/v1/health",
        "/v1/stress-index",
        "/v1/hospitals/{ccn}/stress",
        "/v1/cpa-market",
        "/v1/state-vouchers",
        "/v1/state-vouchers/{state}",
        "/v1/benchmarks/peer-cohort/{ccn}",
        "/v1/rulebook",
        "/v1/rulebook/evaluate",
        "/v1/deadlines",
        "/v1/organizations/{id}/match-grants",
        "/v1/states/{code}/rfa-brief",
        "/v1/universe/summary",
        "/v1/organizations",
        "/v1/organizations/audit-exposure",
        "/v1/states/{code}/ecosystem",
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
    assert server["version"] == "3.1.0"
    assert meta["api_version"] == "3.1.0"
    assert meta["dataset_sha256"] == EXPECTED_SHA
    assert len(meta["universe_sha256"]) == 64
    assert len(meta["deadlines_sha256"]) == 64
    assert len(meta["rulebook_sha256"]) == 64
    assert len(meta["stress_index_sha256"]) == 64
    assert len(meta["cpa_market_sha256"]) == 64
    assert len(meta["state_vouchers_sha256"]) == 64
    assert meta["stress_hospitals_count"] == 1838
    assert meta["cpa_firms_tracked"] == 117
    assert meta["state_vouchers_count"] == 50
    assert meta["verified_state_vouchers_count"] == 50
    assert meta["baseline_pending_state_vouchers_count"] == 0
    assert meta["rulebook_rules_tracked"] == 77
    assert len(meta["grant_calendar_sha256"]) == 64
    assert len(meta["pbc_crosswalk_sha256"]) == 64
    assert meta["grant_deadlines_tracked"] == 95
    assert len(meta["tools"]) == 31
    assert len(meta["prompts"]) == 5
    assert len(meta["resources"]) == 7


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
        "09_state_rural_safety_net_ecosystem.sql",
        "10_cross_universe_single_audit_1m.sql",
        "11_open_2027_rural_grant_deadlines.sql",
    ],
)
def test_all_eight_sql_queries_run_in_sqlite_and_duckdb(sql_name: str) -> None:
    sql_text = (QUERIES_DIR / sql_name).read_text(encoding="utf-8")

    cols, sqlite_rows = execute_local_sql(sql_text)
    assert len(cols) >= 4
    assert len(sqlite_rows) > 0, f"{sql_name} returned 0 rows in SQLite"

    con = duckdb.connect()
    for tbl in (
        "rural_hospitals",
        "rhtp_award_actions",
        "rhtp_states",
        "state_signals",
        "rural_fqhcs",
        "rural_rhcs",
        "rural_safety_net_orgs",
        "rural_grant_deadlines",
    ):
        pq_path = (WAREHOUSE_DIR / f"{tbl}.parquet").as_posix()
        con.execute(f"CREATE VIEW {tbl} AS SELECT * FROM read_parquet('{pq_path}')")
    con.execute(
        """
        CREATE VIEW rural_safety_net_universe AS
        SELECT ccn AS org_key, name AS organization_name, 'rural_hospital' AS org_type,
               state, city AS primary_city, 1 AS site_count,
               verified_facility_award_count AS verified_award_count,
               total_verified_facility_awards_usd AS total_disclosed_award_usd,
               CASE WHEN total_verified_facility_awards_usd >= 1000000 THEN 1 ELSE 0 END AS single_audit_1m_flag
        FROM rural_hospitals
        UNION ALL
        SELECT org_key, organization_name, 'fqhc', state, primary_city, site_count,
               verified_award_count, total_disclosed_award_usd, single_audit_1m_flag
        FROM rural_fqhcs
        UNION ALL
        SELECT org_key, organization_name, 'rhc', state, primary_city, clinic_count,
               verified_award_count, total_disclosed_award_usd, single_audit_1m_flag
        FROM rural_rhcs
        UNION ALL
        SELECT org_key, organization_name, org_type, state, primary_city, 1,
               verified_award_count, total_disclosed_award_usd, single_audit_1m_flag
        FROM rural_safety_net_orgs
        """
    )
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
    assert payload["api_version"] == "3.1.0"
    assert payload["openapi_paths"] == 45
    assert payload["mcp_tools"] == 31
    assert payload["mcp_resources"] == 7
    assert payload["rulebook_rules_tracked"] == 77
    assert payload["verified_state_vouchers_count"] == 50
    assert payload["mcp_prompts"] == 5

    res_duck = subprocess.run(
        [sys.executable, str(EXAMPLES_DIR / "duckdb_rhtp_analysis.py")],
        capture_output=True,
        text=True,
        check=True,
    )
    assert EXPECTED_SHA in res_duck.stdout
    assert "total_actions=1286" in res_duck.stdout
    assert "state_rhtp" in res_duck.stdout
    assert "federal_nofo" in res_duck.stdout


def test_institutional_docs_completeness_and_hygiene() -> None:
    for doc_name in ("README.md", "DATA_DICTIONARY.md", "METHODOLOGY.md", "CHANGELOG.md"):
        doc_path = REPO_ROOT / doc_name
        assert doc_path.is_file(), f"Missing {doc_name}"
        text = doc_path.read_text(encoding="utf-8")
        assert "200.501(h)" not in text.lower(), f"Obsolete 200.501(h) in {doc_name}"
        assert "glenview" not in text.lower(), f"Location tag in {doc_name}"
        assert "san antonio" not in text.lower(), f"Location tag in {doc_name}"
        assert "3.1.0" in text, f"{doc_name} missing 3.1.0 reference"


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


def test_v200_rural_safety_net_universe_parquets_manifest_and_zero_pii() -> None:
    import hashlib
    import pyarrow.parquet as pq

    data_dir = REPO_ROOT / "data"
    u_manifest_path = data_dir / "rural-universe-manifest.json"
    u_summary_path = data_dir / "rural_universe_summary.json"
    assert u_manifest_path.is_file() and u_summary_path.is_file()

    u_manifest = json.loads(u_manifest_path.read_text(encoding="utf-8"))
    u_summary = json.loads(u_summary_path.read_text(encoding="utf-8"))
    assert u_manifest["schema_version"] == "2.0.0"
    assert u_manifest["hospital_worker_snapshot_sha256"] == EXPECTED_SHA
    assert u_manifest["universe_sha256"] == u_summary["universe_sha256"]
    assert u_summary["national_totals"]["total_organizations"] == 6816
    assert u_summary["national_totals"]["total_facilities_and_sites"] == 19542
    assert u_summary["national_totals"]["total_single_audit_1m_organizations"] == 2159

    for rel_path, meta in u_manifest["files"].items():
        fp = REPO_ROOT / rel_path
        assert fp.is_file(), f"Missing universe file {rel_path}"
        raw = fp.read_bytes()
        assert len(raw) == meta["bytes"], f"Byte mismatch on {rel_path}"
        assert hashlib.sha256(raw).hexdigest() == meta["sha256"], f"SHA mismatch on {rel_path}"

    expected_parquets = {
        "rural_fqhcs.parquet": (1542, 17, "org_key"),
        "rural_rhcs.parquet": (2449, 20, "org_key"),
        "rural_safety_net_orgs.parquet": (986, 18, "org_key"),
    }
    con = duckdb.connect()
    forbidden_cols = {"email", "contact_email", "ceo_name", "cfo_name", "officer_name", "phone", "suppressed_reg074"}

    for fname, (exp_rows, exp_cols, pk) in expected_parquets.items():
        dp = data_dir / fname
        wp = WAREHOUSE_DIR / fname
        assert dp.is_file() and wp.is_file()
        dtbl = pq.read_table(dp)
        wtbl = pq.read_table(wp)
        assert dtbl.num_rows == exp_rows == wtbl.num_rows
        assert len(dtbl.column_names) == exp_cols == len(wtbl.column_names)
        assert [(f.name, f.type) for f in dtbl.schema] == [(f.name, f.type) for f in wtbl.schema]
        assert pk in dtbl.column_names
        assert forbidden_cols.isdisjoint({c.lower() for c in dtbl.column_names})
        rows_json = json.dumps(dtbl.to_pylist(), ensure_ascii=False)
        assert "@" not in rows_json, f"Email indicator leaked in {fname}"
        assert "\u2014" not in rows_json, f"Em dash leaked in {fname}"
        assert "reg074" not in rows_json.lower(), f"Internal suppression token leaked in {fname}"
        dk_rows = con.execute(f"SELECT COUNT(*) FROM read_parquet('{dp.as_posix()}')").fetchone()[0]
        assert dk_rows == exp_rows

    # Verify honest NULL convention on unmatched FQHCs and RHCs (never coerced to 0)
    for fname in ("rural_fqhcs.parquet", "rural_rhcs.parquet"):
        dp = (data_dir / fname).as_posix()
        unmatched, nulls, zeros = con.execute(
            f"SELECT COUNT(*), SUM(CASE WHEN total_disclosed_award_usd IS NULL THEN 1 ELSE 0 END), "
            f"SUM(CASE WHEN total_disclosed_award_usd = 0 THEN 1 ELSE 0 END) "
            f"FROM read_parquet('{dp}') WHERE verified_award_count = 0"
        ).fetchone()
        assert unmatched == nulls and zeros == 0, f"{fname} violated honest NULL rule: {(unmatched, nulls, zeros)}"

    # Verify RHC clinic_model taxonomy and Safety-Net 4-class taxonomy
    rhc_models = {
        r[0]
        for r in con.execute(
            f"SELECT DISTINCT clinic_model FROM read_parquet('{(data_dir / 'rural_rhcs.parquet').as_posix()}')"
        ).fetchall()
    }
    assert rhc_models == {"provider_based", "independent_or_group"}
    sn_types = {
        r[0]
        for r in con.execute(
            f"SELECT DISTINCT org_type FROM read_parquet('{(data_dir / 'rural_safety_net_orgs.parquet').as_posix()}')"
        ).fetchall()
    }
    assert sn_types == {
        "behavioral_health_cmhc",
        "county_public_health",
        "rural_ems_fire_medical",
        "tribal_ihs_health",
    }


def test_v210_rural_grant_deadlines_parquet_manifest_and_hygiene() -> None:
    import hashlib
    import pyarrow.parquet as pq

    data_dir = REPO_ROOT / "data"
    m_path = data_dir / "rural-grant-deadlines-manifest.json"
    j_path = data_dir / "rural-grant-deadlines-v1.json"
    dp = data_dir / "rural_grant_deadlines.parquet"
    wp = WAREHOUSE_DIR / "rural_grant_deadlines.parquet"
    assert m_path.is_file() and j_path.is_file() and dp.is_file() and wp.is_file()

    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "2.1.0"
    assert manifest["release_id"] == "2026-12-23-deadlines-v1"
    assert manifest["counts"]["total_deadlines"] == 95
    assert manifest["counts"]["state_rhtp"] == 54
    assert manifest["counts"]["federal_nofo"] == 41
    assert manifest["counts"]["states_covered"] == 50

    for rel_path, meta in manifest["files"].items():
        fp = REPO_ROOT / rel_path
        assert fp.is_file(), f"Missing deadlines file {rel_path}"
        raw = fp.read_bytes()
        assert len(raw) == meta["bytes"], f"Byte mismatch on {rel_path}"
        assert hashlib.sha256(raw).hexdigest() == meta["sha256"], f"SHA mismatch on {rel_path}"

    dtbl = pq.read_table(dp)
    wtbl = pq.read_table(wp)
    assert dtbl.num_rows == 95 == wtbl.num_rows
    assert len(dtbl.column_names) == 13 == len(wtbl.column_names)
    assert [(f.name, f.type) for f in dtbl.schema] == [(f.name, f.type) for f in wtbl.schema]

    rows = dtbl.to_pylist()
    allowed_org_types = {
        "rural_hospital",
        "fqhc",
        "rhc",
        "behavioral_health_cmhc",
        "county_public_health",
        "rural_ems_fire_medical",
        "tribal_ihs_health",
    }
    state_rhtp_states = set()
    for row in rows:
        assert row["program_scope"] in {"state_rhtp", "federal_nofo"}
        assert row["status"] in {"open_confirmed", "forecast_2027", "rolling_2027"}
        cd = row["close_date"]
        assert cd == "" or cd >= "2026-12-23", f"Expired close_date in {row['deadline_id']}: {cd}"
        assert row["source_url"].startswith("https://"), f"Non-HTTPS URL in {row['deadline_id']}"
        if row["program_scope"] == "federal_nofo":
            assert ".gov" in row["source_url"].lower(), f"Non-.gov federal URL in {row['deadline_id']}"
        else:
            state_rhtp_states.add(row["state_code"])
        org_parts = [p for p in row["eligible_org_types"].split("|") if p]
        assert org_parts and set(org_parts).issubset(allowed_org_types)

    assert len(state_rhtp_states) == 50

    rows_json = json.dumps(rows, ensure_ascii=False)
    assert "@" not in rows_json
    assert "\u2014" not in rows_json
    assert "--" not in rows_json
    assert chr(33) not in rows_json
    assert "reg074" not in rows_json.lower()

    con = duckdb.connect()
    dk_rows = con.execute(f"SELECT COUNT(*) FROM read_parquet('{dp.as_posix()}')").fetchone()[0]
    assert dk_rows == 95


def test_v310_intelligence_parquets_manifest_and_hygiene() -> None:
    import hashlib
    import re
    import pyarrow.parquet as pq

    data_dir = REPO_ROOT / "data"
    m_path = data_dir / "v3-intelligence-manifest.json"
    assert m_path.is_file()
    manifest = json.loads(m_path.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "3.1.0"
    assert manifest["core_worker_snapshot_sha256"] == EXPECTED_SHA
    assert manifest["counts"] == {
        "active_stress_hospitals": 1838,
        "canonical_cpa_firms": 117,
        "state_vouchers_total": 50,
        "state_vouchers_verified": 50,
        "state_vouchers_baseline_pending": 0,
    }

    for rel_path, meta in manifest["files"].items():
        fp = REPO_ROOT / rel_path
        assert fp.is_file(), f"Missing v3.1.0 Parquet {rel_path}"
        raw = fp.read_bytes()
        assert len(raw) == meta["bytes"], f"Byte mismatch on {rel_path}"
        assert hashlib.sha256(raw).hexdigest() == meta["sha256"], f"SHA mismatch on {rel_path}"

    phone_re = re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")
    con = duckdb.connect()

    # 1. hospital_financial_stress_v1.parquet: 1,838 rows, 0 Mobridge/431325, 0 negative DCOH
    for root_dir in (data_dir, WAREHOUSE_DIR):
        sp = root_dir / "hospital_financial_stress_v1.parquet"
        assert sp.is_file()
        stbl = pq.read_table(sp)
        assert stbl.num_rows == 1838
        assert len(stbl.column_names) == 52
    st_dp = data_dir / "hospital_financial_stress_v1.parquet"
    st_wp = WAREHOUSE_DIR / "hospital_financial_stress_v1.parquet"
    assert [(f.name, f.type) for f in pq.read_table(st_dp).schema] == [
        (f.name, f.type) for f in pq.read_table(st_wp).schema
    ]
    st_rows = pq.read_table(st_dp).to_pylist()
    st_blob = json.dumps(st_rows, ensure_ascii=False)
    assert "431325" not in st_blob
    assert "mobridge" not in st_blob.lower()
    assert "@" not in st_blob
    assert "\u2014" not in st_blob
    assert chr(33) not in st_blob
    assert "<=" not in st_blob and ">=" not in st_blob
    assert phone_re.search(st_blob) is None
    neg_dcoh = con.execute(
        f"SELECT COUNT(*) FROM read_parquet('{st_dp.as_posix()}') WHERE days_cash_on_hand < 0"
    ).fetchone()[0]
    assert neg_dcoh == 0

    # 2. rural_cpa_audit_market_v1.parquet: 117 firms, 0 @, 0 phone numbers, zero partner PII
    for root_dir in (data_dir, WAREHOUSE_DIR):
        cp = root_dir / "rural_cpa_audit_market_v1.parquet"
        assert cp.is_file()
        ctbl = pq.read_table(cp)
        assert ctbl.num_rows == 117
        assert len(ctbl.column_names) == 21
    cp_dp = data_dir / "rural_cpa_audit_market_v1.parquet"
    cp_wp = WAREHOUSE_DIR / "rural_cpa_audit_market_v1.parquet"
    assert [(f.name, f.type) for f in pq.read_table(cp_dp).schema] == [
        (f.name, f.type) for f in pq.read_table(cp_wp).schema
    ]
    cpa_rows = pq.read_table(cp_dp).to_pylist()
    assert cpa_rows[0]["cpa_firm"] == "Eide Bailly LLP"
    cpa_blob = json.dumps(cpa_rows, ensure_ascii=False)
    assert "@" not in cpa_blob
    assert phone_re.search(cpa_blob) is None
    assert "431325" not in cpa_blob
    assert "mobridge" not in cpa_blob.lower()
    assert "\u2014" not in cpa_blob
    assert chr(33) not in cpa_blob
    assert "<=" not in cpa_blob and ">=" not in cpa_blob

    # 3. state_rhtp_vouchers_50of50_v1.parquet: 50/50 verified states, 0 baseline_pending
    for root_dir in (data_dir, WAREHOUSE_DIR):
        vp = root_dir / "state_rhtp_vouchers_50of50_v1.parquet"
        assert vp.is_file()
        vtbl = pq.read_table(vp)
        assert vtbl.num_rows == 50
        assert len(vtbl.column_names) == 27
    vp_dp = data_dir / "state_rhtp_vouchers_50of50_v1.parquet"
    vp_wp = WAREHOUSE_DIR / "state_rhtp_vouchers_50of50_v1.parquet"
    assert [(f.name, f.type) for f in pq.read_table(vp_dp).schema] == [
        (f.name, f.type) for f in pq.read_table(vp_wp).schema
    ]
    v_rows = pq.read_table(vp_dp).to_pylist()
    v_by_st = {r["state_code"]: r for r in v_rows}
    assert len(v_by_st) == 50
    assert all(r["verification_status"] == "verified" for r in v_rows)
    assert sum(1 for r in v_rows if r["verification_wave"] == "wave3_verified") == 13
    assert v_by_st["SC"]["admin_cap_subrecipient_pct"] == 0.0
    assert v_by_st["SC"]["indirect_allowed"] == 0
    assert "$1,000" in v_by_st["OH"]["capital_exclusions"]
    assert v_by_st["FL"]["admin_cap_subrecipient_pct"] == 3.0
    assert v_by_st["MD"]["admin_cap_subrecipient_pct"] == 8.5
    assert v_by_st["MA"]["admin_cap_subrecipient_pct"] == 10.0
    assert v_by_st["CA"]["admin_cap_subrecipient_pct"] == 10.0
    v_blob = json.dumps(v_rows, ensure_ascii=False)
    assert "@" not in v_blob
    assert phone_re.search(v_blob) is None
    assert "431325" not in v_blob
    assert "mobridge" not in v_blob.lower()
    assert "\u2014" not in v_blob
    assert chr(33) not in v_blob
    assert "<=" not in v_blob and ">=" not in v_blob

    # 4. Committed warehouse contains all 14 ZSTD Parquet tables (and manifest matches when built)
    committed_parquets = sorted(p.name for p in WAREHOUSE_DIR.glob("*.parquet"))
    assert len(committed_parquets) == 14
    wh_manifest_path = WAREHOUSE_DIR / "manifest.json"
    if wh_manifest_path.is_file():
        wh_manifest = json.loads(wh_manifest_path.read_text(encoding="utf-8"))
        parquet_keys = [k for k in wh_manifest["files"] if k.endswith(".parquet")]
        assert len(parquet_keys) == 14


def test_zero_stale_workers_dev_urls() -> None:
    forbidden = "jbrilliant97" + ".workers.dev"
    exts = {".md", ".json", ".py", ".sh", ".sql", ".txt", ".yml", ".yaml", ".toml"}
    hits: list[str] = []
    for p in REPO_ROOT.rglob("*"):
        if not p.is_file() or any(part in {".git", "__pycache__", ".pytest_cache"} for part in p.parts):
            continue
        if p.suffix.lower() not in exts:
            continue
        if forbidden in p.read_text(encoding="utf-8", errors="ignore"):
            hits.append(str(p.relative_to(REPO_ROOT)))
    assert hits == [], f"Stale workers.dev URLs found: {hits}"
