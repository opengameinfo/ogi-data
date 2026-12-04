# Validation fixtures

These fixtures define the default record layout until a formal JSON Schema is
introduced.

## Valid fixtures

- `valid/complete-record.json` exercises multiple platforms, regions, credits,
  ratings, releases, identifiers, and assets. The canonical relationship fields
  are present with no unresolved target records.
- `valid/minimal-record.json` demonstrates the permitted unknown/empty state
  for every field. Unavailable assets are omitted, so `assets` is empty.

## Invalid fixtures

Each file isolates one rule the future validator must enforce:

- `invalid/identifier-outside-record-platforms.json`: identifier platforms must
  be a subset of the record platforms.
- `invalid/release-outside-record-platforms.json`: release platforms must be a
  subset of the record platforms.
- `invalid/invalid-date.json`: release dates must be real ISO 8601 calendar
  dates.
- `invalid/snake-case-field.json`: record and nested field names must be
  camelCase.
- `invalid/removed-legacy-fields.json`: `tags` and `languages` are not part of
  the current format.

The current format does not include `tags` or `languages`. Asset records contain
only available `icon` and `splash` entries; each entry has `uri`, `source`, and
`license`, where an unknown license is `null`.

`example.invalid` is reserved for examples and must not be treated as a real
metadata or asset source.
