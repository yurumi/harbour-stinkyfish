# Add transactional subtree Clone operation

Status: implemented

## Goal

Clone one or more selected node subtrees under a destination node atomically, preserving node types, typed data, and hierarchy without changing the originals or the database schema.

## Scope

- Add a public `NodeStore` operation that clones selected node roots to a destination parent.
- Accept roots from multiple source parents, preserving the submitted root order. Normalize overlapping selections so a selected descendant is not cloned twice when one of its ancestors is also selected.
- Recursively create new node IDs for every cloned root and descendant, preserve parent/child relationships within each cloned subtree, and append the cloned roots after the destination's existing children.
- Preserve supported node metadata and type-specific payload for every cloned node. Do not copy database IDs, parent IDs from the source tree, or sibling positions verbatim.
- Perform the full clone and destination ordering update in one transaction. A failure must leave the database unchanged.
- Validate node IDs and destination existence using the store's established validation conventions.
- Expose the operation through the existing Python entry-point structured result contract.
- Do not add database tables, columns, or migrations.

## Acceptance criteria

- Temporary-SQLite tests clone mixed-type roots from one and multiple parents, including nested descendants, and verify originals remain unchanged.
- Cloned roots preserve submitted source order and are appended after existing destination children; cloned descendants retain their original hierarchy and sibling order.
- Tests verify supported metadata and type-specific data are preserved for NOTE, TODO, CALC, CHECK, and any registered types with payload data.
- Selecting both an ancestor and its descendant produces only one cloned copy of that subtree.
- Invalid or missing node IDs and an invalid destination fail without writes.
- A forced failure during cloning rolls back every inserted metadata and typed-data row and leaves destination positions unchanged.
- The Python entry point returns the standard structured success or failure result.
- No schema changes are introduced.

## Depends on

- None.

## Comments

- The user-facing action is named **Clone here**. Adding that action to the Operations UI is a separate follow-up after this backend operation is available.
