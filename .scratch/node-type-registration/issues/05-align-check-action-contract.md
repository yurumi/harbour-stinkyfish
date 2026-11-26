# Align CHECK completion-action contract

Status: implemented

## Goal

Reduce drift between CHECK completion-action values and defaults in Python,
SQLite, and QML, and avoid maintaining separate ordered option lists in the
per-CHECK form and global settings UI.

## Acceptance criteria

- The allowed values (`keep`, `move_to_end`, `delete`) and default (`delete`)
  agree across Python validation, store behavior, SQL constraint, and QML.
- Both QML selectors present the same values in the same order with labels
  “Keep in place”, “Move to end”, and “Delete”.
- Tests catch drift between Python values/defaults, the SQL constraint, and QML
  values/menu options to the extent those are statically inspectable.
- Delete remains the default and old boolean settings are not compatibility
  mapped.

## Comments

- Implemented shared Python/SQLite/QML CHECK action values and the `delete`
  default, consolidated both QML menus into one selector, and added contract and
  store-default regression tests. Validation: 144 Python tests passed;
  `git diff --check` passed.
