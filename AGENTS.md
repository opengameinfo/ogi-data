# AGENTS.md

## Project goal

OGI Data is the canonical, community-maintained source of Open Game Info
records. Keep the core dependency-free and suitable for direct static use.

## Repository layout

- `games/`: canonical game JSON records.
- `fixtures/`: valid and invalid examples defining validation behavior.
- `scripts/validate_data.py`: local and CI validation entry point.
- `TODO.md`: data-model roadmap.

## Data rules

- Preserve JSON records as human-readable UTF-8 with two-space indentation.
- Match each record's canonical `id` to its filename.
- Store vendor or platform codes in `identifiers`, never in canonical `id`.
- Scope identifiers with `platforms` and, when relevant, `regions`.
- Use camelCase field names and plural arrays for multiple credits, releases,
  ratings, and relationships.
- Keep release and identifier platforms within top-level `platforms`.
- Represent available artwork as `icon` or `splash` objects with non-empty
  `uri` and `source`, plus a `license` string or `null`; omit unavailable assets
  and use an empty `assets` object when none are known.
- Do not add `tags` or `languages` to records; they are not part of the current
  format.
- Store remakes and rereleases as separate records with independent platform
  subsets and identifiers.
- Use canonical IDs for game relationships and series slugs for `gamesSeries`.
- Prefer `null` or an omitted optional field over invented values.
- Use ISO 8601 dates and consistently cased controlled vocabulary.
- Do not commit unlicensed artwork; remote assets need clear provenance and
  licensing.

## Validation

Run:

1. `python scripts\validate_data.py`
2. `python -m json.tool <changed-json-file>`
3. `git diff --check`

Changes that alter validation behavior require a focused fixture.

## Contribution expectations

- Update documentation whenever the record format changes.
- Explain non-obvious metadata decisions and cite authoritative sources.
- Do not add generated website artifacts or frontend code here.
