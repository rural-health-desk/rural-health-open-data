"""Compare a newly synced open-data release against a prior release manifest.

Verifies current release checksums in data/ against --current (fail-closed),
computes file-hash and count deltas against --previous (or --previous-git-ref),
and optionally diffs added/removed award actions and updated states when prior
CSVs are available. Emits a human-readable Markdown release diff (or JSON).
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import pathlib
import subprocess
import sys
from typing import Any

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from sync_release import verify_release_dir

REPO_ROOT = SCRIPTS_DIR.parent
DATA_DIR = REPO_ROOT / "data"
DEFAULT_MANIFEST = DATA_DIR / "release-manifest.json"


def _read_git_file(git_ref: str, rel_path: str) -> str | None:
    proc = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "show", f"{git_ref}:{rel_path}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if proc.returncode != 0:
        return None
    return proc.stdout


def _load_csv_from_text(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(text.lstrip("\ufeff"))))


def _load_csv_from_path(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _diff_awards(
    prev_rows: list[dict[str, str]],
    curr_rows: list[dict[str, str]],
) -> dict[str, Any]:
    prev_map = {r["award_id"]: r for r in prev_rows if r.get("award_id")}
    curr_map = {r["award_id"]: r for r in curr_rows if r.get("award_id")}

    added_ids = sorted(set(curr_map) - set(prev_map))
    removed_ids = sorted(set(prev_map) - set(curr_map))
    modified_ids = sorted(
        aid
        for aid in (set(curr_map) & set(prev_map))
        if curr_map[aid] != prev_map[aid]
    )

    def summarize(rows_map: dict[str, dict[str, str]], ids: list[str]) -> list[dict[str, Any]]:
        out = []
        for aid in ids[:25]:
            r = rows_map[aid]
            out.append(
                {
                    "award_id": aid,
                    "state": r.get("state", ""),
                    "ccn": r.get("ccn", ""),
                    "hospital_name": r.get("hospital_name", ""),
                    "amount_usd": r.get("amount_usd", ""),
                }
            )
        return out

    return {
        "previous_count": len(prev_map),
        "current_count": len(curr_map),
        "added_count": len(added_ids),
        "removed_count": len(removed_ids),
        "modified_count": len(modified_ids),
        "added_sample": summarize(curr_map, added_ids),
        "removed_sample": summarize(prev_map, removed_ids),
    }


def _diff_states(
    prev_rows: list[dict[str, str]],
    curr_rows: list[dict[str, str]],
) -> list[dict[str, Any]]:
    prev_map = {r["Code"].strip().upper(): r for r in prev_rows if r.get("Code")}
    curr_map = {r["Code"].strip().upper(): r for r in curr_rows if r.get("Code")}
    changed: list[dict[str, Any]] = []

    compare_cols = [
        "Year 1 Allocation ($M)",
        "Year 2 Allocation ($M)",
        "Federal Obligated ($M)",
        "Federal Outlaid ($M)",
        "Share Outlaid (%)",
        "Tracked Rural Hospitals",
        "Independent Rural Hospitals",
        "Hospitals with Verified Awards",
        "Filed Subawards",
        "Spend Window",
    ]
    for code in sorted(set(prev_map) | set(curr_map)):
        p = prev_map.get(code, {})
        c = curr_map.get(code, {})
        diffs: dict[str, dict[str, str]] = {}
        for col in compare_cols:
            pv = (p.get(col) or "").strip()
            cv = (c.get(col) or "").strip()
            if pv != cv:
                diffs[col] = {"previous": pv, "current": cv}
        if diffs:
            changed.append(
                {
                    "state": code,
                    "state_name": (c.get("State") or p.get("State") or "").strip(),
                    "changes": diffs,
                }
            )
    return changed


def compute_release_diff(
    current_manifest_path: pathlib.Path = DEFAULT_MANIFEST,
    previous_manifest_path: pathlib.Path | None = None,
    data_dir: pathlib.Path | None = None,
    previous_data_dir: pathlib.Path | None = None,
    previous_git_ref: str | None = None,
) -> dict[str, Any]:
    resolved_manifest = current_manifest_path.resolve()
    resolved_data_dir = data_dir.resolve() if data_dir is not None else resolved_manifest.parent
    # Always verify the selected manifest's directory against --current (fail-closed)
    verification = verify_release_dir(resolved_data_dir, manifest_path=resolved_manifest)
    curr_manifest = json.loads(resolved_manifest.read_text(encoding="utf-8"))

    prev_manifest: dict[str, Any] | None = None
    prev_label = "none (initial baseline)"
    if previous_manifest_path is not None:
        if not previous_manifest_path.is_file():
            raise FileNotFoundError(f"Previous manifest not found: {previous_manifest_path}")
        prev_manifest = json.loads(previous_manifest_path.read_text(encoding="utf-8"))
        prev_label = str(previous_manifest_path)
    elif previous_git_ref:
        raw_prev = _read_git_file(previous_git_ref, "data/release-manifest.json")
        if raw_prev is not None:
            prev_manifest = json.loads(raw_prev)
            prev_label = f"git:{previous_git_ref}"

    curr_counts = curr_manifest.get("counts", {})
    prev_counts = (prev_manifest or {}).get("counts", {})
    count_keys = sorted(set(curr_counts) | set(prev_counts))
    count_deltas: dict[str, dict[str, Any]] = {}
    for k in count_keys:
        cv = curr_counts.get(k)
        pv = prev_counts.get(k) if prev_manifest is not None else None
        delta = (cv - pv) if isinstance(cv, (int, float)) and isinstance(pv, (int, float)) else None
        count_deltas[k] = {"previous": pv, "current": cv, "delta": delta}

    curr_files = curr_manifest.get("files", {})
    prev_files = (prev_manifest or {}).get("files", {})
    file_keys = sorted(set(curr_files) | set(prev_files))
    file_diffs: list[dict[str, Any]] = []
    for fk in file_keys:
        cf = curr_files.get(fk)
        pf = prev_files.get(fk) if prev_manifest is not None else None
        if prev_manifest is None:
            status = "baseline"
        elif cf is None:
            status = "removed"
        elif pf is None:
            status = "added"
        elif cf.get("sha256") == pf.get("sha256"):
            status = "unchanged"
        else:
            status = "modified"
        file_diffs.append(
            {
                "file": fk,
                "status": status,
                "previous_bytes": pf.get("bytes") if pf else None,
                "current_bytes": cf.get("bytes") if cf else None,
                "previous_rows": pf.get("rows") if pf else None,
                "current_rows": cf.get("rows") if cf else None,
                "previous_sha256": pf.get("sha256") if pf else None,
                "current_sha256": cf.get("sha256") if cf else None,
            }
        )

    awards_diff: dict[str, Any] | None = None
    states_diff: list[dict[str, Any]] | None = None

    curr_awards_path = resolved_data_dir / "rhtp-award-actions.csv"
    curr_states_path = resolved_data_dir / "rhtp-50-state-summary.csv"
    prev_awards_rows: list[dict[str, str]] | None = None
    prev_states_rows: list[dict[str, str]] | None = None

    if previous_data_dir is not None:
        pa = previous_data_dir / "rhtp-award-actions.csv"
        ps = previous_data_dir / "rhtp-50-state-summary.csv"
        if pa.is_file():
            prev_awards_rows = _load_csv_from_path(pa)
        if ps.is_file():
            prev_states_rows = _load_csv_from_path(ps)
    elif previous_git_ref:
        raw_pa = _read_git_file(previous_git_ref, "data/rhtp-award-actions.csv")
        raw_ps = _read_git_file(previous_git_ref, "data/rhtp-50-state-summary.csv")
        if raw_pa is not None:
            prev_awards_rows = _load_csv_from_text(raw_pa)
        if raw_ps is not None:
            prev_states_rows = _load_csv_from_text(raw_ps)

    if prev_awards_rows is not None and curr_awards_path.is_file():
        awards_diff = _diff_awards(prev_awards_rows, _load_csv_from_path(curr_awards_path))
    if prev_states_rows is not None and curr_states_path.is_file():
        states_diff = _diff_states(prev_states_rows, _load_csv_from_path(curr_states_path))

    return {
        "current_release_id": curr_manifest.get("release_id"),
        "current_generated_at": curr_manifest.get("generated_at"),
        "current_worker_snapshot_sha256": curr_manifest.get("worker_snapshot_sha256"),
        "verified_data_dir": str(resolved_data_dir),
        "previous_source": prev_label,
        "previous_release_id": prev_manifest.get("release_id") if prev_manifest else None,
        "previous_generated_at": prev_manifest.get("generated_at") if prev_manifest else None,
        "previous_worker_snapshot_sha256": (
            prev_manifest.get("worker_snapshot_sha256") if prev_manifest else None
        ),
        "worker_snapshot_changed": (
            None
            if prev_manifest is None
            else (
                curr_manifest.get("worker_snapshot_sha256")
                != prev_manifest.get("worker_snapshot_sha256")
            )
        ),
        "verification": verification,
        "count_deltas": count_deltas,
        "file_diffs": file_diffs,
        "awards_diff": awards_diff,
        "states_diff": states_diff,
    }


def render_markdown_report(diff: dict[str, Any]) -> str:
    lines: list[str] = []
    curr_rel = diff["current_release_id"]
    prev_rel = diff["previous_release_id"] or "none"

    lines.append(f"# Weekly Release Check: {curr_rel}")
    lines.append("")
    lines.append(f"- **Current Release:** `{curr_rel}` (`{diff['current_generated_at']}`)")
    lines.append(f"- **Previous Baseline:** `{prev_rel}` (`{diff['previous_source']}`)")
    lines.append(f"- **Current Worker Snapshot SHA-256:** `{diff['current_worker_snapshot_sha256']}`")
    if diff["worker_snapshot_changed"] is not None:
        status_txt = "changed" if diff["worker_snapshot_changed"] else "unchanged"
        lines.append(f"- **Snapshot Parity Status:** {status_txt}")
    lines.append(
        f"- **Local Data Checksum Audit:** PASS ({len(diff['verification']['verified_files'])} files verified)"
    )
    lines.append("")

    lines.append("## Dataset Count Deltas")
    lines.append("")
    lines.append("| Metric | Previous | Current | Delta |")
    lines.append("| :--- | ---: | ---: | ---: |")
    for key, vals in diff["count_deltas"].items():
        pv = "-" if vals["previous"] is None else str(vals["previous"])
        cv = "-" if vals["current"] is None else str(vals["current"])
        if vals["delta"] is None:
            dv = "-"
        elif vals["delta"] > 0:
            dv = f"+{vals['delta']}"
        else:
            dv = str(vals["delta"])
        lines.append(f"| `{key}` | {pv} | {cv} | {dv} |")
    lines.append("")

    lines.append("## Manifest File Hash Verification")
    lines.append("")
    lines.append("| File | Status | Rows (Prev -> Curr) | Bytes (Prev -> Curr) | Current SHA-256 (prefix) |")
    lines.append("| :--- | :--- | :--- | :--- | :--- |")
    for fd in diff["file_diffs"]:
        pr = "-" if fd["previous_rows"] is None else str(fd["previous_rows"])
        cr = "-" if fd["current_rows"] is None else str(fd["current_rows"])
        pb = "-" if fd["previous_bytes"] is None else str(fd["previous_bytes"])
        cb = "-" if fd["current_bytes"] is None else str(fd["current_bytes"])
        sha = (fd["current_sha256"] or "-")[:16]
        lines.append(f"| `{fd['file']}` | {fd['status']} | {pr} -> {cr} | {pb} -> {cb} | `{sha}` |")
    lines.append("")

    if diff["awards_diff"] is not None:
        ad = diff["awards_diff"]
        lines.append("## Award Actions Diff (`rhtp-award-actions.csv`)")
        lines.append("")
        lines.append(
            f"- Added: **{ad['added_count']}** | Removed: **{ad['removed_count']}** | Modified: **{ad['modified_count']}**"
        )
        if ad["added_sample"]:
            lines.append("")
            lines.append("### Added Award Actions (up to 25)")
            for item in ad["added_sample"]:
                lines.append(
                    f"- `{item['award_id']}` ({item['state']}, CCN `{item['ccn']}`): {item['hospital_name']} (${item['amount_usd']})"
                )
        if ad["removed_sample"]:
            lines.append("")
            lines.append("### Removed Award Actions (up to 25)")
            for item in ad["removed_sample"]:
                lines.append(
                    f"- `{item['award_id']}` ({item['state']}, CCN `{item['ccn']}`): {item['hospital_name']} (${item['amount_usd']})"
                )
        lines.append("")

    if diff["states_diff"] is not None:
        lines.append("## Updated States (`rhtp-50-state-summary.csv`)")
        lines.append("")
        if not diff["states_diff"]:
            lines.append("No state summary rows changed compared to the previous baseline.")
        else:
            for st in diff["states_diff"]:
                parts = [
                    f"{col}: {vals['previous']} -> {vals['current']}"
                    for col, vals in st["changes"].items()
                ]
                lines.append(f"- **{st['state']} ({st['state_name']}):** " + "; ".join(parts))
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Verify release checksums and emit a Markdown diff against a prior release"
    )
    ap.add_argument("--current", type=pathlib.Path, default=DEFAULT_MANIFEST)
    ap.add_argument("--previous", type=pathlib.Path, default=None)
    ap.add_argument(
        "--data-dir",
        type=pathlib.Path,
        default=None,
        help="Optional data directory override (defaults to --current manifest's parent directory)",
    )
    ap.add_argument("--previous-data-dir", type=pathlib.Path, default=None)
    ap.add_argument(
        "--previous-git-ref",
        default=None,
        help="Optional git ref (for example HEAD~1) to compare against prior committed data/",
    )
    ap.add_argument("--output", type=pathlib.Path, default=None, help="Optional Markdown output path")
    ap.add_argument("--json", action="store_true", help="Output structured JSON instead of Markdown")
    args = ap.parse_args(argv)

    diff = compute_release_diff(
        current_manifest_path=args.current,
        previous_manifest_path=args.previous,
        data_dir=args.data_dir,
        previous_data_dir=args.previous_data_dir,
        previous_git_ref=args.previous_git_ref,
    )
    rendered = json.dumps(diff, indent=2) + "\n" if args.json else render_markdown_report(diff)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
