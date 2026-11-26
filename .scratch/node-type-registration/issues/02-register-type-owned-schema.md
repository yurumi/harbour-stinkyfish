# Register type-owned schema initialization

Status: ready-for-agent

## Goal

Move typed-table creation and type-specific migration policy behind each
registered node type's schema contribution. Shared database initialization
should invoke contributions in registration order rather than contain
CHECK-specific branches or a hardcoded typed-table list.

## Acceptance criteria

- CHECK owns the schema declaration and migration that replaces its legacy
  boolean columns with `completion_action`.
- Existing CHECK rows preserve `is_checked` and receive `keep`; legacy option
  values are not mapped.
- Migration enforcement checks the actual expected schema, including the SQL
  allowed-value constraint, rather than returning based only on column names.
- Other node types' schemas are represented by their own contributions or an
  explicit no-op; shared initialization remains responsible for orchestration.
- Tests cover fresh database creation, legacy migration, idempotent re-open, and
  a malformed/incomplete new-schema table missing the expected constraint.
- Existing database compatibility and the full Python suite are preserved.

## Depends on

- [01 — Centralize Python node-type contributions](01-centralize-python-type-contributions.md)

## Comments
