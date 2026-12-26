"""Build the 3 v3.1.0 ZSTD Apache Parquet tables and manifest for rural-health-open-data.

Reads the strictly public, zero-PII, non-suppressed v3.1.0 intelligence JSON packs
from rhd-open-data/src/data/ and emits:
  - data/hospital_financial_stress_v1.parquet (1,838 active rural hospitals)
  - data/rural_cpa_audit_market_v1.parquet (117 public GSA FAC rural CPA firms)
  - data/state_rhtp_vouchers_50of50_v1.parquet (50/50 verified US state RHTP specs)
  - data/v3-intelligence-manifest.json (SHA-256 digests, row/column counts, hygiene audit)

Preserves all 11 existing Parquet tables and core release-manifest.json byte-for-byte.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
DEFAULT_RHD_OPEN_DATA_DIR = pathlib.Path(
    os.environ.get(
        "RHD_OPEN_DATA_DATA_DIR",
        r"C:\Users\jbril\.gemini\antigravity\scratch\rhd-open-data\src\data",
    )
)

EXCLAMATION_CHAR = chr(33)
EM_DASH_CHAR = "\u2014"
PHONE_RE = re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")
BANNED_PRICE_RE = re.compile(r"\$(?:3,500|1,500|7,000|12,500|14,500)\b")


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def assert_rows_hygiene(label: str, rows: list[dict[str, Any]]) -> None:
    blob = json.dumps(rows, ensure_ascii=False)
    checks: list[tuple[str, bool]] = [
        ("at-sign", "@" in blob),
        ("em-dash", EM_DASH_CHAR in blob),
        ("exclamation", EXCLAMATION_CHAR in blob),
        ("ascii-le-ge", "<=" in blob or ">=" in blob),
        ("suppressed-ccn", bool(re.search(r"\b431325\b", blob))),
        ("suppressed-name", "mobridge" in blob.lower()),
        ("banned-price", BANNED_PRICE_RE.search(blob) is not None),
        ("us-phone", PHONE_RE.search(blob) is not None),
        (
            "internal-marker",
            any(
                tok in blob.lower()
                for tok in (
                    "workers" + ".dev",
                    "jbril" + "liant97",
                    "reg" + "074",
                    "reg-" + "074",
                    "optout_" + "shield",
                    "zack_5_" + "firewall",
                )
            ),
        ),
    ]
    for name, hit in checks:
        if hit:
            raise ValueError(f"Hygiene audit failed for {label}: triggered '{name}'")


def _bool_to_int(val: Any) -> int:
    return 1 if bool(val) else 0


def _opt_bool_to_int(val: Any) -> int | None:
    if val is None:
        return None
    return 1 if bool(val) else 0


def build_hospital_stress_parquet(
    src_dir: pathlib.Path,
    out_path: pathlib.Path,
) -> dict[str, Any]:
    raw = json.loads((src_dir / "hospital-stress-v3.json.txt").read_text(encoding="utf-8"))
    cols = raw["cols"]
    rows_out: list[dict[str, Any]] = []
    for arr in raw["rows"]:
        r = dict(zip(cols, arr))
        ccn = str(r["ccn"])
        if ccn == "431325" or "mobridge" in str(r["name"]).lower():
            raise ValueError(f"Suppressed hospital leaked into source: {ccn}")
        bd = r.get("score_bd") or [0, 0, 0, 0, 0]
        deserts = list(r.get("deserts") or [])
        dcoh_status = str(r.get("dcoh_status") or "unavailable_no_balance_sheet")
        dcoh = r.get("dcoh") if dcoh_status == "verified" else None
        if dcoh is not None and float(dcoh) < 0:
            raise ValueError(f"Negative days cash leaked for {ccn}: {dcoh}")
        has_award = bool(r.get("has_award"))
        award_usd = float(r["award_usd"]) if (has_award and r.get("award_usd") is not None) else None
        slug = str(r["slug"])
        rows_out.append(
            {
                "ccn": ccn,
                "slug": slug,
                "name": str(r["name"]),
                "city": str(r["city"]),
                "county": str(r["county"]),
                "state": str(r["state"]),
                "hospital_type": str(r["type"]),
                "is_cah": _bool_to_int(r.get("is_cah")),
                "is_independent": _bool_to_int(r.get("indep")),
                "is_public_district": _bool_to_int(r.get("is_pub")),
                "is_for_profit": _bool_to_int(r.get("is_fp")),
                "beds": int(r["beds"]) if r.get("beds") is not None else None,
                "stress_tier": str(r["tier"]),
                "composite_stress_score": int(r["score"]),
                "margin_and_deficit_pts": int(bd[0]),
                "liquidity_and_peer_rank_pts": int(bd[1]),
                "aging_plant_and_grant_gap_pts": int(bd[2]),
                "contract_labor_pts": int(bd[3]),
                "clinical_deserts_pts": int(bd[4]),
                "operating_margin_latest_pct": float(r["op_margin"]) if r.get("op_margin") is not None else None,
                "operating_margin_5yr_avg_pct": float(r["op_margin_5yr"]) if r.get("op_margin_5yr") is not None else None,
                "operating_margin_change_bps": int(r["op_margin_chg_bps"]) if r.get("op_margin_chg_bps") is not None else None,
                "total_margin_latest_pct": float(r["total_margin"]) if r.get("total_margin") is not None else None,
                "negative_margin_years_count": int(r.get("neg_yrs") or 0),
                "chronic_negative_margin": _bool_to_int(r.get("chronic_neg")),
                "margin_trajectory": str(r.get("traj") or "insufficient_history"),
                "latest_fy": int(r["latest_fy"]) if r.get("latest_fy") is not None else None,
                "filing_years_count": int(r.get("filing_yrs") or 0),
                "days_cash_on_hand": float(dcoh) if dcoh is not None else None,
                "days_cash_status": dcoh_status,
                "days_cash_trend_days": float(r["dcoh_trend"]) if r.get("dcoh_trend") is not None else None,
                "days_cash_state_percentile": float(r["dcoh_st_pct"]) if r.get("dcoh_st_pct") is not None else None,
                "days_cash_national_peer_percentile": float(r["dcoh_us_pct"]) if r.get("dcoh_us_pct") is not None else None,
                "state_median_days_cash": float(r["dcoh_st_med"]) if r.get("dcoh_st_med") is not None else None,
                "national_peer_median_days_cash": float(r["dcoh_us_med"]) if r.get("dcoh_us_med") is not None else None,
                "avg_age_of_plant_years": float(r["plant_age"]) if r.get("plant_age") is not None else None,
                "avg_age_of_plant_trend_yrs": float(r["plant_age_trend"]) if r.get("plant_age_trend") is not None else None,
                "accum_depr_ratio_pct": float(r["accum_depr_pct"]) if r.get("accum_depr_pct") is not None else None,
                "aging_plant_15yr_plus": _bool_to_int(r.get("aging_flag")),
                "aging_plant_unfunded_mismatch": _bool_to_int(r.get("aging_unfunded")),
                "has_facility_award": _bool_to_int(has_award),
                "verified_rhtp_award_usd": award_usd,
                "contract_labor_latest_usd": float(r["labor_usd"]) if r.get("labor_usd") is not None else None,
                "contract_labor_pct_op_exp": float(r["labor_pct"]) if r.get("labor_pct") is not None else None,
                "contract_labor_spike": _bool_to_int(r.get("labor_spike")),
                "contract_labor_stress_level": str(r.get("labor_level") or "not_reported"),
                "active_desert_flags": "|".join(deserts),
                "active_desert_count": len(deserts),
                "door_recommendation": str(r.get("door") or "MONITOR"),
                "tax_subsidy_offset_applied": _bool_to_int(r.get("tax_offset")),
                "cfo_diagnostic_sentence": str(r.get("diagnostic") or ""),
                "profile_url": f"https://ruralhealthdesk.com/hospital/{slug}/",
            }
        )

    if len(rows_out) != 1838:
        raise ValueError(f"Expected 1838 stress rows, got {len(rows_out)}")
    assert_rows_hygiene("hospital_financial_stress_v1", rows_out)

    schema = pa.schema(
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
            pa.field("is_public_district", pa.int32(), nullable=False),
            pa.field("is_for_profit", pa.int32(), nullable=False),
            pa.field("beds", pa.int32(), nullable=True),
            pa.field("stress_tier", pa.string(), nullable=False),
            pa.field("composite_stress_score", pa.int32(), nullable=False),
            pa.field("margin_and_deficit_pts", pa.int32(), nullable=False),
            pa.field("liquidity_and_peer_rank_pts", pa.int32(), nullable=False),
            pa.field("aging_plant_and_grant_gap_pts", pa.int32(), nullable=False),
            pa.field("contract_labor_pts", pa.int32(), nullable=False),
            pa.field("clinical_deserts_pts", pa.int32(), nullable=False),
            pa.field("operating_margin_latest_pct", pa.float64(), nullable=True),
            pa.field("operating_margin_5yr_avg_pct", pa.float64(), nullable=True),
            pa.field("operating_margin_change_bps", pa.int32(), nullable=True),
            pa.field("total_margin_latest_pct", pa.float64(), nullable=True),
            pa.field("negative_margin_years_count", pa.int32(), nullable=False),
            pa.field("chronic_negative_margin", pa.int32(), nullable=False),
            pa.field("margin_trajectory", pa.string(), nullable=False),
            pa.field("latest_fy", pa.int32(), nullable=True),
            pa.field("filing_years_count", pa.int32(), nullable=False),
            pa.field("days_cash_on_hand", pa.float64(), nullable=True),
            pa.field("days_cash_status", pa.string(), nullable=False),
            pa.field("days_cash_trend_days", pa.float64(), nullable=True),
            pa.field("days_cash_state_percentile", pa.float64(), nullable=True),
            pa.field("days_cash_national_peer_percentile", pa.float64(), nullable=True),
            pa.field("state_median_days_cash", pa.float64(), nullable=True),
            pa.field("national_peer_median_days_cash", pa.float64(), nullable=True),
            pa.field("avg_age_of_plant_years", pa.float64(), nullable=True),
            pa.field("avg_age_of_plant_trend_yrs", pa.float64(), nullable=True),
            pa.field("accum_depr_ratio_pct", pa.float64(), nullable=True),
            pa.field("aging_plant_15yr_plus", pa.int32(), nullable=False),
            pa.field("aging_plant_unfunded_mismatch", pa.int32(), nullable=False),
            pa.field("has_facility_award", pa.int32(), nullable=False),
            pa.field("verified_rhtp_award_usd", pa.float64(), nullable=True),
            pa.field("contract_labor_latest_usd", pa.float64(), nullable=True),
            pa.field("contract_labor_pct_op_exp", pa.float64(), nullable=True),
            pa.field("contract_labor_spike", pa.int32(), nullable=False),
            pa.field("contract_labor_stress_level", pa.string(), nullable=False),
            pa.field("active_desert_flags", pa.string(), nullable=False),
            pa.field("active_desert_count", pa.int32(), nullable=False),
            pa.field("door_recommendation", pa.string(), nullable=False),
            pa.field("tax_subsidy_offset_applied", pa.int32(), nullable=False),
            pa.field("cfo_diagnostic_sentence", pa.string(), nullable=False),
            pa.field("profile_url", pa.string(), nullable=False),
        ]
    )
    table = pa.Table.from_pylist(rows_out, schema=schema)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, out_path, compression="zstd")
    return {
        "rows": len(rows_out),
        "columns": len(schema),
        "bytes": out_path.stat().st_size,
        "sha256": sha256_file(out_path),
        "source_json_sha256": sha256_file(src_dir / "hospital-stress-v3.json.txt"),
    }


def build_cpa_market_parquet(
    src_dir: pathlib.Path,
    out_path: pathlib.Path,
) -> dict[str, Any]:
    raw = json.loads((src_dir / "cpa-market-v3.json.txt").read_text(encoding="utf-8"))
    rows_out: list[dict[str, Any]] = []
    for f in raw.get("firms") or []:
        areas = f.get("top_compliance_areas") or []
        areas_summary = "; ".join(
            f"{a['code']}: {a['label']} ({a['unique_findings']} findings, {a['affected_hospitals']} hospitals)"
            for a in areas
        )
        rows_out.append(
            {
                "direct_rank": int(f["direct_rank"]),
                "cpa_firm": str(f["cpa_firm"]),
                "states": ",".join(f.get("states") or []),
                "states_count": int(f["states_count"]),
                "direct_rural_hospitals": int(f["direct_rural_hospitals"]),
                "consolidated_parent_hospitals": int(f["consolidated_parent_hospitals"]),
                "total_matched_hospitals": int(f["total_matched_hospitals"]),
                "independent_direct_hospitals": int(f["independent_direct_hospitals"]),
                "funded_direct_hospitals": int(f["funded_direct_hospitals"]),
                "funded_total_hospitals": int(f["funded_total_hospitals"]),
                "verified_rhtp_direct_usd": int(f["verified_rhtp_direct_usd"]),
                "verified_rhtp_total_usd": int(f["verified_rhtp_total_usd"]),
                "hospitals_with_findings": int(f["hospitals_with_findings"]),
                "finding_rate_pct": float(f["finding_rate_pct"]) if f.get("finding_rate_pct") is not None else None,
                "unique_findings_total": int(f["unique_findings_total"]),
                "material_weakness_findings": int(f["material_weakness_findings"]),
                "significant_deficiency_findings": int(f["significant_deficiency_findings"]),
                "questioned_cost_findings": int(f["questioned_cost_findings"]),
                "repeat_findings": int(f["repeat_findings"]),
                "modified_opinion_findings": int(f["modified_opinion_findings"]),
                "top_compliance_areas_summary": areas_summary,
            }
        )

    if len(rows_out) != 117:
        raise ValueError(f"Expected 117 CPA firm rows, got {len(rows_out)}")
    assert_rows_hygiene("rural_cpa_audit_market_v1", rows_out)

    schema = pa.schema(
        [
            pa.field("direct_rank", pa.int32(), nullable=False),
            pa.field("cpa_firm", pa.string(), nullable=False),
            pa.field("states", pa.string(), nullable=False),
            pa.field("states_count", pa.int32(), nullable=False),
            pa.field("direct_rural_hospitals", pa.int32(), nullable=False),
            pa.field("consolidated_parent_hospitals", pa.int32(), nullable=False),
            pa.field("total_matched_hospitals", pa.int32(), nullable=False),
            pa.field("independent_direct_hospitals", pa.int32(), nullable=False),
            pa.field("funded_direct_hospitals", pa.int32(), nullable=False),
            pa.field("funded_total_hospitals", pa.int32(), nullable=False),
            pa.field("verified_rhtp_direct_usd", pa.int64(), nullable=False),
            pa.field("verified_rhtp_total_usd", pa.int64(), nullable=False),
            pa.field("hospitals_with_findings", pa.int32(), nullable=False),
            pa.field("finding_rate_pct", pa.float64(), nullable=True),
            pa.field("unique_findings_total", pa.int32(), nullable=False),
            pa.field("material_weakness_findings", pa.int32(), nullable=False),
            pa.field("significant_deficiency_findings", pa.int32(), nullable=False),
            pa.field("questioned_cost_findings", pa.int32(), nullable=False),
            pa.field("repeat_findings", pa.int32(), nullable=False),
            pa.field("modified_opinion_findings", pa.int32(), nullable=False),
            pa.field("top_compliance_areas_summary", pa.string(), nullable=False),
        ]
    )
    table = pa.Table.from_pylist(rows_out, schema=schema)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, out_path, compression="zstd")
    return {
        "rows": len(rows_out),
        "columns": len(schema),
        "bytes": out_path.stat().st_size,
        "sha256": sha256_file(out_path),
        "source_json_sha256": sha256_file(src_dir / "cpa-market-v3.json.txt"),
    }


def build_state_vouchers_parquet(
    src_dir: pathlib.Path,
    out_path: pathlib.Path,
) -> dict[str, Any]:
    raw = json.loads((src_dir / "state-vouchers-v3.json.txt").read_text(encoding="utf-8"))
    rows_out: list[dict[str, Any]] = []
    for s in raw.get("states") or []:
        foia = s.get("foia_records_channel") or {}
        rows_out.append(
            {
                "state_code": str(s["state_code"]),
                "state_name": str(s["state_name"]),
                "verification_status": str(s["verification_status"]),
                "verification_wave": str(s["verification_wave"]),
                "administering_agency": str(s.get("administering_agency") or ""),
                "official_rhtp_url": s.get("official_rhtp_url"),
                "reimbursement_portal_name": str(s.get("reimbursement_portal_name") or ""),
                "portal_url": s.get("portal_url"),
                "portal_status": str(s.get("portal_status") or ""),
                "draw_cadence": str(s.get("draw_cadence") or ""),
                "progress_report_cadence": s.get("progress_report_cadence"),
                "admin_cap_federal_pct": float(s.get("admin_cap_federal_pct") or 10.0),
                "admin_cap_subrecipient_pct": (
                    float(s["admin_cap_subrecipient_pct"])
                    if s.get("admin_cap_subrecipient_pct") is not None
                    else None
                ),
                "indirect_allowed": _opt_bool_to_int(s.get("indirect_allowed")),
                "admin_indirect_guidance": s.get("admin_indirect_guidance"),
                "match_cost_share_rule": s.get("match_cost_share_rule"),
                "budget_mod_guidance": s.get("budget_mod_guidance"),
                "prime_spend_window_label": str(s.get("prime_spend_window_label") or ""),
                "executed_subaward_pop_dates": s.get("executed_subaward_pop_dates"),
                "executed_subaward_template_url": s.get("executed_subaward_template_url"),
                "state_food_rule": s.get("state_food_rule"),
                "capital_exclusions": " | ".join(s.get("capital_exclusions") or []),
                "rubric_summary": s.get("rubric_summary"),
                "foia_law": foia.get("law") if isinstance(foia, dict) else None,
                "foia_portal_url": foia.get("portal_url") if isinstance(foia, dict) else None,
                "foia_note": foia.get("note") if isinstance(foia, dict) else None,
                "source_urls": "|".join(s.get("source_urls") or []),
            }
        )

    if len(rows_out) != 50:
        raise ValueError(f"Expected 50 state voucher rows, got {len(rows_out)}")
    verified_cnt = sum(1 for r in rows_out if r["verification_status"] == "verified")
    if verified_cnt != 50:
        raise ValueError(f"Expected 50 verified state vouchers, got {verified_cnt}")
    assert_rows_hygiene("state_rhtp_vouchers_50of50_v1", rows_out)

    schema = pa.schema(
        [
            pa.field("state_code", pa.string(), nullable=False),
            pa.field("state_name", pa.string(), nullable=False),
            pa.field("verification_status", pa.string(), nullable=False),
            pa.field("verification_wave", pa.string(), nullable=False),
            pa.field("administering_agency", pa.string(), nullable=False),
            pa.field("official_rhtp_url", pa.string(), nullable=True),
            pa.field("reimbursement_portal_name", pa.string(), nullable=False),
            pa.field("portal_url", pa.string(), nullable=True),
            pa.field("portal_status", pa.string(), nullable=False),
            pa.field("draw_cadence", pa.string(), nullable=False),
            pa.field("progress_report_cadence", pa.string(), nullable=True),
            pa.field("admin_cap_federal_pct", pa.float64(), nullable=False),
            pa.field("admin_cap_subrecipient_pct", pa.float64(), nullable=True),
            pa.field("indirect_allowed", pa.int32(), nullable=True),
            pa.field("admin_indirect_guidance", pa.string(), nullable=True),
            pa.field("match_cost_share_rule", pa.string(), nullable=True),
            pa.field("budget_mod_guidance", pa.string(), nullable=True),
            pa.field("prime_spend_window_label", pa.string(), nullable=False),
            pa.field("executed_subaward_pop_dates", pa.string(), nullable=True),
            pa.field("executed_subaward_template_url", pa.string(), nullable=True),
            pa.field("state_food_rule", pa.string(), nullable=True),
            pa.field("capital_exclusions", pa.string(), nullable=False),
            pa.field("rubric_summary", pa.string(), nullable=True),
            pa.field("foia_law", pa.string(), nullable=True),
            pa.field("foia_portal_url", pa.string(), nullable=True),
            pa.field("foia_note", pa.string(), nullable=True),
            pa.field("source_urls", pa.string(), nullable=False),
        ]
    )
    table = pa.Table.from_pylist(rows_out, schema=schema)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, out_path, compression="zstd")
    return {
        "rows": len(rows_out),
        "columns": len(schema),
        "bytes": out_path.stat().st_size,
        "sha256": sha256_file(out_path),
        "source_json_sha256": sha256_file(src_dir / "state-vouchers-v3.json.txt"),
    }


def build_all_v3_parquets(
    src_dir: pathlib.Path = DEFAULT_RHD_OPEN_DATA_DIR,
    data_dir: pathlib.Path = DATA_DIR,
) -> dict[str, Any]:
    rel_manifest = json.loads((data_dir / "release-manifest.json").read_text(encoding="utf-8"))
    stress_meta = build_hospital_stress_parquet(src_dir, data_dir / "hospital_financial_stress_v1.parquet")
    cpa_meta = build_cpa_market_parquet(src_dir, data_dir / "rural_cpa_audit_market_v1.parquet")
    vouchers_meta = build_state_vouchers_parquet(src_dir, data_dir / "state_rhtp_vouchers_50of50_v1.parquet")

    manifest = {
        "schema_version": "3.1.0",
        "release_id": "2026-12-26-v3.1-intel",
        "as_of_date": "2026-12-26",
        "license_data": "CC-BY-4.0",
        "core_dataset_release_id": rel_manifest["release_id"],
        "core_worker_snapshot_sha256": rel_manifest["worker_snapshot_sha256"],
        "counts": {
            "active_stress_hospitals": stress_meta["rows"],
            "canonical_cpa_firms": cpa_meta["rows"],
            "state_vouchers_total": vouchers_meta["rows"],
            "state_vouchers_verified": 50,
            "state_vouchers_baseline_pending": 0,
        },
        "hygiene_audit": {
            "zero_personal_pii": True,
            "zero_personal_emails": True,
            "zero_phone_numbers": True,
            "zero_negative_days_cash": True,
            "zero_suppressed_facilities": True,
            "zero_em_dashes": True,
            "zero_exclamation_marks": True,
            "all_50_states_verified": True,
        },
        "files": {
            "data/hospital_financial_stress_v1.parquet": stress_meta,
            "data/rural_cpa_audit_market_v1.parquet": cpa_meta,
            "data/state_rhtp_vouchers_50of50_v1.parquet": vouchers_meta,
        },
    }
    manifest_path = data_dir / "v3-intelligence-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    print(json.dumps(build_all_v3_parquets(), indent=2))
