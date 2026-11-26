# Verify CHECK delete completion flow

Status: ready-for-agent

## Goal

Strengthen coverage for the delete completion action beyond the backend guard:
verify that completing a CHECK through the delete interaction removes the
CHECK and its subtree, preserving the prior behavior where delete took
precedence over move-to-end.

## Acceptance criteria

- Rename or replace the regression test so it describes the exclusive
  completion-action contract rather than the old two-boolean state.
- Add an integration-level test for the delete path that verifies the CHECK
  subtree is deleted and that the path cannot also move the CHECK to the end.
- Prefer a QML interaction test if the project has a usable harness; otherwise
  document the harness limitation and test the closest public backend operation
  without asserting private implementation details.
- Keep the existing backend guard test against callers bypassing the UI.

## Comments
