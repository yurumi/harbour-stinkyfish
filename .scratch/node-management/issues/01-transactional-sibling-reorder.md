# Add transactional sibling reorder operations

Status: implemented

## Goal

Persist single- and multi-node sibling reordering according to the agreed group movement rules, without changing parent relationships.

## Scope

- Add a public node-store operation for moving a selected set of direct siblings Up, Down, Top, or Bottom.
- Require unique, existing node IDs that all share the same parent; reject invalid operations without writes.
- Apply Up/Down by moving selected nodes one sibling position toward the requested boundary where possible, then stably compacting them in original order at the furthest position reached. Preserve unselected order.
- Apply Top/Bottom by compacting selected nodes at the requested end, preserving selected and unselected relative order.
- Persist the result atomically and renumber the sibling list contiguously from zero.
- Expose the operation through the existing Python entry-point result contract.
- Do not implement QML Selection Mode in this ticket.

## Acceptance criteria

- Temporary-SQLite tests verify one-node and multi-node Up/Down/Top/Bottom behavior, including noncontiguous selections and boundaries.
- The example `A*, B, C*, D` moved down becomes `B, D, A*, C*`.
- Selected nodes retain their relative order; unselected siblings retain their relative order; mixed and unknown node types participate in the same order.
- Parent IDs and descendant relationships remain unchanged; positions are contiguous after success.
- Boundary no-ops are reported consistently so QML can disable those actions; invalid requests do not mutate data.
- A forced write failure rolls back the entire reorder. The entry point returns `{success: false, error: ...}` for failures and `{success: true}` for success.
- Reordering CALC siblings changes the derived CALC result when the accepted evaluation model says order affects it.

## Depends on

- None.

## Comments

- Implemented transactional sibling reordering through `NodeStore.move_nodes_in_direction` and the Python entry point. Added SQLite coverage for movement rules, validation, rollback, mixed and unknown node types, and evaluated CALC results. Full Python test suite passes (82 tests). Test coverage commit: `016afd6`.
