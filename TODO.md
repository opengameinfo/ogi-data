# OGI Data roadmap

## Milestone 1: trustworthy record contract

**Goal:** contributors can add a game record and receive actionable local and
CI validation without relying on the website repository.

### Schema and identity

- [ ] Decide required and optional fields.
- [ ] Add a versioned JSON Schema.
- [ ] Publish compatibility guarantees for schema versions.
- [ ] Define controlled values for platforms, regions, genres, modes, rating
      systems, languages, identifier systems/types, and asset licenses.
- [ ] Define release, edition, remake, and rerelease semantics.
- [ ] Validate canonical relationship targets and cycles.
- [ ] Define collision handling for identical title/year slugs.

### Validation

- [x] Add dependency-free game-record validation.
- [x] Add focused valid and invalid fixtures.
- [ ] Validate controlled vocabulary and required nested asset/identifier
      fields.
- [ ] Validate all relationship targets once the record set supports it.
- [ ] Enforce the fixture suite as an automated behavioral test.

### Contributions

- [ ] Add contribution instructions and a first-record walkthrough.
- [ ] Add a pull-request template requesting metadata sources.
- [ ] Document field-level source and provenance expectations.
- [ ] Document unknown/null/omitted value policy.

## Key modeling decisions

- Is a canonical record a title, edition, or release?
- Which values are globally controlled versus extensible?
- How should aliases and regional names be represented?
- How should artwork provenance and licensing be recorded?
- How should a single vendor code map to one record when remakes or regional
  variants share product identifiers?
