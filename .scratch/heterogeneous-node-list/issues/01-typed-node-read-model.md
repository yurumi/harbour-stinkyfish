# Add type-specific data to the node read model

Status: implemented

## Goal

Return all direct children in sibling order with shared metadata, child count,
and the persisted fields needed to render NOTE, TODO, CALC, and unknown node
types, without changing the database schema.

## Scope

- Extend `NodeStore.children_of` and the single-node read path as needed to
  include TODO `status` and CALC `operator` and `value` in a nested `payload`
  field. Keep `mode` as the existing shared top-level field.
- Preserve shared fields and aliases currently consumed by QML, including
  `parent_id` and `num_children`.
- Include every node type and keep `ORDER BY position` semantics.
- Handle a missing typed-data row as absent data rather than failing the entire
  page read. Represent absent type-specific data as an empty `payload` mapping
  (`{}`); PyOtherSide omits dictionary entries whose value is Python `None`, so
  `null` does not survive the Python-to-QML bridge as an explicit value. Do not
  write defaults during reads.
- Do not implement QML rendering, new writes, migration, or CALC evaluation in
  this ticket.

## Acceptance criteria

- Temporary-SQLite tests cover NOTE, TODO, CALC, and an unknown type as
  siblings inserted out of order; results are in ascending sibling position.
- TODO and CALC custom fields appear on the matching node only; absent custom
  rows yield `payload: {}`. NOTE and unknown nodes also have `payload: {}`.
- `num_children` remains correct for mixed child types.
- `node_by_id` (if used by nested page headers or editors) exposes the same
  shared/type-specific data contract.
- Existing tests pass and the schema remains unchanged.

## Depends on

None.
