# Integrate supported node editors and validate the full list

Status: implemented

## Goal

Complete the NOTE/TODO/CALC heterogeneous-node experience, ensuring type-aware
editing dispatch and consistent refresh/error behavior across the supported
types while unknown nodes remain safe and visible.

## Scope

- Route shared edit affordance to NOTE, TODO, or CALC editor based on node type.
- Do not show or invoke an editor for an unknown node type.
- Refresh the correct parent list after successful create/edit and preserve
  page-per-parent navigation.
- Keep common delete behavior available for all types.
- Run complete backend and target-kit regression validation.

## Deferred / out of scope

- Visible save-error presentation is deferred to a future ticket/session.
- Selection, cut/paste, and reordering are future features; do not remove or
  implement their existing entry points as part of this ticket.
- The prototype handoff documents the prototype and does not need a production
  implementation update.

## Acceptance criteria

- Emulator edit action opens the matching editor for NOTE, TODO, and CALC; an
  unknown node has no type-specific editor action.
- Successful saves refresh the current page and preserve sibling order and
  scroll/navigation context.
- Full interaction pass covers mixed root list, long descriptions, scrolling,
  nested children, back, create/edit each supported type, delete each supported
  type, and unknown fallback/open/delete. Verified by the user in the emulator.
- Existing data for all types remains intact with no migration/schema changes.
- Full Python tests pass and the Sailfish OS 5.1.0.11 IDE build/run succeeds
  without new QML runtime warnings.

## Depends on

- 02 — shared heterogeneous list.
- 03 — common navigation/actions.
- 04 — TODO data and editor.
- 05 — CALC data and evaluation.
