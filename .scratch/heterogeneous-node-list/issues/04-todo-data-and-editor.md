# Persist and edit TODO node data

Status: implemented

## Goal

Complete the TODO vertical slice using the existing metadata schema and
`NodeDataTodo` table, preserving current status and mode semantics.

## Scope

- Add transactional create/update operations for TODO shared metadata and
  custom `status` data through `NodeStore` and structured Python entry points.
- Expose a TODO-specific create/edit UI, and render status/progress in the TODO
  component used by the heterogeneous list.
- Preserve `NodeMetaData.mode`; manual progress is bounded to 0–100%, and
  automatic progress follows the existing intended aggregation over TODO
  children. Do not reset values on an unrelated edit.
- No schema changes, selection/reordering, or CALC work.

## Acceptance criteria

- Temporary-SQLite tests verify TODO create/update atomically writes metadata
  and `NodeDataTodo.status`, preserves sibling position on update, and retains
  `mode` and status when unchanged.
- Tests cover manual status boundaries (0 and 100) and automatic progress
  aggregation over TODO children; non-TODO children do not count.
- Existing TODO rows with data remain unchanged and display their current
  status/progress.
- Sailfish emulator can create and edit a TODO; after save and navigation, the
  updated title, description, status, mode, and child count are reflected.
- NOTE behavior and the shared list remain functional.

## Comments

- Added `compute_progress` and `enrich_todo_payload` in `todo_store.py` and wired `NodePayloadSpec.enrich_payload` in `node_store.py` so automatic TODO nodes (`mode == 1`) derive `payload['progress']` from direct and nested TODO children while ignoring non-TODO children.
- Updated `TodoRowContent.qml` to display `TODO · %1%` for both manual and automatic modes, distinguishing automatic mode with italic text (`font.italic: content.payload.progress_mode === 1`).
- Added temporary-SQLite test coverage for automatic TODO progress aggregation over mixed child types. Full Python test suite passes (48 tests).

## Depends on

- 01 — type-specific read model.
- 02 — shared list and TODO renderer.
- 03 — common navigation/actions.
