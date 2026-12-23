"""Run SQL queries or replay API receipt.equivalent_sql against the local warehouse."""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sqlite3
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_SQLITE = REPO_ROOT / "warehouse" / "rural_health_desk.sqlite"

PARQUET_TO_TABLE = {
    "read_csv_auto('rural-hospitals-benchmark.csv')": "rural_hospitals",
    "read_csv_auto('rhtp-50-state-summary.csv')": "rhtp_states_csv",
    "read_csv_auto('rhtp-award-actions.csv')": "rhtp_award_actions",
    "'rural-hospitals-benchmark.csv'": "rural_hospitals",
    "'rhtp-50-state-summary.csv'": "rhtp_states_csv",
    "'rhtp-award-actions.csv'": "rhtp_award_actions",
    "'rural_hospitals.parquet'": "rural_hospitals",
    "'states_rhtp.parquet'": "states_rhtp",
    "'rhtp_states.parquet'": "rhtp_states",
    "'rhtp_award_actions.parquet'": "rhtp_award_actions",
    "'state_signals.parquet'": "state_signals",
    "read_parquet('data/rural_grant_deadlines.parquet')": "rural_grant_deadlines",
    "read_parquet('warehouse/rural_grant_deadlines.parquet')": "rural_grant_deadlines",
    "'rural_grant_deadlines.parquet'": "rural_grant_deadlines",
    "read_parquet('data/rural_fqhcs.parquet')": "rural_fqhcs",
    "read_parquet('data/rural_rhcs.parquet')": "rural_rhcs",
    "read_parquet('data/rural_safety_net_orgs.parquet')": "rural_safety_net_orgs",
}


def translate_equivalent_sql(sql: str) -> str:
    """Translate Worker receipt.equivalent_sql DuckDB CSV/Parquet references to local SQLite table/view names."""
    out = sql
    for src_ref, table_name in PARQUET_TO_TABLE.items():
        out = re.sub(re.escape(src_ref), table_name, out, flags=re.IGNORECASE)
    return out


def execute_local_sql(
    sql: str,
    db_path: pathlib.Path = DEFAULT_SQLITE,
) -> tuple[list[str], list[dict[str, Any]]]:
    if not db_path.is_file():
        raise FileNotFoundError(
            f"Local warehouse not found at {db_path}. Run python scripts/build_warehouse.py first."
        )
    translated = translate_equivalent_sql(sql)
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        cur = con.execute(translated)
        cols = [d[0] for d in (cur.description or [])]
        rows = [dict(r) for r in cur.fetchall()]
        return cols, rows
    finally:
        con.close()


def _format_table(cols: list[str], rows: list[dict[str, Any]], max_rows: int) -> str:
    if not cols:
        return "(no rows)"
    shown = rows[:max_rows]
    widths = {c: len(c) for c in cols}
    str_rows: list[list[str]] = []
    for r in shown:
        line = []
        for c in cols:
            v = r.get(c)
            s = "" if v is None else str(v)
            if len(s) > 48:
                s = s[:45] + "..."
            widths[c] = max(widths[c], len(s))
            line.append(s)
        str_rows.append(line)
    header = " | ".join(c.ljust(widths[c]) for c in cols)
    sep = "-+-".join("-" * widths[c] for c in cols)
    body = [" | ".join(val.ljust(widths[c]) for val, c in zip(line, cols)) for line in str_rows]
    footer = f"\n({len(rows)} total rows; showing {len(shown)})" if len(rows) > max_rows else f"\n({len(rows)} rows)"
    return "\n".join([header, sep, *body]) + footer


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Execute a SQL file or replay API receipt SQL locally")
    ap.add_argument("sql_file", nargs="?", type=pathlib.Path, help="Path to a .sql query file")
    ap.add_argument("--replay-sql", help="Inline receipt.equivalent_sql string from the live API")
    ap.add_argument("--db", type=pathlib.Path, default=DEFAULT_SQLITE)
    ap.add_argument("--json", action="store_true", help="Output rows as JSON")
    ap.add_argument("--limit", type=int, default=25, help="Max rows to print in table view")
    args = ap.parse_args(argv)

    if args.replay_sql:
        sql = args.replay_sql
    elif args.sql_file:
        sql = args.sql_file.read_text(encoding="utf-8")
    else:
        ap.error("Provide a .sql file path or --replay-sql")

    cols, rows = execute_local_sql(sql, db_path=args.db)
    if args.json:
        print(json.dumps({"columns": cols, "row_count": len(rows), "rows": rows}, indent=2))
    else:
        print(_format_table(cols, rows, args.limit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
