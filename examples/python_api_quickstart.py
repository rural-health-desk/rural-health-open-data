"""Zero-dependency quickstart for the Rural Health Desk Open Data REST API (v2.3.0) and toolkit v2.2.0.

Uses only the Python standard library (urllib.request and json).
Run live against the Cloudflare Worker:
    python examples/python_api_quickstart.py

Run offline self-check (verifies local release manifest and OpenAPI descriptor):
    python examples/python_api_quickstart.py --selftest
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import urllib.request
from typing import Any

BASE_URL = "https://api.ruralhealthdesk.com"
USER_AGENT = "rural-health-open-data-quickstart/2.3.0"
REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


def get_json(path: str) -> dict[str, Any]:
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def post_mcp(method: str, params: dict[str, Any] | None = None, req_id: int = 1) -> dict[str, Any]:
    body: dict[str, Any] = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params is not None:
        body["params"] = params
    req = urllib.request.Request(
        f"{BASE_URL}/mcp",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_selftest() -> int:
    manifest_path = REPO_ROOT / "data" / "release-manifest.json"
    server_path = REPO_ROOT / "mcp" / "server.json"
    openapi_path = REPO_ROOT / "mcp" / "openapi-chatgpt.json"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    server = json.loads(server_path.read_text(encoding="utf-8"))
    openapi = json.loads(openapi_path.read_text(encoding="utf-8"))

    assert server["version"] == "2.3.0"
    assert openapi["info"]["version"] == "2.3.0"
    assert (
        server["_meta"]["com.ruralhealthdesk/open-data"]["dataset_sha256"]
        == manifest["worker_snapshot_sha256"]
    )
    assert len(server["_meta"]["com.ruralhealthdesk/open-data"]["tools"]) == 26
    assert len(server["_meta"]["com.ruralhealthdesk/open-data"]["resources"]) == 6
    assert server["_meta"]["com.ruralhealthdesk/open-data"]["rulebook_rules_tracked"] == 77
    assert len(server["_meta"]["com.ruralhealthdesk/open-data"]["prompts"]) == 5
    print(
        json.dumps(
            {
                "mode": "selftest",
                "ok": True,
                "release_id": manifest["release_id"],
                "api_version": openapi["info"]["version"],
                "openapi_paths": len(openapi["paths"]),
                "mcp_tools": len(server["_meta"]["com.ruralhealthdesk/open-data"]["tools"]),
                "mcp_resources": len(server["_meta"]["com.ruralhealthdesk/open-data"]["resources"]),
                "rulebook_rules_tracked": server["_meta"]["com.ruralhealthdesk/open-data"]["rulebook_rules_tracked"],
                "mcp_prompts": len(server["_meta"]["com.ruralhealthdesk/open-data"]["prompts"]),
            },
            indent=2,
        )
    )
    return 0


def run_live() -> int:
    health = get_json("/v1/health")
    print(
        f"Health: ok={health['ok']} version={health['version']} "
        f"sha={health['dataset_sha256'][:12]} universe_orgs={health.get('universe_organizations')} "
        f"deadlines={health.get('grant_deadlines_tracked')} mcp_tools={health.get('mcp_tools')}"
    )

    mo_dl = get_json("/v1/deadlines?state=MO&limit=5")
    print(f"MO 2027 Deadlines ({mo_dl['data']['total_matches']} total matched, showing {mo_dl['data']['returned_count']}):")
    for row in mo_dl["data"]["deadlines"][:3]:
        print(f"  {row['deadline_id']} [{row['status']}] {row['window_label']} - {row['program_name']}")

    ks_brief = get_json("/v1/states/KS/rfa-brief")
    print(
        f"KS RFA Brief: y2=${ks_brief['data']['state_rhtp_summary']['y2_alloc_m']}M "
        f"orgs={ks_brief['data']['safety_net_eligible_counts']['total_organizations']} "
        f"audit_1m={ks_brief['data']['single_audit_1m_exposure']['total_single_audit_1m_organizations']}"
    )

    eco = get_json("/v1/states/KS/ecosystem?top_limit=3")
    print(
        f"KS Ecosystem: orgs={eco['data']['ecosystem_totals']['total_organizations']} "
        f"sites={eco['data']['ecosystem_totals']['total_facilities_and_sites']} "
        f"audit_1m={eco['data']['ecosystem_totals']['total_single_audit_1m_count']}"
    )

    cmp_res = get_json("/v1/compare?ccns=061313,171362,261322")
    print(f"Compare ({len(cmp_res['data']['hospitals'])} hospitals):")
    for h in cmp_res["data"]["hospitals"]:
        awd = h["verified_public_awards"]["total_verified_awards_usd"]
        awd_lbl = "null" if awd is None else f"${awd:,.0f}"
        print(f"  {h['ccn']} {h['name']} ({h['state']}) award={awd_lbl} exposure={h['single_audit_exposure']['exposure_flag']}")

    deadlines = get_json("/v1/grant-deadlines?state=WY&program=rhtp_state_rfa")
    print(f"Wyoming RHTP RFAs ({deadlines['data']['returned_count']}):")
    for opp in deadlines["data"]["opportunities"]:
        print(f"  {opp['opp_id']} close={opp['close_date']} {opp['title']}")

    pbc = get_json("/v1/compliance/pbc-crosswalk?cpa_firm=eide_bailly&cfo_signoff_only=true")
    print(
        f"PBC Crosswalk: {pbc['data']['total_folders']} folders, "
        f"{pbc['data']['total_pbc_items']} total items, "
        f"{pbc['data']['returned_items']} matched CFO sign-off items"
    )

    cap = get_json(
        "/v1/admin-cap-check?total_award_usd=1250000&total_direct_costs_usd=1050000"
        "&excluded_equipment_capital_usd=280000&excluded_patient_care_rental_usd=60000"
        "&excluded_subaward_excess_usd=40000&direct_admin_usd=24000&state=TX"
    )
    print(
        f"Admin Cap Check: mtdc=${cap['data']['mtdc_calculation']['mtdc_usd']:,.2f} "
        f"de_minimis_15=${cap['data']['indirect_comparison']['de_minimis_15_usd']:,.2f} "
        f"status={cap['data']['overall_status']}"
    )

    prompt = post_mcp(
        "prompts/get",
        {"name": "hospital_executive_brief", "arguments": {"ccn_or_slug": "061313"}},
        req_id=2,
    )
    msg_len = len(prompt["result"]["messages"][0]["content"]["text"])
    print(f"MCP prompts/get hospital_executive_brief: {msg_len} chars")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Rural Health Desk Open Data API quickstart")
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="Validate local manifest, MCP descriptor, and OpenAPI spec without network access",
    )
    args = ap.parse_args(argv)
    if args.selftest:
        return run_selftest()
    return run_live()


if __name__ == "__main__":
    raise SystemExit(main())
