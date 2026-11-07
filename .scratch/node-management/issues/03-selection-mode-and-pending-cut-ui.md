# Add Selection Mode and pending-cut interaction

Status: ready-for-agent

## Goal

Expose sibling reorder and subtree Cut/Paste through the current node-page UI, with transient selection and pending-cut state.

## Scope

- Add Selection Mode entry to the node page pull-down menu.
- In Selection Mode, row taps toggle selection only; selection is scoped to the current page's direct siblings. Show selected rows by highlight and hide row context menus.
- Open a top docked panel with selected count and Cut, plus a bottom docked panel with Up, Down, Top, and Bottom. Disable operations for an empty selection and disable movement at the corresponding boundary.
- Swiping the top panel upward or bottom panel downward exits Selection Mode, clears selection, and closes both panels. Normal back navigation clears the temporary selection and navigates back.
- Keep Selection Mode and the same selection active after successful reorder; report errors in the mode UI while keeping selection on failure.
- On Cut, store only selected root IDs and their source order in in-memory application state; do not mutate storage. End Selection Mode, close the bottom panel, and keep a top panel visible across node-page navigation with cut count, Paste, and Cancel.
- Dim staged rows only; prevent opening them and suppress their row actions. Keep other non-cut nodes navigable. Suppress all row context menus and prevent re-entering Selection Mode while a cut is pending.
- Paste into the current page's parent through the backend operation. On success clear pending state and refresh the destination page. On failure retain pending state and show an error. Cancel clears pending state without changing navigation or persisted node positions.
- Discard pending state when the application restarts.
- Update translations and retain the existing heterogeneous node list behavior.

## Acceptance criteria

- Emulator interaction confirms Selection Mode can be entered only when no cut is pending; tapping rows changes selection without opening them.
- Selection count, selection highlight, enabled/disabled movement actions, and simultaneous top/bottom panel layout are clear and usable on the target device.
- Dismissing either panel by its native gesture closes both and exits Selection Mode; back clears selection and navigates back.
- Successful reorder refreshes the list while retaining selected nodes and mode; failures leave the list unchanged and selection active with an error.
- Cut does not change the source database or positions. Cut rows are visibly dimmed, non-openable, and have no actions.
- Pending-cut controls remain visible on every node page; navigation to a destination remains possible; Paste appends and refreshes, while Cancel leaves the user on the current page.
- Paste failure retains pending state; restarting the app discards pending state while persisted nodes remain unchanged.
- No row context menus or additional Selection Mode can be invoked while a cut is pending.

## Depends on

- 01 — transactional sibling reorder operations.
- 02 — transactional subtree Cut/Paste operations.
