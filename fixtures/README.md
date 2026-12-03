# Validation fixtures

These fixtures define the default record layout until a formal JSON Schema is
introduced.

## Valid fixtures

- `valid/complete-record.json` exercises multiple platforms, regions, credits,
  ratings, releases, identifiers, and assets. The canonical relationship fields
  are present with no unresolved target records.
- `valid/minimal-record.json` demonstrates the permitted unknown/empty state
  for every field.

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

`example.invalid` is reserved for examples and must not be treated as a real
metadata or asset source.
