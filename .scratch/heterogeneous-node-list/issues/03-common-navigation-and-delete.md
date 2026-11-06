# Keep navigation and deletion type-independent

Status: implemented

## Goal

Ensure common open and delete actions work for every row type, and nested pages
show the selected node's direct children without losing the prior list state.

## Scope

- Push a page for any node, including unknown types; load that node's direct
  children in sibling order.
- Use asynchronous request identity/stale-response protection for list loads.
- Expose the existing common delete operation through the shared shell/context
  action for NOTE, TODO, CALC, and unknown nodes.
- Refresh the current parent's list only after successful delete; preserve
  error reporting and descendant deletion semantics.
- Keep back navigation returning to the previous page/list position.
- Do not implement edit actions or enable selection/cut/reordering.

## Acceptance criteria

- Emulator test opens one node of each supported type and an unknown node;
  each second page contains that node's direct children only, in sibling
  order.
- Back returns to the prior page and its prior scroll location.
- A deliberately delayed/stale list callback cannot overwrite the current
  page's model.
- Common delete removes each supported node type and descendants, then
  refreshes the parent list; a failed delete leaves the row visible and reports
  the failure.
- Unknown rows expose open/delete but no type-specific edit action.
- Existing Python deletion tests and Sailfish target build pass.

## Comments

- Added a shared, remorse-confirmed Delete action to `NodeRow`; it is available
  for supported and unknown types. Successful deletes refresh the current
  parent's list, while failures remain visible on the row.
- Added Python coverage for deleting a mixed NOTE/TODO/CALC/unknown subtree and
  for returning a failed delete result without removing the node. The full
  Python suite passes.
- Emulator navigation/scroll verification and Sailfish target build remain
  pending: this environment has no `sfdk` or Sailfish SDK headers, and the host
  qmake build stops at missing `sailfishapp.h`.

## Depends on

- 02 — shared heterogeneous list.
