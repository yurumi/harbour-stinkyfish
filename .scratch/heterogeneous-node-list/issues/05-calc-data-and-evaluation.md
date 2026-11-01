# Persist CALC data and evaluate CALC nodes

Status: ready-for-agent

## Goal

Complete the CALC vertical slice using the existing `NodeDataCalc` table and
the accepted CALC evaluation model in ADR 0002.

## Scope

- Add transactional CALC create/update operations for shared metadata and
  `operator`/`value` custom data, exposed through structured Python entry
  points.
- Evaluate CALC nodes in Python using the existing ADR semantics; return
  derived display state from reads without persisting results.
- Render operator/value and evaluated result or invalid state in the CALC
  component; add CALC-specific create/edit UI.
- No schema changes, selection/reordering, or changes to NOTE/TODO semantics.

## Acceptance criteria

- Tests cover value CALC and evaluated CALC, recursive ordered children,
  ignored non-CALC children, zero-based ordered folding, and ADR rounding.
- Invalid numeric input, division by zero, and invalid child results produce
  the ADR-defined invalid state and propagate to evaluated parents; no
  fabricated/persisted result is returned.
- CALC create/update writes metadata and custom data transactionally and
  retains sibling position on update.
- Existing CALC data is readable and emulator UI displays the correct stored
  operator/value and derived result. Creating/editing CALC survives navigation
  and application restart.
- Full Python test suite and Sailfish OS 5.1.0.11 target build pass.

## Depends on

- 01 — type-specific read model.
- 02 — shared list and CALC renderer.
- 03 — common navigation/actions.
