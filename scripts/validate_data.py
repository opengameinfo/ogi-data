#!/usr/bin/env python3

import json
import os
import re
import sys
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GAMES = ROOT / "games"
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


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


def main() -> int:
    seen_ids = set()
    game_paths = sorted(GAMES.glob("*.json"))
    all_paths = sorted(
        path
        for directory in (GAMES, ROOT / "fixtures")
        for path in directory.rglob("*.json")
    )

    print("::group::JSON and game record validation")
    print(f"Found {len(all_paths)} JSON files")
    print(f"Checking JSON syntax for {len(all_paths)} file(s):")
    for index, path in enumerate(all_paths, start=1):
        try:
            with path.open(encoding="utf-8") as handle:
                json.load(handle)
            print(f"PASS JSON syntax: {path.relative_to(ROOT)}")
        except (json.JSONDecodeError, OSError) as error:
            print(f"FAIL JSON syntax: {path.relative_to(ROOT)}: {error}", file=sys.stderr)
            return 1
        if index % 50 == 0:
            print(f"Checked {index}/{len(all_paths)} JSON syntax files")

    print(f"Checking game records for {len(game_paths)} file(s):")
    for index, path in enumerate(game_paths, start=1):
        validate_record(path)
        with path.open(encoding="utf-8") as handle:
            record_id = json.load(handle)["id"]
        if record_id in seen_ids:
            fail(path, f"duplicate id {record_id!r}")
        seen_ids.add(record_id)
        print(f"PASS game record: {path.relative_to(ROOT)}")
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
    print("::endgroup::")
    print(f"::notice title=Validation complete::Validated {len(all_paths)} JSON files and {len(game_paths)} game records")
    print(f"Validated {len(all_paths)} JSON file(s) and {len(game_paths)} game record(s).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (json.JSONDecodeError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
