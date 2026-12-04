#!/usr/bin/env python3

import argparse
import json
import os
import re
import sys
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GAMES = ROOT / "games"
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ASSET_KEYS = {"icon", "splash"}
FORBIDDEN_RECORD_KEYS = {"tags", "languages"}
REQUIRED_RECORD_KEYS = {
    "id",
    "name",
    "identifiers",
    "developers",
    "publishers",
    "releases",
    "platforms",
    "genres",
    "modes",
    "ratings",
    "description",
    "assets",
    "website",
    "gamesSeries",
    "predecessor",
    "successor",
    "remakes",
    "rereleases",
}


def fail(path: Path, message: str) -> None:
    raise ValueError(f"{path}: {message}")


def validate_record(path: Path) -> None:
    with path.open(encoding="utf-8") as handle:
        record = json.load(handle)

    record_id = record.get("id")
    if not isinstance(record_id, str) or not ID_PATTERN.fullmatch(record_id):
        fail(path, "id must be a lowercase slug")
    if path.stem != record_id:
        fail(path, "id must match the filename")
    if not isinstance(record.get("name"), str) or not record["name"].strip():
        fail(path, "name must be a non-empty string")

    unsupported = FORBIDDEN_RECORD_KEYS.intersection(record)
    if unsupported:
        fail(path, f"unsupported field(s): {', '.join(sorted(unsupported))}")
    missing = REQUIRED_RECORD_KEYS.difference(record)
    if missing:
        fail(path, f"missing field(s): {', '.join(sorted(missing))}")

    assets = record.get("assets")
    if not isinstance(assets, dict):
        fail(path, "assets must be an object")
    unsupported_assets = set(assets).difference(ASSET_KEYS)
    if unsupported_assets:
        fail(path, f"unsupported asset field(s): {', '.join(sorted(unsupported_assets))}")
    for asset_name, asset in assets.items():
        if not isinstance(asset, dict):
            fail(path, f"assets.{asset_name} must be an object")
        for field in ("uri", "source"):
            if not isinstance(asset.get(field), str) or not asset[field].strip():
                fail(path, f"assets.{asset_name}.{field} must be a non-empty string")
        license_name = asset.get("license")
        if license_name is not None and (
            not isinstance(license_name, str) or not license_name.strip()
        ):
            fail(path, f"assets.{asset_name}.license must be a string or null")

    platforms = record.get("platforms")
    if not isinstance(platforms, list):
        fail(path, "platforms must be an array")
    platform_set = set(platforms)

    for collection in ("identifiers", "releases"):
        entries = record.get(collection)
        if not isinstance(entries, list):
            fail(path, f"{collection} must be an array")
        for index, entry in enumerate(entries):
            if not isinstance(entry, dict):
                fail(path, f"{collection}[{index}] must be an object")
            scoped = entry.get("platforms", [])
            if not isinstance(scoped, list):
                fail(path, f"{collection}[{index}].platforms must be an array")
            if not set(scoped) <= platform_set:
                fail(
                    path,
                    f"{collection}[{index}] platforms must be record platforms",
                )

    for index, release in enumerate(record.get("releases", [])):
        release_date = release.get("date")
        try:
            date.fromisoformat(release_date)
        except (TypeError, ValueError):
            fail(path, f"releases[{index}].date must be a valid ISO 8601 date")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate OGI game data.")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--quiet", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    seen_ids = set()
    game_paths = sorted(GAMES.glob("*.json"))
    all_paths = sorted(
        path
        for directory in (GAMES, ROOT / "fixtures")
        for path in directory.rglob("*.json")
    )

    print(f"Found {len(all_paths)} JSON files")
    report_lines = ["# OGI data validation report", ""]
    report_lines.extend(
        [
            "| Check | File | Status |",
            "| --- | --- | --- |",
        ]
    )
    for index, path in enumerate(all_paths, start=1):
        relative = path.relative_to(ROOT)
        try:
            with path.open(encoding="utf-8") as handle:
                json.load(handle)
            report_lines.append(f"| JSON syntax | `{relative}` | PASS |")
            if not args.quiet:
                print(f"PASS JSON syntax: {relative}")
        except (json.JSONDecodeError, OSError) as error:
            report_lines.append(f"| JSON syntax | `{relative}` | FAIL: {error} |")
            if args.report:
                args.report.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
            print(f"FAIL JSON syntax: {relative}: {error}", file=sys.stderr)
            return 1
        if index % 50 == 0:
            print(f"Checked {index}/{len(all_paths)} JSON syntax files")

    for index, path in enumerate(game_paths, start=1):
        relative = path.relative_to(ROOT)
        validate_record(path)
        with path.open(encoding="utf-8") as handle:
            record_id = json.load(handle)["id"]
        if record_id in seen_ids:
            fail(path, f"duplicate id {record_id!r}")
        seen_ids.add(record_id)
        report_lines.append(f"| Game record | `{relative}` | PASS |")
        if not args.quiet:
            print(f"PASS game record: {relative}")
        if index % 50 == 0:
            print(f"Checked {index}/{len(game_paths)} game records")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(
                f"| JSON syntax | {len(all_paths)} | PASS |\n"
                f"| Game records | {len(game_paths)} | PASS |\n"
                f"| **Total** | **{len(all_paths)} JSON + {len(game_paths)} records** | **PASS** |\n"
            )
    print(f"::notice title=Validation complete::Validated {len(all_paths)} JSON files and {len(game_paths)} game records")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (json.JSONDecodeError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
