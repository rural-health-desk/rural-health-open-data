"""Build local SQLite (and optional DuckDB / Parquet) warehouse from verified data/.

Always builds warehouse/rural_health_desk.sqlite using the Python standard
library so the toolkit runs cleanly with zero third-party dependencies.
When duckdb or pyarrow is installed, also builds Parquet tables and a native
DuckDB database file (warehouse/rural_health_desk.duckdb).
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import importlib.util
import json
import os
import pathlib
import sqlite3
import sys
from typing import Any

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from sync_release import sha256_file, verify_release_dir

REPO_ROOT = SCRIPTS_DIR.parent
DATA_DIR = REPO_ROOT / "data"
WAREHOUSE_DIR = REPO_ROOT / "warehouse"
DUCKDB_SQL_PATH = SCRIPTS_DIR / "build_duckdb.sql"


def _parse_bool_int(val: Any) -> int:
    if isinstance(val, bool):
        return 1 if val else 0
    s = str(val or "").strip().lower()
    return 1 if s in ("true", "1", "yes", "t") else 0


def _parse_int_or_none(val: Any) -> int | None:
    s = str(val or "").strip()
    if not s:
        return None
    return int(round(float(s)))


def _parse_float_or_none(val: Any) -> float | None:
    s = str(val or "").strip()
    if not s:
        return None
    return float(s)


def _extract_slug(profile_url: str) -> str:
    cleaned = (profile_url or "").strip().rstrip("/")
    if not cleaned:
        return ""
    return cleaned.split("/")[-1]


def _load_source_rows(data_dir: pathlib.Path) -> dict[str, Any]:
    manifest = json.loads((data_dir / "release-manifest.json").read_text(encoding="utf-8"))
    signals_doc = json.loads((data_dir / "state-signals.json").read_text(encoding="utf-8"))

    with (data_dir / "rhtp-50-state-summary.csv").open("r", encoding="utf-8-sig", newline="") as f:
        states_csv = list(csv.DictReader(f))
    with (data_dir / "rural-hospitals-benchmark.csv").open("r", encoding="utf-8-sig", newline="") as f:
        hospitals_csv = list(csv.DictReader(f))
    with (data_dir / "rhtp-award-actions.csv").open("r", encoding="utf-8-sig", newline="") as f:
        awards_csv = list(csv.DictReader(f))

    sig_by_state = {s["state"]: s for s in signals_doc.get("states", [])}
    award_counts_by_state: dict[str, int] = {}
    for row in awards_csv:
        st = (row.get("state") or "").strip().upper()
        award_counts_by_state[st] = award_counts_by_state.get(st, 0) + 1

    state_rows: list[dict[str, Any]] = []
    for row in states_csv:
        code = row["Code"].strip().upper()
        sig_state = sig_by_state.get(code, {})
        pct_outlaid = _parse_float_or_none(row["Share Outlaid (%)"]) or 0.0
        unspent_pct = sig_state.get("unspent_pct")
        if unspent_pct is None:
            unspent_pct = round(100.0 - pct_outlaid, 1)
        state_rows.append(
            {
                "state": code,
                "state_name": row["State"].strip(),
                "slug": (sig_state.get("slug") or row["State"].strip().lower().replace(" ", "-")),
                "lead_agency": row["Administering Agency"].strip(),
                "y1_alloc_m": _parse_float_or_none(row["Year 1 Allocation ($M)"]),
                "y2_alloc_m": _parse_float_or_none(row["Year 2 Allocation ($M)"]),
                "usa_oblig_m": _parse_float_or_none(row["Federal Obligated ($M)"]),
                "usa_outlay_m": _parse_float_or_none(row["Federal Outlaid ($M)"]),
                "pct_outlaid": pct_outlaid,
                "unspent_pct": float(unspent_pct),
                "filed_subawards": _parse_int_or_none(row.get("Filed Subawards")) if row.get("Filed Subawards") is not None else award_counts_by_state.get(code, 0),
                "total_hospitals": _parse_int_or_none(row["Tracked Rural Hospitals"]) or 0,
                "independent_hospitals": _parse_int_or_none(row["Independent Rural Hospitals"]) or 0,
                "awarded_hospitals_count": _parse_int_or_none(row["Hospitals with Verified Awards"]) or 0,
                "spend_deadline": sig_state.get("spend_deadline") or "",
                "spend_window": row["Spend Window"].strip(),
                "portal_url": row["Portal URL"].strip(),
            }
        )

    hospital_rows: list[dict[str, Any]] = []
    for row in hospitals_csv:
        award_cnt = _parse_int_or_none(row["verified_facility_award_count"]) or 0
        total_awd = _parse_float_or_none(row["total_verified_facility_awards_usd"])
        cms_fy = (row.get("cms_fy") or "").strip()
        hospital_rows.append(
            {
                "ccn": row["ccn"].strip(),
                "slug": (row.get("slug") or "").strip() or _extract_slug(row.get("profile_url", "")),
                "name": row["name"].strip(),
                "city": row["city"].strip(),
                "county": row["county"].strip(),
                "state": row["state"].strip().upper(),
                "hospital_type": row["hospital_type"].strip(),
                "is_cah": _parse_bool_int(row["is_cah"]),
                "is_independent": _parse_bool_int(row["is_independent"]),
                "ownership": row["ownership"].strip(),
                "beds": _parse_int_or_none(row["beds"]),
                "ftes": _parse_float_or_none(row["ftes"]),
                "cms_fy": cms_fy or None,
                "fy_short": cms_fy or None,
                "net_patient_rev_usd": _parse_float_or_none(row["net_patient_rev_usd"]),
                "operating_margin_pct": _parse_float_or_none(row["operating_margin_pct"]),
                "days_cash": _parse_float_or_none(row["days_cash"]),
                "contract_labor_usd": _parse_float_or_none(row["contract_labor_usd"]),
                "ed_transfer_min": _parse_float_or_none(row["ed_transfer_min"]),
                "ehr_vendor": (row.get("ehr_vendor") or "").strip() or None,
                "hpsa_pc_score": _parse_float_or_none(row["hpsa_pc_score"]),
                "hpsa_mh_score": _parse_float_or_none(row["hpsa_mh_score"]),
                "mua_designated": _parse_bool_int(row["mua_designated"]),
                "birthing_friendly": _parse_bool_int(row["birthing_friendly"]),
                "award_status_label": row["award_status_label"].strip(),
                "has_facility_award": 1 if award_cnt > 0 else 0,
                "verified_facility_award_count": award_cnt,
                "total_verified_facility_awards_usd": total_awd,
                "total_verified_awards_usd": total_awd,
                "profile_url": row["profile_url"].strip(),
            }
        )

    award_rows: list[dict[str, Any]] = []
    for row in awards_csv:
        award_rows.append(
            {
                "award_id": row["award_id"].strip(),
                "ccn": row["ccn"].strip(),
                "hospital_name": row["hospital_name"].strip(),
                "state": row["state"].strip().upper(),
                "is_independent": _parse_bool_int(row["is_independent"]),
                "named_recipient": row["named_recipient"].strip(),
                "is_alias_entity": _parse_bool_int(row["is_alias_entity"]),
                "is_system_award": _parse_bool_int(row["is_system_award"]),
                "program_label": row["program_label"].strip(),
                "record_type": row["record_type"].strip(),
                "amount_usd": _parse_float_or_none(row["amount_usd"]) or 0.0,
                "award_date": (row.get("award_date") or "").strip() or None,
                "spend_by": (row.get("spend_by") or "").strip() or None,
                "spend_by_verified": _parse_bool_int(row["spend_by_verified"]),
                "verification_status": row["verification_status"].strip(),
                "match_basis": row["match_basis"].strip(),
                "source_url": row["source_url"].strip(),
                "source_label": row["source_label"].strip(),
                "checked_date": row["checked_date"].strip(),
                "profile_url": row["profile_url"].strip(),
            }
        )

    signal_rows: list[dict[str, Any]] = []
    for st_obj in signals_doc.get("states", []):
        st_code = st_obj.get("state", "")
        st_name = st_obj.get("state_name", "")
        lead_agency = st_obj.get("lead_agency", "")
        for sig in st_obj.get("signals", []):
            signal_rows.append(
                {
                    "signal_id": sig.get("signal_id", ""),
                    "state": sig.get("state", st_code),
                    "state_name": st_name,
                    "category": sig.get("category", ""),
                    "as_of_date": sig.get("effective_date", signals_doc.get("as_of_date", "")),
                    "lead_agency": lead_agency,
                    "headline": sig.get("headline", ""),
                    "summary": sig.get("detail", ""),
                    "rule_id": sig.get("rule_id", ""),
                    "source_url": sig.get("source_url", ""),
                }
            )

    fqhc_rows: list[dict[str, Any]] = []
    rhc_rows: list[dict[str, Any]] = []
    safety_net_rows: list[dict[str, Any]] = []
    grant_deadline_rows: list[dict[str, Any]] = []
    rulebook_rows: list[dict[str, Any]] = []
    stress_rows: list[dict[str, Any]] = []
    cpa_market_rows: list[dict[str, Any]] = []
    state_voucher_rows: list[dict[str, Any]] = []
    if importlib.util.find_spec("pyarrow") is not None:
        import pyarrow.parquet as pq  # type: ignore

        for fname, target in (
            ("rural_fqhcs.parquet", fqhc_rows),
            ("rural_rhcs.parquet", rhc_rows),
            ("rural_safety_net_orgs.parquet", safety_net_rows),
            ("rural_grant_deadlines.parquet", grant_deadline_rows),
            ("rural_grant_rulebook.parquet", rulebook_rows),
            ("hospital_financial_stress_v1.parquet", stress_rows),
            ("rural_cpa_audit_market_v1.parquet", cpa_market_rows),
            ("state_rhtp_vouchers_50of50_v1.parquet", state_voucher_rows),
        ):
            fp = data_dir / fname
            if fp.is_file():
                target.extend(pq.read_table(fp).to_pylist())

    return {
        "manifest": manifest,
        "rhtp_states": state_rows,
        "rural_hospitals": hospital_rows,
        "rhtp_award_actions": award_rows,
        "state_signals": signal_rows,
        "rural_fqhcs": fqhc_rows,
        "rural_rhcs": rhc_rows,
        "rural_safety_net_orgs": safety_net_rows,
        "rural_grant_deadlines": grant_deadline_rows,
        "rural_grant_rulebook": rulebook_rows,
        "hospital_financial_stress_v1": stress_rows,
        "rural_cpa_audit_market_v1": cpa_market_rows,
        "state_rhtp_vouchers_50of50_v1": state_voucher_rows,
    }


def _build_sqlite(rows_bundle: dict[str, Any], manifest_sha: str, db_path: pathlib.Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = db_path.with_suffix(".sqlite.tmp")
    if tmp_path.exists():
        tmp_path.unlink()

    con = sqlite3.connect(str(tmp_path))
    try:
        cur = con.cursor()
        cur.executescript(
            """
            CREATE TABLE release_meta (
                release_id TEXT PRIMARY KEY,
                generated_at TEXT NOT NULL,
                schema_version TEXT NOT NULL,
                license_data TEXT NOT NULL,
                license_code TEXT NOT NULL,
                manifest_sha256 TEXT NOT NULL,
                worker_snapshot_sha256 TEXT NOT NULL,
                notice TEXT NOT NULL
            );

            CREATE TABLE rhtp_states (
                state TEXT PRIMARY KEY,
                state_name TEXT NOT NULL,
                slug TEXT NOT NULL,
                lead_agency TEXT NOT NULL,
                y1_alloc_m REAL,
                y2_alloc_m REAL,
                usa_oblig_m REAL,
                usa_outlay_m REAL,
                pct_outlaid REAL,
                unspent_pct REAL,
                filed_subawards INTEGER NOT NULL,
                total_hospitals INTEGER NOT NULL,
                independent_hospitals INTEGER NOT NULL,
                awarded_hospitals_count INTEGER NOT NULL,
                spend_deadline TEXT,
                spend_window TEXT,
                portal_url TEXT
            );

            CREATE VIEW states_rhtp AS SELECT * FROM rhtp_states;

            CREATE VIEW rhtp_states_csv AS
            SELECT
                state_name AS "State",
                state AS "Code",
                lead_agency AS "Administering Agency",
                y1_alloc_m AS "Year 1 Allocation ($M)",
                y2_alloc_m AS "Year 2 Allocation ($M)",
                usa_oblig_m AS "Federal Obligated ($M)",
                usa_outlay_m AS "Federal Outlaid ($M)",
                pct_outlaid AS "Share Outlaid (%)",
                total_hospitals AS "Tracked Rural Hospitals",
                independent_hospitals AS "Independent Rural Hospitals",
                awarded_hospitals_count AS "Hospitals with Verified Awards",
                filed_subawards AS "Filed Subawards",
                spend_window AS "Spend Window",
                portal_url AS "Portal URL"
            FROM rhtp_states;

            CREATE TABLE rural_hospitals (
                ccn TEXT PRIMARY KEY,
                slug TEXT NOT NULL,
                name TEXT NOT NULL,
                city TEXT NOT NULL,
                county TEXT NOT NULL,
                state TEXT NOT NULL,
                hospital_type TEXT NOT NULL,
                is_cah INTEGER NOT NULL,
                is_independent INTEGER NOT NULL,
                ownership TEXT NOT NULL,
                beds INTEGER,
                ftes REAL,
                cms_fy TEXT,
                fy_short TEXT,
                net_patient_rev_usd REAL,
                operating_margin_pct REAL,
                days_cash REAL,
                contract_labor_usd REAL,
                ed_transfer_min REAL,
                ehr_vendor TEXT,
                hpsa_pc_score REAL,
                hpsa_mh_score REAL,
                mua_designated INTEGER NOT NULL,
                birthing_friendly INTEGER NOT NULL,
                award_status_label TEXT NOT NULL,
                has_facility_award INTEGER NOT NULL,
                verified_facility_award_count INTEGER NOT NULL,
                total_verified_facility_awards_usd REAL,
                total_verified_awards_usd REAL,
                profile_url TEXT NOT NULL
            );

            CREATE TABLE rhtp_award_actions (
                award_id TEXT PRIMARY KEY,
                ccn TEXT NOT NULL,
                hospital_name TEXT NOT NULL,
                state TEXT NOT NULL,
                is_independent INTEGER NOT NULL,
                named_recipient TEXT NOT NULL,
                is_alias_entity INTEGER NOT NULL,
                is_system_award INTEGER NOT NULL,
                program_label TEXT NOT NULL,
                record_type TEXT NOT NULL,
                amount_usd REAL NOT NULL,
                award_date TEXT,
                spend_by TEXT,
                spend_by_verified INTEGER NOT NULL,
                verification_status TEXT NOT NULL,
                match_basis TEXT NOT NULL,
                source_url TEXT NOT NULL,
                source_label TEXT NOT NULL,
                checked_date TEXT NOT NULL,
                profile_url TEXT NOT NULL
            );

            CREATE TABLE state_signals (
                signal_id TEXT PRIMARY KEY,
                state TEXT NOT NULL,
                state_name TEXT NOT NULL,
                category TEXT NOT NULL,
                as_of_date TEXT NOT NULL,
                lead_agency TEXT NOT NULL,
                headline TEXT NOT NULL,
                summary TEXT NOT NULL,
                rule_id TEXT NOT NULL,
                source_url TEXT NOT NULL
            );

            CREATE TABLE rural_fqhcs (
                org_key TEXT PRIMARY KEY,
                organization_name TEXT NOT NULL,
                state TEXT NOT NULL,
                primary_city TEXT NOT NULL,
                site_count INTEGER NOT NULL,
                states_served TEXT NOT NULL,
                sample_ccn TEXT,
                sample_npi TEXT,
                verified_award_count INTEGER NOT NULL,
                total_disclosed_award_usd REAL,
                latest_award_date TEXT,
                has_rhtp_award INTEGER NOT NULL,
                has_hrsa_award INTEGER NOT NULL,
                has_usda_award INTEGER NOT NULL,
                programs_summary TEXT,
                single_audit_1m_flag INTEGER NOT NULL,
                source_url TEXT NOT NULL
            );

            CREATE TABLE rural_rhcs (
                org_key TEXT PRIMARY KEY,
                organization_name TEXT NOT NULL,
                clinic_model TEXT NOT NULL,
                hospital_affiliated INTEGER NOT NULL,
                linked_hospital_ccn TEXT,
                state TEXT NOT NULL,
                primary_city TEXT NOT NULL,
                clinic_count INTEGER NOT NULL,
                states_served TEXT NOT NULL,
                sample_ccn TEXT,
                sample_npi TEXT,
                verified_award_count INTEGER NOT NULL,
                total_disclosed_award_usd REAL,
                latest_award_date TEXT,
                has_rhtp_award INTEGER NOT NULL,
                has_hrsa_award INTEGER NOT NULL,
                has_usda_award INTEGER NOT NULL,
                programs_summary TEXT,
                single_audit_1m_flag INTEGER NOT NULL,
                source_url TEXT NOT NULL
            );

            CREATE TABLE rural_safety_net_orgs (
                org_key TEXT PRIMARY KEY,
                organization_name TEXT NOT NULL,
                org_type TEXT NOT NULL,
                state TEXT NOT NULL,
                primary_city TEXT,
                verified_award_count INTEGER NOT NULL,
                total_disclosed_award_usd REAL NOT NULL,
                latest_award_date TEXT,
                has_rhtp_award INTEGER NOT NULL,
                has_hrsa_award INTEGER NOT NULL,
                has_samhsa_award INTEGER NOT NULL,
                has_ihs_award INTEGER NOT NULL,
                has_cdc_award INTEGER NOT NULL,
                has_usda_award INTEGER NOT NULL,
                programs_summary TEXT NOT NULL,
                single_audit_1m_flag INTEGER NOT NULL,
                dataset_provenance TEXT NOT NULL,
                source_url TEXT NOT NULL
            );

            CREATE TABLE rural_grant_deadlines (
                deadline_id TEXT PRIMARY KEY,
                program_scope TEXT NOT NULL,
                agency_or_state TEXT NOT NULL,
                state_code TEXT NOT NULL,
                program_name TEXT NOT NULL,
                opportunity_number TEXT NOT NULL,
                close_date TEXT NOT NULL,
                window_label TEXT NOT NULL,
                status TEXT NOT NULL,
                eligible_org_types TEXT NOT NULL,
                estimated_funding_usd REAL,
                focus_areas TEXT NOT NULL,
                source_url TEXT NOT NULL
            );

            CREATE TABLE rural_grant_rulebook (
                rule_id TEXT PRIMARY KEY,
                domain TEXT NOT NULL,
                scope_kind TEXT NOT NULL,
                state TEXT NOT NULL,
                state_name TEXT NOT NULL,
                administering_agency TEXT NOT NULL,
                title TEXT NOT NULL,
                plain_english_rule TEXT NOT NULL,
                authority_citation TEXT NOT NULL,
                authority_layer TEXT NOT NULL,
                effective_date TEXT NOT NULL,
                has_policy_conflict INTEGER NOT NULL,
                has_recent_change INTEGER NOT NULL,
                conflict_layer_a TEXT NOT NULL,
                conflict_layer_b TEXT NOT NULL,
                controlling_resolution TEXT NOT NULL,
                binder_folders TEXT NOT NULL,
                pbc_codes TEXT NOT NULL,
                verification_tier TEXT NOT NULL
            );

            CREATE TABLE hospital_financial_stress_v1 (
                ccn TEXT PRIMARY KEY,
                slug TEXT NOT NULL,
                name TEXT NOT NULL,
                city TEXT NOT NULL,
                county TEXT NOT NULL,
                state TEXT NOT NULL,
                hospital_type TEXT NOT NULL,
                is_cah INTEGER NOT NULL,
                is_independent INTEGER NOT NULL,
                is_public_district INTEGER NOT NULL,
                is_for_profit INTEGER NOT NULL,
                beds INTEGER,
                stress_tier TEXT NOT NULL,
                composite_stress_score INTEGER NOT NULL,
                margin_and_deficit_pts INTEGER NOT NULL,
                liquidity_and_peer_rank_pts INTEGER NOT NULL,
                aging_plant_and_grant_gap_pts INTEGER NOT NULL,
                contract_labor_pts INTEGER NOT NULL,
                clinical_deserts_pts INTEGER NOT NULL,
                operating_margin_latest_pct REAL,
                operating_margin_5yr_avg_pct REAL,
                operating_margin_change_bps INTEGER,
                total_margin_latest_pct REAL,
                negative_margin_years_count INTEGER NOT NULL,
                chronic_negative_margin INTEGER NOT NULL,
                margin_trajectory TEXT NOT NULL,
                latest_fy INTEGER,
                filing_years_count INTEGER NOT NULL,
                days_cash_on_hand REAL,
                days_cash_status TEXT NOT NULL,
                days_cash_trend_days REAL,
                days_cash_state_percentile REAL,
                days_cash_national_peer_percentile REAL,
                state_median_days_cash REAL,
                national_peer_median_days_cash REAL,
                avg_age_of_plant_years REAL,
                avg_age_of_plant_trend_yrs REAL,
                accum_depr_ratio_pct REAL,
                aging_plant_15yr_plus INTEGER NOT NULL,
                aging_plant_unfunded_mismatch INTEGER NOT NULL,
                has_facility_award INTEGER NOT NULL,
                verified_rhtp_award_usd REAL,
                contract_labor_latest_usd REAL,
                contract_labor_pct_op_exp REAL,
                contract_labor_spike INTEGER NOT NULL,
                contract_labor_stress_level TEXT NOT NULL,
                active_desert_flags TEXT NOT NULL,
                active_desert_count INTEGER NOT NULL,
                door_recommendation TEXT NOT NULL,
                tax_subsidy_offset_applied INTEGER NOT NULL,
                cfo_diagnostic_sentence TEXT NOT NULL,
                profile_url TEXT NOT NULL
            );

            CREATE TABLE rural_cpa_audit_market_v1 (
                direct_rank INTEGER PRIMARY KEY,
                cpa_firm TEXT NOT NULL,
                states TEXT NOT NULL,
                states_count INTEGER NOT NULL,
                direct_rural_hospitals INTEGER NOT NULL,
                consolidated_parent_hospitals INTEGER NOT NULL,
                total_matched_hospitals INTEGER NOT NULL,
                independent_direct_hospitals INTEGER NOT NULL,
                funded_direct_hospitals INTEGER NOT NULL,
                funded_total_hospitals INTEGER NOT NULL,
                verified_rhtp_direct_usd INTEGER NOT NULL,
                verified_rhtp_total_usd INTEGER NOT NULL,
                hospitals_with_findings INTEGER NOT NULL,
                finding_rate_pct REAL,
                unique_findings_total INTEGER NOT NULL,
                material_weakness_findings INTEGER NOT NULL,
                significant_deficiency_findings INTEGER NOT NULL,
                questioned_cost_findings INTEGER NOT NULL,
                repeat_findings INTEGER NOT NULL,
                modified_opinion_findings INTEGER NOT NULL,
                top_compliance_areas_summary TEXT NOT NULL
            );

            CREATE TABLE state_rhtp_vouchers_50of50_v1 (
                state_code TEXT PRIMARY KEY,
                state_name TEXT NOT NULL,
                verification_status TEXT NOT NULL,
                verification_wave TEXT NOT NULL,
                administering_agency TEXT NOT NULL,
                official_rhtp_url TEXT,
                reimbursement_portal_name TEXT NOT NULL,
                portal_url TEXT,
                portal_status TEXT NOT NULL,
                draw_cadence TEXT NOT NULL,
                progress_report_cadence TEXT,
                admin_cap_federal_pct REAL NOT NULL,
                admin_cap_subrecipient_pct REAL,
                indirect_allowed INTEGER,
                admin_indirect_guidance TEXT,
                match_cost_share_rule TEXT,
                budget_mod_guidance TEXT,
                prime_spend_window_label TEXT NOT NULL,
                executed_subaward_pop_dates TEXT,
                executed_subaward_template_url TEXT,
                state_food_rule TEXT,
                capital_exclusions TEXT NOT NULL,
                rubric_summary TEXT,
                foia_law TEXT,
                foia_portal_url TEXT,
                foia_note TEXT,
                source_urls TEXT NOT NULL
            );

            CREATE VIEW rural_safety_net_universe AS
            SELECT
                ccn AS org_key,
                name AS organization_name,
                'rural_hospital' AS org_type,
                state,
                city AS primary_city,
                1 AS site_count,
                verified_facility_award_count AS verified_award_count,
                total_verified_facility_awards_usd AS total_disclosed_award_usd,
                CASE WHEN total_verified_facility_awards_usd >= 1000000 THEN 1 ELSE 0 END AS single_audit_1m_flag
            FROM rural_hospitals
            UNION ALL
            SELECT
                org_key,
                organization_name,
                'fqhc' AS org_type,
                state,
                primary_city,
                site_count,
                verified_award_count,
                total_disclosed_award_usd,
                single_audit_1m_flag
            FROM rural_fqhcs
            UNION ALL
            SELECT
                org_key,
                organization_name,
                'rhc' AS org_type,
                state,
                primary_city,
                clinic_count AS site_count,
                verified_award_count,
                total_disclosed_award_usd,
                single_audit_1m_flag
            FROM rural_rhcs
            UNION ALL
            SELECT
                org_key,
                organization_name,
                org_type,
                state,
                primary_city,
                1 AS site_count,
                verified_award_count,
                total_disclosed_award_usd,
                single_audit_1m_flag
            FROM rural_safety_net_orgs;
            """
        )

        m = rows_bundle["manifest"]
        cur.execute(
            """
            INSERT INTO release_meta (
                release_id, generated_at, schema_version,
                license_data, license_code, manifest_sha256,
                worker_snapshot_sha256, notice
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                m.get("release_id", ""),
                m.get("generated_at", ""),
                m.get("schema_version", ""),
                m.get("license_data", ""),
                m.get("license_code", ""),
                manifest_sha,
                m.get("worker_snapshot_sha256", ""),
                m.get("notice", ""),
            ),
        )

        def insert_rows(table: str, rows: list[dict[str, Any]]) -> None:
            if not rows:
                return
            cols = list(rows[0].keys())
            placeholders = ", ".join("?" for _ in cols)
            sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders})"
            cur.executemany(sql, [tuple(r[c] for c in cols) for r in rows])

        insert_rows("rhtp_states", rows_bundle["rhtp_states"])
        insert_rows("rural_hospitals", rows_bundle["rural_hospitals"])
        insert_rows("rhtp_award_actions", rows_bundle["rhtp_award_actions"])
        insert_rows("state_signals", rows_bundle["state_signals"])
        insert_rows("rural_fqhcs", rows_bundle.get("rural_fqhcs", []))
        insert_rows("rural_rhcs", rows_bundle.get("rural_rhcs", []))
        insert_rows("rural_safety_net_orgs", rows_bundle.get("rural_safety_net_orgs", []))
        insert_rows("rural_grant_deadlines", rows_bundle.get("rural_grant_deadlines", []))
        insert_rows("rural_grant_rulebook", rows_bundle.get("rural_grant_rulebook", []))
        insert_rows("hospital_financial_stress_v1", rows_bundle.get("hospital_financial_stress_v1", []))
        insert_rows("rural_cpa_audit_market_v1", rows_bundle.get("rural_cpa_audit_market_v1", []))
        insert_rows("state_rhtp_vouchers_50of50_v1", rows_bundle.get("state_rhtp_vouchers_50of50_v1", []))

        cur.executescript(
            """
            CREATE INDEX idx_hospitals_state ON rural_hospitals (state);
            CREATE INDEX idx_hospitals_indep_cah_awd ON rural_hospitals (is_independent, is_cah, has_facility_award);
            CREATE INDEX idx_hospitals_award_usd ON rural_hospitals (total_verified_awards_usd DESC);
            CREATE INDEX idx_awards_ccn ON rhtp_award_actions (ccn);
            CREATE INDEX idx_awards_alias ON rhtp_award_actions (is_alias_entity, state);
            CREATE INDEX idx_signals_state ON state_signals (state, category);
            CREATE INDEX idx_fqhcs_state ON rural_fqhcs (state, single_audit_1m_flag);
            CREATE INDEX idx_rhcs_state ON rural_rhcs (state, clinic_model, single_audit_1m_flag);
            CREATE INDEX idx_safety_net_state_type ON rural_safety_net_orgs (state, org_type, single_audit_1m_flag);
            CREATE INDEX idx_deadlines_state_scope_status ON rural_grant_deadlines (state_code, program_scope, status);
            CREATE INDEX idx_deadlines_close ON rural_grant_deadlines (close_date);
            CREATE INDEX idx_rulebook_domain_state ON rural_grant_rulebook (domain, state, has_policy_conflict);
            CREATE INDEX idx_stress_state_tier ON hospital_financial_stress_v1 (state, stress_tier, composite_stress_score DESC);
            CREATE INDEX idx_cpa_rank ON rural_cpa_audit_market_v1 (direct_rural_hospitals DESC);
            CREATE INDEX idx_vouchers_status ON state_rhtp_vouchers_50of50_v1 (verification_status, indirect_allowed);
            """
        )
        con.commit()
    finally:
        con.close()

    os.replace(tmp_path, db_path)


def _parse_iso_date_or_none(val: Any) -> datetime.date | None:
    if isinstance(val, datetime.date):
        return val
    s = str(val or "").strip()
    if not s:
        return None
    return datetime.date.fromisoformat(s)


def _get_pyarrow_schemas() -> dict[str, Any]:
    import pyarrow as pa  # type: ignore

    return {
        "rural_hospitals.parquet": pa.schema(
            [
                pa.field("ccn", pa.string(), nullable=False),
                pa.field("slug", pa.string(), nullable=False),
                pa.field("name", pa.string(), nullable=False),
                pa.field("city", pa.string(), nullable=False),
                pa.field("county", pa.string(), nullable=False),
                pa.field("state", pa.string(), nullable=False),
                pa.field("hospital_type", pa.string(), nullable=False),
                pa.field("is_cah", pa.int32(), nullable=False),
                pa.field("is_independent", pa.int32(), nullable=False),
                pa.field("ownership", pa.string(), nullable=False),
                pa.field("beds", pa.int32(), nullable=True),
                pa.field("ftes", pa.float64(), nullable=True),
                pa.field("cms_fy", pa.string(), nullable=True),
                pa.field("fy_short", pa.string(), nullable=True),
                pa.field("net_patient_rev_usd", pa.float64(), nullable=True),
                pa.field("operating_margin_pct", pa.float64(), nullable=True),
                pa.field("days_cash", pa.float64(), nullable=True),
                pa.field("contract_labor_usd", pa.float64(), nullable=True),
                pa.field("ed_transfer_min", pa.float64(), nullable=True),
                pa.field("ehr_vendor", pa.string(), nullable=True),
                pa.field("hpsa_pc_score", pa.float64(), nullable=True),
                pa.field("hpsa_mh_score", pa.float64(), nullable=True),
                pa.field("mua_designated", pa.int32(), nullable=False),
                pa.field("birthing_friendly", pa.int32(), nullable=False),
                pa.field("award_status_label", pa.string(), nullable=False),
                pa.field("has_facility_award", pa.int32(), nullable=False),
                pa.field("verified_facility_award_count", pa.int32(), nullable=False),
                pa.field("total_verified_facility_awards_usd", pa.float64(), nullable=True),
                pa.field("total_verified_awards_usd", pa.float64(), nullable=True),
                pa.field("profile_url", pa.string(), nullable=False),
            ]
        ),
        "rhtp_award_actions.parquet": pa.schema(
            [
                pa.field("award_id", pa.string(), nullable=False),
                pa.field("ccn", pa.string(), nullable=False),
                pa.field("hospital_name", pa.string(), nullable=False),
                pa.field("state", pa.string(), nullable=False),
                pa.field("is_independent", pa.int32(), nullable=False),
                pa.field("named_recipient", pa.string(), nullable=False),
                pa.field("is_alias_entity", pa.int32(), nullable=False),
                pa.field("is_system_award", pa.int32(), nullable=False),
                pa.field("program_label", pa.string(), nullable=False),
                pa.field("record_type", pa.string(), nullable=False),
                pa.field("amount_usd", pa.float64(), nullable=False),
                pa.field("award_date", pa.string(), nullable=True),
                pa.field("spend_by", pa.string(), nullable=True),
                pa.field("spend_by_verified", pa.int32(), nullable=False),
                pa.field("verification_status", pa.string(), nullable=False),
                pa.field("match_basis", pa.string(), nullable=False),
                pa.field("source_url", pa.string(), nullable=False),
                pa.field("source_label", pa.string(), nullable=False),
                pa.field("checked_date", pa.string(), nullable=False),
                pa.field("profile_url", pa.string(), nullable=False),
            ]
        ),
        "rhtp_states.parquet": pa.schema(
            [
                pa.field("state", pa.string(), nullable=False),
                pa.field("state_name", pa.string(), nullable=False),
                pa.field("slug", pa.string(), nullable=False),
                pa.field("lead_agency", pa.string(), nullable=False),
                pa.field("y1_alloc_m", pa.float64(), nullable=False),
                pa.field("y2_alloc_m", pa.float64(), nullable=False),
                pa.field("usa_oblig_m", pa.float64(), nullable=False),
                pa.field("usa_outlay_m", pa.float64(), nullable=False),
                pa.field("pct_outlaid", pa.float64(), nullable=False),
                pa.field("unspent_pct", pa.float64(), nullable=False),
                pa.field("filed_subawards", pa.int32(), nullable=False),
                pa.field("total_hospitals", pa.int32(), nullable=False),
                pa.field("independent_hospitals", pa.int32(), nullable=False),
                pa.field("awarded_hospitals_count", pa.int32(), nullable=False),
                pa.field("spend_deadline", pa.date32(), nullable=False),
                pa.field("spend_window", pa.string(), nullable=False),
                pa.field("portal_url", pa.string(), nullable=False),
            ]
        ),
        "state_signals.parquet": pa.schema(
            [
                pa.field("signal_id", pa.string(), nullable=False),
                pa.field("state", pa.string(), nullable=False),
                pa.field("state_name", pa.string(), nullable=False),
                pa.field("category", pa.string(), nullable=False),
                pa.field("as_of_date", pa.date32(), nullable=False),
                pa.field("lead_agency", pa.string(), nullable=False),
                pa.field("headline", pa.string(), nullable=False),
                pa.field("summary", pa.string(), nullable=False),
                pa.field("rule_id", pa.string(), nullable=False),
                pa.field("source_url", pa.string(), nullable=False),
            ]
        ),
    }


def _build_pyarrow_parquets(
    rows_bundle: dict[str, Any],
    warehouse_dir: pathlib.Path,
) -> list[pathlib.Path]:
    """Write all 4 Parquet files with explicit Arrow schemas matching DuckDB output."""
    import pyarrow as pa  # type: ignore
    import pyarrow.parquet as pq  # type: ignore

    warehouse_dir.mkdir(parents=True, exist_ok=True)
    schemas = _get_pyarrow_schemas()
    date_columns = {
        "rhtp_states.parquet": {"spend_deadline"},
        "state_signals.parquet": {"as_of_date"},
    }
    mapping = {
        "rural_hospitals.parquet": rows_bundle["rural_hospitals"],
        "rhtp_award_actions.parquet": rows_bundle["rhtp_award_actions"],
        "rhtp_states.parquet": rows_bundle["rhtp_states"],
        "state_signals.parquet": rows_bundle["state_signals"],
    }
    generated: list[pathlib.Path] = []
    for fname, raw_rows in mapping.items():
        schema = schemas[fname]
        dcols = date_columns.get(fname, set())
        if dcols:
            typed_rows = [
                {
                    k: (_parse_iso_date_or_none(v) if k in dcols else v)
                    for k, v in row.items()
                }
                for row in raw_rows
            ]
        else:
            typed_rows = raw_rows
        out_p = warehouse_dir / fname
        table = pa.Table.from_pylist(typed_rows, schema=schema)
        pq.write_table(table, out_p, compression="zstd")
        generated.append(out_p)
    return generated


def _build_optional_duckdb_or_parquet(
    rows_bundle: dict[str, Any],
    data_dir: pathlib.Path,
    warehouse_dir: pathlib.Path,
) -> tuple[dict[str, bool], list[pathlib.Path]]:
    has_duckdb = importlib.util.find_spec("duckdb") is not None
    has_pyarrow = importlib.util.find_spec("pyarrow") is not None
    generated: list[pathlib.Path] = []
    warehouse_dir.mkdir(parents=True, exist_ok=True)

    if has_duckdb:
        import duckdb  # type: ignore

        duck_path = warehouse_dir / "rural_health_desk.duckdb"
        if duck_path.exists():
            duck_path.unlink()
        wal_path = warehouse_dir / "rural_health_desk.duckdb.wal"
        if wal_path.exists():
            wal_path.unlink()

        sql_script = DUCKDB_SQL_PATH.read_text(encoding="utf-8")
        data_prefix = data_dir.resolve().as_posix().replace("'", "''")
        wh_prefix = warehouse_dir.resolve().as_posix().replace("'", "''")
        sql_script = sql_script.replace("'data/", f"'{data_prefix}/")
        sql_script = sql_script.replace("'warehouse/", f"'{wh_prefix}/")

        con = duckdb.connect(str(duck_path))
        try:
            con.execute(sql_script)
        finally:
            con.close()

        for name in (
            "rural_health_desk.duckdb",
            "rural_hospitals.parquet",
            "rhtp_award_actions.parquet",
            "rhtp_states.parquet",
            "state_signals.parquet",
            "hospital_service_line_deserts.parquet",
            "hospital_supporting_foundations.parquet",
            "rural_fqhcs.parquet",
            "rural_rhcs.parquet",
            "rural_safety_net_orgs.parquet",
            "rural_grant_deadlines.parquet",
            "rural_grant_rulebook.parquet",
            "hospital_financial_stress_v1.parquet",
            "rural_cpa_audit_market_v1.parquet",
            "state_rhtp_vouchers_50of50_v1.parquet",
        ):
            p = warehouse_dir / name
            if p.is_file():
                generated.append(p)
    elif has_pyarrow:
        generated.extend(_build_pyarrow_parquets(rows_bundle, warehouse_dir))

    return {"duckdb": has_duckdb, "pyarrow": has_pyarrow}, generated


def build_warehouse(
    data_dir: pathlib.Path = DATA_DIR,
    warehouse_dir: pathlib.Path = WAREHOUSE_DIR,
) -> dict[str, Any]:
    verify_release_dir(data_dir)
    manifest_sha = sha256_file(data_dir / "release-manifest.json")
    rows_bundle = _load_source_rows(data_dir)

    sqlite_path = warehouse_dir / "rural_health_desk.sqlite"
    _build_sqlite(rows_bundle, manifest_sha, sqlite_path)

    engines, optional_files = _build_optional_duckdb_or_parquet(
        rows_bundle, data_dir, warehouse_dir
    )
    all_outputs = [sqlite_path, *optional_files]

    file_hashes: dict[str, dict[str, Any]] = {}
    for p in all_outputs:
        file_hashes[p.name] = {
            "bytes": p.stat().st_size,
            "sha256": sha256_file(p),
        }

    out_manifest = {
        "release_id": rows_bundle["manifest"].get("release_id"),
        "built_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_manifest_sha256": manifest_sha,
        "worker_snapshot_sha256": rows_bundle["manifest"].get("worker_snapshot_sha256"),
        "engines": {
            "sqlite3": True,
            "duckdb_installed": engines["duckdb"],
            "pyarrow_installed": engines["pyarrow"],
            "duckdb_sql_script": "scripts/build_duckdb.sql",
        },
        "table_counts": {
            "rhtp_states": len(rows_bundle["rhtp_states"]),
            "rural_hospitals": len(rows_bundle["rural_hospitals"]),
            "rhtp_award_actions": len(rows_bundle["rhtp_award_actions"]),
            "state_signals": len(rows_bundle["state_signals"]),
        },
        "files": file_hashes,
    }
    manifest_out = warehouse_dir / "manifest.json"
    manifest_out.write_text(json.dumps(out_manifest, indent=2) + "\n", encoding="utf-8")
    return out_manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Build local Rural Health Desk analytical warehouse")
    ap.add_argument("--data-dir", type=pathlib.Path, default=DATA_DIR)
    ap.add_argument(
        "--out-dir",
        "--warehouse-dir",
        dest="warehouse_dir",
        type=pathlib.Path,
        default=WAREHOUSE_DIR,
        help="Target output directory for generated warehouse artifacts",
    )
    args = ap.parse_args(argv)
    summary = build_warehouse(args.data_dir, args.warehouse_dir)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
