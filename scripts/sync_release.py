"""Sync and verify immutable Rural Health Desk public release files.

Copies the verified public release bundle into data/, validates every file's
exact byte length and SHA-256 hash against data/release-manifest.json
(fail-closed), and audits zero executive PII, zero email addresses, zero
service prices, zero em dashes, and zero exclamation marks.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import pathlib
import re
import shutil
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
DEFAULT_SOURCE_DIR = pathlib.Path(
    os.environ.get(
        "RHD_PUBLIC_SOURCE_DIR",
        r"C:\Users\jbril\.gemini\antigravity\scratch\rhd-astro-site\public",
    )
)

# Mapping: (local filename in data/, relative path in source public/, manifest key)
RELEASE_FILES: tuple[tuple[str, str, str | None], ...] = (
    (
        "release-manifest.json",
        "data/release-manifest.json",
        None,
    ),
    (
        "rhtp-50-state-summary.csv",
        "rhtp/rhtp-50-state-summary.csv",
        "public/rhtp/rhtp-50-state-summary.csv",
    ),
    (
        "rural-hospitals-benchmark.csv",
        "data/rural-hospitals-benchmark.csv",
        "public/data/rural-hospitals-benchmark.csv",
    ),
    (
        "rhtp-award-actions.csv",
        "data/rhtp-award-actions.csv",
        "public/data/rhtp-award-actions.csv",
    ),
    (
        "state-signals.json",
        "data/state-signals.json",
        "public/data/state-signals.json",
    ),
    (
        "rhd-worker-snapshot.json",
        "data/rhd-worker-snapshot.json",
        "public/data/rhd-worker-snapshot.json",
    ),
)

BANNED_PII_COLUMNS = {
    "ceo",
    "ceo_name",
    "cfo",
    "cfo_name",
    "email",
    "work_email",
    "personal_email",
    "phone",
    "direct_phone",
    "mobile",
    "cell_phone",
    "exec_name",
    "executive_name",
    "contact_name",
    "contact_email",
}

BANNED_PRICE_RE = re.compile(r"\$(?:3,500|1,500|7,000|12,500|14,500)\b")


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sync_from_source(source_dir: pathlib.Path, target_dir: pathlib.Path) -> None:
    if not source_dir.is_dir():
        raise FileNotFoundError(f"Public source directory not found: {source_dir}")
    target_dir.mkdir(parents=True, exist_ok=True)
    for local_name, rel_src, _manifest_key in RELEASE_FILES:
        src = source_dir / rel_src
        if not src.is_file():
            raise FileNotFoundError(f"Missing required release file in source: {src}")
        dst = target_dir / local_name
        shutil.copyfile(src, dst)


def verify_release_dir(
    data_dir: pathlib.Path,
    manifest_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    manifest_file = manifest_path if manifest_path is not None else (data_dir / "release-manifest.json")
    if not manifest_file.is_file():
        raise FileNotFoundError(f"Missing manifest: {manifest_file}")

    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    files_meta = manifest.get("files")
    if not isinstance(files_meta, dict):
        raise ValueError("release-manifest.json is missing a valid 'files' mapping")

    verified: dict[str, dict[str, Any]] = {}
    errors: list[str] = []

    for local_name, _rel_src, manifest_key in RELEASE_FILES:
        path = manifest_file if local_name == "release-manifest.json" else (data_dir / local_name)
        if not path.is_file():
            errors.append(f"Missing file in data/: {local_name}")
            continue

        raw_bytes = path.read_bytes()
        actual_sha = hashlib.sha256(raw_bytes).hexdigest()
        actual_len = len(raw_bytes)
        text = raw_bytes.decode("utf-8")

        if manifest_key is not None:
            expected = files_meta.get(manifest_key)
            if not isinstance(expected, dict):
                errors.append(f"Manifest entry missing for {manifest_key}")
            else:
                if actual_sha != expected.get("sha256"):
                    errors.append(
                        f"SHA-256 mismatch for {local_name}: actual={actual_sha} expected={expected.get('sha256')}"
                    )
                if actual_len != expected.get("bytes"):
                    errors.append(
                        f"Byte size mismatch for {local_name}: actual={actual_len} expected={expected.get('bytes')}"
                    )

        # Strict zero-PII, zero-price, zero-slop audit
        if "@" in text:
            errors.append(f"Disallowed '@' email indicator found in {local_name}")
        if BANNED_PRICE_RE.search(text):
            errors.append(f"Disallowed service price found in {local_name}")
        if "\u2014" in text:
            errors.append(f"Disallowed em dash found in {local_name}")
        if chr(33) in text:
            errors.append(f"Disallowed exclamation mark found in {local_name}")

        row_count: int | None = None
        if path.suffix.lower() == ".csv":
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                reader = csv.reader(f)
                headers = next(reader, [])
                bad_cols = [c for c in headers if c.strip().lower() in BANNED_PII_COLUMNS]
                if bad_cols:
                    errors.append(f"Disallowed PII columns in {local_name}: {bad_cols}")
                row_count = sum(1 for _ in reader)
                if manifest_key is not None and isinstance(files_meta.get(manifest_key), dict):
                    exp_rows = files_meta[manifest_key].get("rows")
                    if exp_rows is not None and row_count != exp_rows:
                        errors.append(
                            f"Row count mismatch for {local_name}: actual={row_count} expected={exp_rows}"
                        )
        elif local_name == "state-signals.json":
            sig_obj = json.loads(text)
            row_count = int(sig_obj.get("total_signals", 0))
        elif local_name == "rhd-worker-snapshot.json":
            snap_obj = json.loads(text)
            row_count = len(snap_obj.get("hospitals", []))
            expected_ws_sha = manifest.get("worker_snapshot_sha256")
            if expected_ws_sha and actual_sha != expected_ws_sha:
                errors.append(
                    f"worker_snapshot_sha256 mismatch: actual={actual_sha} expected={expected_ws_sha}"
                )

        verified[local_name] = {
            "bytes": actual_len,
            "sha256": actual_sha,
            "rows": row_count,
        }

    if errors:
        raise ValueError("Release verification failed:\n  - " + "\n  - ".join(errors))

    return {
        "release_id": manifest.get("release_id"),
        "generated_at": manifest.get("generated_at"),
        "license_data": manifest.get("license_data"),
        "worker_snapshot_sha256": manifest.get("worker_snapshot_sha256"),
        "verified_files": verified,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Sync and verify Rural Health Desk open release data")
    ap.add_argument(
        "--source-dir",
        type=pathlib.Path,
        default=DEFAULT_SOURCE_DIR,
        help="Path to rhd-astro-site/public directory",
    )
    ap.add_argument(
        "--data-dir",
        type=pathlib.Path,
        default=DATA_DIR,
        help="Target data directory inside this repository",
    )
    ap.add_argument(
        "--verify-only",
        action="store_true",
        help="Verify existing files in data/ without copying from source-dir",
    )
    args = ap.parse_args(argv)

    if not args.verify_only:
        sync_from_source(args.source_dir, args.data_dir)
    report = verify_release_dir(args.data_dir)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
