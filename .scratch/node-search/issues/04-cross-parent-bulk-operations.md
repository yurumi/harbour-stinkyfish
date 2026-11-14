# Support atomic cross-parent subtree Cut and Delete

Status: ready-for-agent

## Goal

Generalize node bulk operations to accept normalized roots from multiple
parents, preserving subtrees and order while remaining atomic and cycle-safe.

## Scope

- Add or generalize a NodeStore transfer operation for a caller-ordered set of
  roots from different source parents.
- Normalize selections so a selected ancestor covers selected descendants.
- Move each normalized root directly under one destination, preserving each
  subtree and submitted root order; append after existing destination children.
- Renumber every affected source sibling list and destination sibling list
  contiguously in one transaction.
- Reject invalid IDs and destinations equal to or beneath any moved root;
  rollback all changes on failure.
- Add an atomic bulk-delete operation for normalized roots, deleting each
  selected subtree once in one transaction.
- Keep existing single-parent transfer/delete contracts working.

## Acceptance criteria

- Temporary-SQLite tests cover mixed parents/types, preservation of subtree and
  typed rows, caller order, destination append, and contiguous source/destination
  positions.
- Ancestor/descendant overlap is normalized; selected descendant is not
  processed twice.
- Invalid IDs, cycle destinations, and forced mid-operation errors leave every
  affected row unchanged.
- Bulk Delete is all-or-nothing and removes all normalized subtrees and typed
  data, while unrelated data remains.
- Existing single-parent reorder and cut/paste tests continue to pass.

## Depends on

- None.
