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

## License

MIT
