# Preserve independent remorse timers during node deletion

Status: implemented

## Goal

Allow multiple row deletions to have independent, concurrently running Sailfish
remorse timers. When one timer expires and its node is deleted, other pending
timers must continue and remain cancellable.

## Scope

- Use the canonical Silica `ListItem.remorseDelete()` flow for per-row deletion, including context-menu deletion and CHECK/TODO completion actions configured to delete.
- Capture the target node ID when each remorse action is requested; callbacks must delete only that node and its subtree.
- Replace whole-array list refreshes that destroy unaffected row delegates with incremental reconciliation keyed by node ID. Refreshing after one deletion must preserve other rows and their active remorse state.
- Preserve current error handling: failed deletions keep the affected node visible and report an error.
- Keep the existing backend deletion semantics and database schema unchanged.

## Acceptance criteria

- Starting remorse deletion for two or more rows creates independent timers.
- Letting one timer expire deletes only its captured node and descendants; the other timer(s) remain active for their original duration and can still be canceled.
- Canceling a remaining timer leaves that node and its subtree unchanged.
- The behavior works for context-menu Delete and CHECK/TODO auto-delete-on-completion paths.
- A successful deletion updates the visible list without replacing unaffected delegates or resetting their remorse state.
- A failed deletion leaves the row visible and presents the existing error feedback.
- Existing navigation, list order, selection/action modes, and scrolling remain correct after deletion and refresh.
- Full Python tests pass, Sailfish target build succeeds, and on-device/emulator testing on the supported Sailfish version validates overlapping timers for all in-scope paths.
- No new runtime warnings or schema changes are introduced.

## Implementation notes

- Prefer Silica's `ListItem.remorseDelete()` for list-row deletion and let Silica manage the remorse item's lifecycle.
- Reconcile refreshed node data against a stable model by node ID; remove only missing nodes and update or insert changed nodes without replacing surviving model entries wholesale.
- Verify callback independence and delegate lifetime on the actual target Sailfish version rather than assuming behavior from a different Silica release.
