# OGI Data

Canonical game information for **Open Game Info (OGI)**.

The browser frontend consumes this repository from
[opengameinfo/ogi-web](https://github.com/opengameinfo/ogi-web). This repository
owns game records, validation behavior, fixtures, and the eventual schema.

## Record layout

Each record in `games/` is a human-readable JSON file. Its canonical `id` must
match the filename:

```text
games/half-life-1998.json
```

`games/half-life-1998.json` demonstrates the proposed version 1 layout. Vendor,
store, and platform identifiers are separate from the canonical ID and may be
scoped to platforms and regions.

Remakes and rereleases are separate records with independent platform subsets
and identifiers. `predecessor`, `successor`, `remakes`, and `rereleases` refer to
canonical OGI IDs.

## Validation

```sh
python scripts/validate_data.py
```

The `fixtures/` directory documents valid record shapes and focused invalid
cases before a formal JSON Schema is introduced.

## Importing basic metadata from Wikidata

`scripts/import_wikidata.py` creates metadata-only records from Wikidata. It
does not import descriptions beyond Wikidata's short CC0 description or any
artwork. Unknown values remain empty or `null`.

Search for an entity before importing it:

```sh
python scripts/import_wikidata.py --search "Half-Life 2"
```

Preview a record by Wikidata Q ID:

```sh
python scripts/import_wikidata.py Q193581
```

Write one or more reviewed records:

```sh
python scripts/import_wikidata.py --write Q193581 Q1168341
```

The importer does not overwrite existing files unless `--overwrite` is given.
Wikidata dates with only month or year precision are not emitted as release
dates because OGI release dates require a complete ISO 8601 date. They may still
provide the canonical slug's year. Relationships are linked only to existing
OGI records that already contain the corresponding Wikidata identifier.

## License

MIT
