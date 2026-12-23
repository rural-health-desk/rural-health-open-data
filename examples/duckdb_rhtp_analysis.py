"""Reproducible DuckDB analysis directly over committed Apache Parquet files.

Run from the repository root:
    python examples/duckdb_rhtp_analysis.py
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

import duckdb

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
WAREHOUSE_DIR = REPO_ROOT / "warehouse"


def verify_snapshot_hash() -> str:
    manifest = json.loads((DATA_DIR / "release-manifest.json").read_text(encoding="utf-8"))
    snap_bytes = (DATA_DIR / "rhd-worker-snapshot.json").read_bytes()
    actual = hashlib.sha256(snap_bytes).hexdigest()
    expected = manifest["worker_snapshot_sha256"]
    if actual != expected:
        raise ValueError(f"Snapshot SHA-256 mismatch: actual={actual} expected={expected}")
    return actual


def main() -> int:
    sha = verify_snapshot_hash()
    print(f"Verified immutable snapshot SHA-256: {sha}")

    states_pq = (WAREHOUSE_DIR / "rhtp_states.parquet").as_posix()
    hospitals_pq = (WAREHOUSE_DIR / "rural_hospitals.parquet").as_posix()
    awards_pq = (WAREHOUSE_DIR / "rhtp_award_actions.parquet").as_posix()

    con = duckdb.connect()

    print("\n1. Top 10 states by Year 2 RHTP allocation:")
    rows = con.execute(
        f"""
        SELECT state, state_name, y2_alloc_m, pct_outlaid, unspent_pct,
               awarded_hospitals_count, total_hospitals
        FROM read_parquet('{states_pq}')
        ORDER BY y2_alloc_m DESC NULLS LAST, state ASC
        LIMIT 10
        """
    ).fetchall()
    for r in rows:
        print(f"  {r[0]} {r[1]:<16} y2=${r[2]:>6.1f}M outlaid={r[3]:>4.1f}% funded={r[5]}/{r[6]}")

    print("\n2. Single Audit $1,000,000+ exposure candidates (summary):")
    sa = con.execute(
        f"""
        SELECT COUNT(*) AS hospitals_1m_plus,
               SUM(CASE WHEN is_independent = 1 THEN 1 ELSE 0 END) AS independent_1m_plus,
               ROUND(SUM(total_verified_facility_awards_usd) / 1e6, 2) AS total_usd_m
        FROM read_parquet('{hospitals_pq}')
        WHERE total_verified_facility_awards_usd >= 1000000
        """
    ).fetchone()
    print(
        f"  hospitals={sa[0]} independent={sa[1]} verified_total=${sa[2]}M "
        "(confirm aggregate fiscal-year expenditures with external CPA under 2 CFR 200.501)"
    )

    print("\n3. Top 10 unfunded independent CAHs in highest-Y2-pool states:")
    gaps = con.execute(
        f"""
        SELECT h.state, h.ccn, h.name, h.operating_margin_pct, h.days_cash, s.y2_alloc_m
        FROM read_parquet('{hospitals_pq}') h
        JOIN read_parquet('{states_pq}') s ON s.state = h.state
        WHERE h.is_independent = 1
          AND h.is_cah = 1
          AND h.total_verified_facility_awards_usd IS NULL
        ORDER BY s.y2_alloc_m DESC NULLS LAST, h.operating_margin_pct ASC NULLS LAST, h.name ASC
        LIMIT 10
        """
    ).fetchall()
    for r in gaps:
        margin = "null" if r[3] is None else f"{r[3]:+.1f}%"
        cash = "null" if r[4] is None else f"{r[4]:.1f}d"
        print(f"  {r[0]} {r[1]} {r[2]:<42} margin={margin:>7} cash={cash:>6} y2=${r[5]:.1f}M")

    print("\n4. Verified award actions provenance summary:")
    prov = con.execute(
        f"""
        SELECT COUNT(*) AS total_actions,
               SUM(CASE WHEN source_url LIKE 'https://%' THEN 1 ELSE 0 END) AS https_verified,
               SUM(CASE WHEN is_alias_entity = 1 THEN 1 ELSE 0 END) AS alias_matches
        FROM read_parquet('{awards_pq}')
        """
    ).fetchone()
    print(f"  total_actions={prov[0]} https_verified={prov[1]} alias_entity_matches={prov[2]}")

    fqhcs_pq = (DATA_DIR / "rural_fqhcs.parquet").as_posix()
    rhcs_pq = (DATA_DIR / "rural_rhcs.parquet").as_posix()
    sn_pq = (DATA_DIR / "rural_safety_net_orgs.parquet").as_posix()
    print("\n5. Expanded Rural Healthcare Safety-Net Universe (v2.0.0):")
    u_rows = con.execute(
        f"""
        SELECT 'rural_hospitals' AS cls, COUNT(*) AS orgs, COUNT(*) AS sites,
               SUM(CASE WHEN total_verified_facility_awards_usd >= 1000000 THEN 1 ELSE 0 END) AS sa_1m
        FROM read_parquet('{hospitals_pq}')
        UNION ALL
        SELECT 'fqhcs', COUNT(*), SUM(site_count), SUM(single_audit_1m_flag)
        FROM read_parquet('{fqhcs_pq}')
        UNION ALL
        SELECT 'rhcs', COUNT(*), SUM(clinic_count), SUM(single_audit_1m_flag)
        FROM read_parquet('{rhcs_pq}')
        UNION ALL
        SELECT org_type, COUNT(*), COUNT(*), SUM(single_audit_1m_flag)
        FROM read_parquet('{sn_pq}')
        GROUP BY org_type
        """
    ).fetchall()
    for r in u_rows:
        print(f"  {r[0]:<25} orgs={r[1]:>5} sites={r[2]:>6} single_audit_1m={r[3]:>4}")

    dl_pq = (DATA_DIR / "rural_grant_deadlines.parquet").as_posix()
    print("\n6. Canonical 2027 Rural Grant Deadlines (v2.1.0):")
    dl_summary = con.execute(
        f"""
        SELECT program_scope,
               COUNT(*) AS total,
               SUM(CASE WHEN status = 'open_confirmed' THEN 1 ELSE 0 END) AS open_confirmed,
               SUM(CASE WHEN status = 'rolling_2027' THEN 1 ELSE 0 END) AS rolling_2027,
               SUM(CASE WHEN status = 'forecast_2027' THEN 1 ELSE 0 END) AS forecast_2027
        FROM read_parquet('{dl_pq}')
        GROUP BY program_scope
        ORDER BY program_scope DESC
        """
    ).fetchall()
    for r in dl_summary:
        print(f"  {r[0]:<16} total={r[1]:>3} open_confirmed={r[2]:>2} rolling_2027={r[3]:>2} forecast_2027={r[4]:>2}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
