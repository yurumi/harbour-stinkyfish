# Verify CHECK delete completion flow

Status: implemented

## Goal

Strengthen coverage for the CHECK delete interaction beyond the backend guard:
verify that its delete operation removes the CHECK and its subtree while
preserving the order of the remaining siblings.

## Acceptance criteria

- Rename the backend guard test to describe that the `delete` action cannot
  transition to the checked state; do not describe the obsolete two-boolean
  precedence model.
- Add an integration-level test for the public delete operation used by the
  delete interaction. Verify that it removes the CHECK and its descendants and
  leaves the remaining siblings in their existing order.
- Prefer a QML interaction test if the project has a usable harness; otherwise
  document the harness limitation and test the public `delete_nodes` bridge
  operation without asserting private implementation details.
- Keep the existing backend guard test against callers bypassing the UI.

## Comments

- Refreshed the ticket around the single `completion_action` value rather than
  the former two-boolean precedence model. No QML test files are present, and
  the available `qmltestrunner` wrapper points to a missing Qt binary; use the
  public `delete_nodes` bridge operation for integration coverage.
- Renamed the backend guard regression and added a bridge-level subtree-delete
  test that verifies sibling order is preserved. Validation: 146 Python tests
  passed; `git diff --check` passed.
