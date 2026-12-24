"""Build ZSTD Apache Parquet table data/rural_grant_rulebook.parquet from data/rhd-rulebook-v1.json."""
from __future__ import annotations

import hashlib
import json
import pathlib
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
SOURCE_JSON = DATA_DIR / "rhd-rulebook-v1.json"
OUT_PARQUET = DATA_DIR / "rural_grant_rulebook.parquet"


def flatten_rulebook_rows(rb: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for r in rb.get("federal_rules", []):
        co = r.get("conflict_or_override") or {}
        rows.append(
            {
                "rule_id": str(r["rule_id"]),
                "domain": str(r["domain"]),
                "scope_kind": "federal",
                "state": "US",
                "state_name": "United States",
                "administering_agency": "Federal / Multi-Agency",
                "title": str(r["title"]),
                "plain_english_rule": str(r["plain_english_rule"]),
                "authority_citation": str(r["authority_citation"]),
                "authority_layer": str(r["authority_layer"]),
                "effective_date": str(r["effective_date"]),
                "has_policy_conflict": 1 if r.get("has_policy_conflict") else 0,
                "has_recent_change": 1 if r.get("has_recent_change") else 0,
                "conflict_layer_a": str(co.get("layer_a") or ""),
                "conflict_layer_b": str(co.get("layer_b") or ""),
                "controlling_resolution": str(co.get("controlling_resolution") or ""),
                "binder_folders": "; ".join(r.get("binder_folders") or []),
                "pbc_codes": ", ".join(r.get("pbc_codes") or []),
                "verification_tier": "federal_statute_or_guidance",
            }
        )
    for r in rb.get("state_rules", []):
        co = r.get("conflict_or_override") or {}
        rows.append(
            {
                "rule_id": str(r["rule_id"]),
                "domain": str(r["domain"]),
                "scope_kind": "state",
                "state": str(r["state"]),
                "state_name": str(r["state_name"]),
                "administering_agency": str(r["administering_agency"]),
                "title": str(r["title"]),
                "plain_english_rule": str(r["plain_english_rule"]),
                "authority_citation": str(r["authority_citation"]),
                "authority_layer": str(r["authority_layer"]),
                "effective_date": str(r["effective_date"]),
                "has_policy_conflict": 1 if r.get("has_policy_conflict") else 0,
                "has_recent_change": 1 if r.get("has_recent_change") else 0,
                "conflict_layer_a": str(co.get("layer_a") or ""),
                "conflict_layer_b": str(co.get("layer_b") or ""),
                "controlling_resolution": str(co.get("controlling_resolution") or ""),
                "binder_folders": "; ".join(r.get("binder_folders") or []),
                "pbc_codes": ", ".join(r.get("pbc_codes") or []),
                "verification_tier": str(r.get("verification_tier") or "federal_baseline_confirm_rfa"),
            }
        )
    return rows


def build_rulebook_parquet(
    source_json: pathlib.Path = SOURCE_JSON,
    out_parquet: pathlib.Path = OUT_PARQUET,
) -> dict[str, Any]:
    import pyarrow as pa  # type: ignore
    import pyarrow.parquet as pq  # type: ignore

    rb = json.loads(source_json.read_text(encoding="utf-8"))
    rows = flatten_rulebook_rows(rb)
    schema = pa.schema(
        [
            pa.field("rule_id", pa.string(), nullable=False),
            pa.field("domain", pa.string(), nullable=False),
            pa.field("scope_kind", pa.string(), nullable=False),
            pa.field("state", pa.string(), nullable=False),
            pa.field("state_name", pa.string(), nullable=False),
            pa.field("administering_agency", pa.string(), nullable=False),
            pa.field("title", pa.string(), nullable=False),
            pa.field("plain_english_rule", pa.string(), nullable=False),
            pa.field("authority_citation", pa.string(), nullable=False),
            pa.field("authority_layer", pa.string(), nullable=False),
            pa.field("effective_date", pa.string(), nullable=False),
            pa.field("has_policy_conflict", pa.int32(), nullable=False),
            pa.field("has_recent_change", pa.int32(), nullable=False),
            pa.field("conflict_layer_a", pa.string(), nullable=False),
            pa.field("conflict_layer_b", pa.string(), nullable=False),
            pa.field("controlling_resolution", pa.string(), nullable=False),
            pa.field("binder_folders", pa.string(), nullable=False),
            pa.field("pbc_codes", pa.string(), nullable=False),
            pa.field("verification_tier", pa.string(), nullable=False),
        ]
    )
    table = pa.Table.from_pylist(rows, schema=schema)
    out_parquet.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, out_parquet, compression="zstd")
    sha = hashlib.sha256(out_parquet.read_bytes()).hexdigest()
    return {
        "rows": len(rows),
        "bytes": out_parquet.stat().st_size,
        "parquet_sha256": sha,
        "rulebook_sha256": rb.get("rulebook_sha256"),
    }


if __name__ == "__main__":
    print(json.dumps(build_rulebook_parquet(), indent=2))
