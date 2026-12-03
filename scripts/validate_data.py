#!/usr/bin/env python3

import json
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
    paths = sorted(GAMES.glob("*.json"))

    for path in paths:
        validate_record(path)
        with path.open(encoding="utf-8") as handle:
            record_id = json.load(handle)["id"]
        if record_id in seen_ids:
            fail(path, f"duplicate id {record_id!r}")
        seen_ids.add(record_id)

    print(f"Validated {len(paths)} game record(s).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (json.JSONDecodeError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
