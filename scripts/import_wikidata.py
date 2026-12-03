#!/usr/bin/env python3

import argparse
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GAMES_DIR = ROOT / "games"
API_URL = "https://www.wikidata.org/w/api.php"
USER_AGENT = "OGI-Data/1.0 (Wikidata importer; https://github.com/opengameinfo/ogi-data)"

DEVELOPER = "P178"
PUBLISHER = "P123"
GENRE = "P136"
GAME_MODE = "P404"
PLATFORM = "P400"
PUBLICATION_DATE = "P577"
SERIES = "P179"
FOLLOWS = "P155"
FOLLOWED_BY = "P156"
OFFICIAL_WEBSITE = "P856"
ESRB_RATING = "P852"
PEGI_RATING = "P908"
STEAM_APP_ID = "P1733"
PLACE_OF_PUBLICATION = "P291"

ENTITY_PROPERTIES = (
    DEVELOPER,
    PUBLISHER,
    GENRE,
    GAME_MODE,
    PLATFORM,
    SERIES,
    FOLLOWS,
    FOLLOWED_BY,
    ESRB_RATING,
    PEGI_RATING,
)

PLATFORM_ALIASES = {
    "microsoft windows": "PC",
    "windows": "PC",
}

MODE_ALIASES = {
    "single-player": "Single-player",
    "single-player video game": "Single-player",
    "multiplayer": "Multiplayer",
    "multiplayer video game": "Multiplayer",
    "cooperative game": "Co-op",
    "co-op": "Co-op",
}

ESRB_VALUES = {
    "everyone": "E",
    "everyone 10+": "E10+",
    "teen": "T",
    "mature 17+": "M",
    "adults only 18+": "AO",
    "early childhood": "EC",
    "rating pending": "RP",
}


def api_get(parameters: dict[str, str], timeout: int = 30) -> dict[str, Any]:
    url = f"{API_URL}?{urlencode(parameters)}"
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    with urlopen(request, timeout=timeout) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise ValueError("Wikidata returned an invalid response")
    if "error" in payload:
        raise ValueError(f"Wikidata API error: {payload['error']}")
    return payload


def search_entities(query: str, language: str, limit: int) -> list[dict[str, Any]]:
    payload = api_get(
        {
            "action": "wbsearchentities",
            "search": query,
            "language": language,
            "uselang": language,
            "limit": str(limit),
            "format": "json",
        }
    )
    results = payload.get("search", [])
    if not isinstance(results, list):
        raise ValueError("Wikidata returned invalid search results")
    return results


def fetch_entities(entity_ids: list[str], language: str) -> dict[str, dict[str, Any]]:
    entities: dict[str, dict[str, Any]] = {}
    for offset in range(0, len(entity_ids), 50):
        batch = entity_ids[offset : offset + 50]
        payload = api_get(
            {
                "action": "wbgetentities",
                "ids": "|".join(batch),
                "props": "info|labels|descriptions|claims",
                "languages": unique([language, "mul"]),
                "format": "json",
            }
        )
        batch_entities = payload.get("entities", {})
        if not isinstance(batch_entities, dict):
            raise ValueError("Wikidata returned invalid entity data")
        for entity_id, entity in batch_entities.items():
            if isinstance(entity, dict) and "missing" not in entity:
                entities[entity_id] = entity
    return entities


def statement_value(statement: dict[str, Any]) -> Any:
    mainsnak = statement.get("mainsnak", {})
    datavalue = mainsnak.get("datavalue", {})
    if mainsnak.get("snaktype") != "value":
        return None
    return datavalue.get("value")


def active_statements(entity: dict[str, Any], prop: str) -> list[dict[str, Any]]:
    claims = [
        claim
        for claim in entity.get("claims", {}).get(prop, [])
        if isinstance(claim, dict) and claim.get("rank") != "deprecated"
    ]
    preferred = [claim for claim in claims if claim.get("rank") == "preferred"]
    return preferred or claims


def entity_id_from_value(value: Any) -> str | None:
    if not isinstance(value, dict):
        return None
    entity_id = value.get("id")
    return entity_id if isinstance(entity_id, str) else None


def claim_entity_ids(entity: dict[str, Any], prop: str) -> list[str]:
    entity_ids = []
    for statement in active_statements(entity, prop):
        entity_id = entity_id_from_value(statement_value(statement))
        if entity_id:
            entity_ids.append(entity_id)
    return unique(entity_ids)


def collect_referenced_entity_ids(entity: dict[str, Any]) -> list[str]:
    entity_ids = []
    for prop in ENTITY_PROPERTIES:
        entity_ids.extend(claim_entity_ids(entity, prop))

    for statement in active_statements(entity, PUBLICATION_DATE):
        qualifiers = statement.get("qualifiers", {})
        for qualifier in qualifiers.get(PLATFORM, []) + qualifiers.get(
            PLACE_OF_PUBLICATION, []
        ):
            if not isinstance(qualifier, dict):
                continue
            entity_id = entity_id_from_value(
                qualifier.get("datavalue", {}).get("value")
            )
            if entity_id:
                entity_ids.append(entity_id)
    return unique(entity_ids)


def label_for(entity_id: str, entities: dict[str, dict[str, Any]], language: str) -> str | None:
    labels = entities.get(entity_id, {}).get("labels", {})
    for label_language in unique([language, "mul"]):
        label = labels.get(label_language, {}).get("value")
        if isinstance(label, str) and label.strip():
            return label
    return None


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if value))


def claim_labels(
    entity: dict[str, Any],
    prop: str,
    entities: dict[str, dict[str, Any]],
    language: str,
) -> list[str]:
    return unique(
        [
            label
            for entity_id in claim_entity_ids(entity, prop)
            if (label := label_for(entity_id, entities, language)) is not None
        ]
    )


def string_claims(entity: dict[str, Any], prop: str) -> list[str]:
    return unique(
        [
            value
            for statement in active_statements(entity, prop)
            if isinstance((value := statement_value(statement)), str)
        ]
    )


def qualifier_entity_ids(statement: dict[str, Any], prop: str) -> list[str]:
    entity_ids = []
    for qualifier in statement.get("qualifiers", {}).get(prop, []):
        if not isinstance(qualifier, dict):
            continue
        entity_id = entity_id_from_value(
            qualifier.get("datavalue", {}).get("value")
        )
        if entity_id:
            entity_ids.append(entity_id)
    return unique(entity_ids)


def normalize_platform(value: str) -> str:
    return PLATFORM_ALIASES.get(value.casefold(), value)


def normalize_mode(value: str) -> str:
    return MODE_ALIASES.get(value.casefold(), value)


def normalize_esrb(value: str) -> str:
    normalized = value.removeprefix("ESRB ").casefold()
    return ESRB_VALUES.get(normalized, value)


def normalize_pegi(value: str) -> str:
    match = re.search(r"(?:PEGI[ -:]*)?(\d+)", value, re.IGNORECASE)
    return match.group(1) if match else value


def parse_wikidata_time(value: Any) -> tuple[int | None, str | None]:
    if not isinstance(value, dict):
        return None, None
    time_value = value.get("time")
    if not isinstance(time_value, str):
        return None, None
    match = re.match(r"^\+(\d{4,})-(\d{2})-(\d{2})T", time_value)
    if not match:
        return None, None
    year = int(match.group(1))
    date_value = f"{year:04d}-{match.group(2)}-{match.group(3)}"
    if value.get("precision") == 11 and match.group(2) != "00" and match.group(3) != "00":
        try:
            date.fromisoformat(date_value)
        except ValueError:
            return year, None
        return year, date_value
    return year, None


def slugify(value: str) -> str:
    ascii_value = (
        unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    )
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_value.lower()).strip("-")
    return slug


def build_relationship_lookup(games_dir: Path) -> dict[str, str]:
    lookup = {}
    if not games_dir.exists():
        return lookup
    for path in sorted(games_dir.glob("*.json")):
        try:
            with path.open(encoding="utf-8") as handle:
                record = json.load(handle)
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"cannot inspect relationship record {path}: {error}") from error
        for identifier in record.get("identifiers", []):
            if (
                isinstance(identifier, dict)
                and identifier.get("system") == "wikidata"
                and isinstance(identifier.get("value"), str)
                and isinstance(record.get("id"), str)
            ):
                lookup[identifier["value"].upper()] = record["id"]
    return lookup


def resolve_relationship(
    entity: dict[str, Any], prop: str, relationship_lookup: dict[str, str]
) -> str | None:
    entity_ids = claim_entity_ids(entity, prop)
    if len(entity_ids) != 1:
        return None
    resolved = unique(
        [relationship_lookup[entity_id] for entity_id in entity_ids if entity_id in relationship_lookup]
    )
    return resolved[0] if resolved else None


def build_record(
    entity: dict[str, Any],
    labels: dict[str, dict[str, Any]],
    language: str,
    relationship_lookup: dict[str, str] | None = None,
) -> dict[str, Any]:
    entity_id = entity.get("id")
    if not isinstance(entity_id, str):
        raise ValueError("Wikidata entity has no ID")

    name = label_for(entity_id, {entity_id: entity}, language)
    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"Wikidata entity {entity_id} has no {language} label")

    release_claims = active_statements(entity, PUBLICATION_DATE)
    release_dates = [parse_wikidata_time(statement_value(item)) for item in release_claims]
    release_years = [year for year, _ in release_dates if year is not None]
    base_slug = slugify(name) or f"game-{entity_id.lower()}"
    record_id = f"{base_slug}-{min(release_years)}" if release_years else base_slug

    platforms = [
        normalize_platform(label)
        for label in claim_labels(entity, PLATFORM, labels, language)
    ]
    releases = []
    for statement, (_, release_date) in zip(release_claims, release_dates):
        if not release_date:
            continue
        release_platforms = unique(
            [
                normalize_platform(label)
                for platform_id in qualifier_entity_ids(statement, PLATFORM)
                if (label := label_for(platform_id, labels, language)) is not None
            ]
        )
        release_regions = unique(
            [
                label
                for region_id in qualifier_entity_ids(statement, PLACE_OF_PUBLICATION)
                if (label := label_for(region_id, labels, language)) is not None
            ]
        )
        platforms.extend(release_platforms)
        releases.append(
            {
                "date": release_date,
                "platforms": release_platforms,
                "regions": release_regions,
            }
        )

    identifiers = [
        {
            "system": "wikidata",
            "type": "entityId",
            "value": entity_id,
            "platforms": [],
        }
    ]
    for app_id in string_claims(entity, STEAM_APP_ID):
        platforms.append("PC")
        identifiers.append(
            {
                "system": "steam",
                "type": "appId",
                "value": app_id,
                "platforms": ["PC"],
            }
        )

    ratings = []
    for rating in claim_labels(entity, ESRB_RATING, labels, language):
        ratings.append(
            {
                "system": "ESRB",
                "value": normalize_esrb(rating),
                "regions": ["US"],
            }
        )
    for rating in claim_labels(entity, PEGI_RATING, labels, language):
        ratings.append(
            {
                "system": "PEGI",
                "value": normalize_pegi(rating),
                "regions": ["EU"],
            }
        )

    description = entity.get("descriptions", {}).get(language, {}).get("value")
    if not isinstance(description, str):
        description = None
    websites = string_claims(entity, OFFICIAL_WEBSITE)
    relationships = relationship_lookup or {}

    return {
        "id": record_id,
        "name": name,
        "identifiers": identifiers,
        "developers": claim_labels(entity, DEVELOPER, labels, language),
        "publishers": claim_labels(entity, PUBLISHER, labels, language),
        "releases": releases,
        "platforms": unique(platforms),
        "genres": claim_labels(entity, GENRE, labels, language),
        "modes": [
            normalize_mode(mode)
            for mode in claim_labels(entity, GAME_MODE, labels, language)
        ],
        "ratings": ratings,
        "description": description,
        "assets": {
            "icon": None,
            "splash": None,
            "communityIcon": None,
            "communitySplash": None,
            "screenshots": [],
        },
        "website": websites[0] if websites else None,
        "gamesSeries": unique(
            [
                slug
                for series in claim_labels(entity, SERIES, labels, language)
                if (slug := slugify(series))
            ]
        ),
        "predecessor": resolve_relationship(entity, FOLLOWS, relationships),
        "successor": resolve_relationship(entity, FOLLOWED_BY, relationships),
        "tags": [],
        "languages": [],
        "remakes": [],
        "rereleases": [],
    }


def write_record(record: dict[str, Any], output_dir: Path, overwrite: bool) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{record['id']}.json"
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} already exists; use --overwrite to replace it")
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(record, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return path


def import_entity(
    entity_id: str,
    language: str,
    output_dir: Path,
    write: bool,
    overwrite: bool,
) -> Path | None:
    main_entities = fetch_entities([entity_id], language)
    entity = main_entities.get(entity_id)
    if entity is None:
        raise ValueError(f"Wikidata entity {entity_id} was not found")

    referenced_ids = collect_referenced_entity_ids(entity)
    labels = fetch_entities(referenced_ids, language) if referenced_ids else {}
    record = build_record(
        entity,
        labels,
        language,
        build_relationship_lookup(output_dir),
    )
    if not write:
        print(json.dumps(record, ensure_ascii=False, indent=2))
        return None
    path = write_record(record, output_dir, overwrite)
    print(f"Wrote {path}")
    return path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create OGI game records from Wikidata entities."
    )
    parser.add_argument("entity_ids", nargs="*", help="Wikidata Q IDs to import")
    parser.add_argument("--search", help="Search Wikidata and list matching entity IDs")
    parser.add_argument("--limit", type=int, default=10, help="Maximum search results")
    parser.add_argument("--language", default="en", help="Wikidata label language")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_GAMES_DIR,
        help="Directory for generated JSON records",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write records; without this flag, print them to stdout",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing record with the same canonical ID",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.search:
        if args.entity_ids:
            raise ValueError("--search cannot be combined with entity IDs")
        if args.limit < 1 or args.limit > 50:
            raise ValueError("--limit must be between 1 and 50")
        for result in search_entities(args.search, args.language, args.limit):
            print(
                f"{result.get('id', '?')}\t{result.get('label', '')}"
                f"\t{result.get('description', '')}"
            )
        return 0

    if not args.entity_ids:
        raise ValueError("provide one or more Wikidata Q IDs, or use --search")

    for raw_entity_id in args.entity_ids:
        entity_id = raw_entity_id.upper()
        if not re.fullmatch(r"Q\d+", entity_id):
            raise ValueError(f"{raw_entity_id!r} is not a Wikidata Q ID")
        import_entity(
            entity_id,
            args.language,
            args.output_dir.resolve(),
            args.write,
            args.overwrite,
        )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (HTTPError, URLError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
