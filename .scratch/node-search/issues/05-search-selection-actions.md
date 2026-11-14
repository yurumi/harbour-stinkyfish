# Add cross-parent selection and bulk actions to Search

Status: ready-for-agent

## Goal

Allow selection across Search result groups and expose only the bulk actions
that make sense for cross-parent results: Cut and Delete.

## Scope

- Reuse Selection Mode and per-row Select entry points on Search results.
- Keep Search Selection Mode local to Search; it must not activate normal
  NodePage sibling-reorder controls or change the hidden launch page's selection.
- Keep query, scope, filters, and displayed results fixed during selection.
- Support selection across different parent paths; retain standard per-node
  actions where applicable.
- In search selection mode expose Cut and Delete, but no reorder controls.
- Normalize ancestor/descendant selections before showing action count or
  dispatching an operation.
- Cut: stage normalized IDs in search hierarchy order, exit Search, and return
  to the NodePage that launched Search in Pending Cut mode.
- Delete: remorse-confirm once, call atomic subtree deletion, exit Selection
  Mode, retain Search and criteria, and refresh results on success; preserve
  selection/state and report failure on error.

## Acceptance criteria

- Mixed-parent results can be selected and visibly identified.
- Search criteria/results do not change while Selection Mode is active.
- No reorder actions appear; Cut/Delete require a non-empty normalized
  selection.
- Cut preserves result order and returns to the launch NodePage in Pending Cut
  mode.
- Delete asks for one confirmation, deletes atomically, keeps Search open,
  refreshes matching results, and exits Selection Mode.
- Failed operations do not silently clear selection or staged cut state.

## Depends on

- `.scratch/node-search/issues/02-live-search-page.md`
- `.scratch/node-search/issues/04-cross-parent-bulk-operations.md`
