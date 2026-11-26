# Centralize CHECK creation default resolution

Status: implemented

## Goal

Resolve the CHECK completion action default at one Python boundary used by all
creation paths, rather than repeating a fallback in the entry point and store.

## Acceptance criteria

- Creation with an omitted action uses the registered CHECK settings default.
- Explicit valid actions remain honored; invalid values follow the existing
  validation/error convention.
- No duplicate fallback literal remains in the entry point and CHECK store.
- Tests cover the Python entry point and direct store creation with omitted and
  explicit actions.

## Comments

- CHECK creation now resolves omitted actions in `CheckStore.create()` from the
  registered CHECK settings; the entry point passes omitted actions through.
  Tests cover configured and explicit actions through the entry point and
  direct store, plus invalid-action errors. Validation: 145 Python tests passed;
  `git diff --check` passed.
