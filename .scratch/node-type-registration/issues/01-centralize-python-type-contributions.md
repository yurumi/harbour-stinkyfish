# Centralize Python node-type contributions

Status: ready-for-agent

## Goal

Make the static Python node-type registration contract describe schema
initialization/migrations, typed payload hydration, and typed-data cleanup, then
have shared modules compose those contributions instead of maintaining parallel
per-type integration lists.

This is the parent ticket for:

- [02 — Register type-owned schema initialization](02-register-type-owned-schema.md)
- [03 — Register typed payload hydration](03-register-payload-hydration.md)
- [04 — Derive typed-data cleanup from registration](04-register-typed-data-cleanup.md)

## Acceptance criteria

- All three sub-issues are complete and their behavior is covered by tests.
- `node_types/registry.py` (or a narrowly scoped descriptor module) provides a
  discoverable, statically registered contribution contract for each concern.
- Shared orchestration has no per-node-type schema, payload-reader, or
  typed-table cleanup switch/list.
- NOTE, TODO, CALC, CHECK, and unknown-type behavior remain compatible.
- The full Python test suite and `git diff --check` pass.

## Notes

- Keep shared hierarchy and transaction behavior in shared modules.
- A type may explicitly contribute no schema or typed payload.
- Do not add runtime plugin loading or a generated QML/Python registry.

## Comments
