# Integrate and validate node management

Status: ready-for-agent

## Goal

Verify sibling reorder and Cut/Paste as one complete behavior slice and preserve existing node-list functionality.

## Scope

- Add or refine cross-boundary tests where store operations, Python entry points, and QML state transitions interact.
- Validate behavior for NOTE, TODO, CALC, and unknown node types in mixed sibling lists.
- Validate CALC results after sibling reorder using the existing evaluation semantics.
- Perform target-kit build and emulator interaction pass for Selection Mode, panel gestures, reorder, Cut, navigation, Paste, Cancel, and failure feedback.
- Resolve integration defects without changing the agreed feature contract; record any proposed contract change for user review before expanding scope.

## Acceptance criteria

- Full Python test suite passes.
- Sailfish OS 5.1.0.11 target build succeeds and emulator testing confirms the complete node-management flow.
- Existing mixed-type rendering, child navigation, back behavior, delete behavior outside Selection Mode/pending Cut, and unknown-node fallback still work.
- No QML runtime warnings or stale asynchronous list responses are introduced by the new refresh paths.
- Database schema remains unchanged and existing database contents remain readable.

## Depends on

- 01 — transactional sibling reorder operations.
- 02 — transactional subtree Cut/Paste operations.
- 03 — Selection Mode and pending-cut UI.
