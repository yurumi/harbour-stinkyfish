# Add transactional subtree Cut/Paste operations

Status: implemented

## Goal

Move one or more selected sibling subtrees under a destination node atomically, with append semantics and no schema changes.

## Scope

- Add a public node-store operation that moves selected sibling roots to a destination parent.
- Preserve each moved root's descendants, typed data, and internal hierarchy; change only the moved roots' parent and sibling position.
- Append moved roots after destination children in their source sibling order, and renumber affected source/destination sibling lists contiguously in one transaction.
- Support same-parent moves by appending the selected roots after the remaining siblings.
- Reject a destination that is a moved root or its descendant, preventing hierarchy cycles.
- Expose the operation through the existing Python entry-point result contract.
- Do not persist pending-cut state or implement the QML cut bar in this ticket.

## Acceptance criteria

- Temporary-SQLite tests move mixed-type roots with multiple descendant levels and verify all moved subtrees and type-specific data remain intact.
- Existing destination children remain ahead of moved roots; moved roots preserve their original sibling order.
- Source and destination positions are contiguous after success, including same-parent append.
- A cycle-producing request and invalid node/destination requests fail without writes.
- A forced failure partway through the operation rolls back parent IDs and positions for every affected sibling list.
- Entry-point success and failure use the established structured result convention.
- No database schema changes are introduced.

## Depends on

- None.

## Comments

- Implemented `NodeStore.transfer_nodes_to_parent` with transactional source/destination renumbering, same-parent append behavior, destination/cycle validation, and a structured Python entry point. Temporary-SQLite tests cover mixed typed subtrees, source-order append, invalid requests, rollback, and moving every source child. Full Python suite passes (95 tests).
