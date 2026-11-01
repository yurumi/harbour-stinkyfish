# Heterogeneous node list and node-type behavior

Status: ready-for-agent

## Goal

Replace the NOTE-only, imperatively-created node rows with one ordered,
type-independent page-per-parent list that renders NOTE, TODO, CALC, and
unrecognized node types. Implement supported type-specific data and behavior
without changing the existing database schema.

The UI shape is validated by the reviewed prototype in
`prototypes/heterogeneous-listview/`; its result is recorded in
`docs/harbour-stinkyfish-list-prototype-handoff.md`.

## Domain language and decisions

- Use **node** and **node type** as defined in `GLOSSARY.md`.
- A page displays only its parent's direct children, sorted by `position` in
  sibling order. Opening any node, including an unknown type, displays that
  node's direct children on a new page. Back navigation returns to the prior
  page and list position.
- Each row has one shared shell for common display data, child count,
  navigation, and common context actions. An explicit internal QML mapping
  chooses NOTE, TODO, or CALC content; all other type strings use a visible
  fallback. Do not add plugin discovery or user-installable renderers.
- Descriptions are fully wrapped and content-sized. Row and list-item height
  must follow the loaded type renderer, with no description truncation,
  overlap, or clipping.
- Unknown node types retain and display shared metadata (including title,
  description, and child count), can be opened and deleted through common
  actions, and do not expose type-specific editing.
- Selection, cut/paste, and reordering are out of scope and must remain
  unavailable. Do not restore existing incomplete controls as part of this
  work.
- Preserve the existing database schema and data. No migration or schema
  version change is part of this feature.
- CALC evaluation follows accepted ADR
  `docs/adr/0002-calc-evaluation-model.md`: ordered-child fold, `Decimal`,
  invalid-result propagation, and display rounding as specified there.

## Functional requirements

### List data and ordering

1. `NodeStore.children_of(parent_id)` returns every direct child regardless of
   node type, ordered by `position`, with shared metadata and child count.
2. The QML list displays the returned sibling order without filtering NOTE,
   TODO, CALC, or unknown types. It uses a model-backed `SilicaListView` (or
   equivalent `ListView`), not one dynamically-created QML object per row.
3. The read model includes supported type-specific data: TODO status and mode;
   CALC operator, stored value, and evaluated display result/state. NOTE needs
   no extra display field. Unknown type-specific payload is not interpreted.
4. Nested pages request the selected node's direct children. Stale asynchronous
   responses must not replace a newer page/model result.

### Rendering and shared actions

1. Each delegate is a shared row shell whose `Loader` uses one explicit mapping
   for NOTE, TODO, CALC, and a fallback component.
2. Loader-selected content determines the row's content height. Wrapped
   descriptions and type-specific content contribute to the row height; all
   text remains visible.
3. The shared shell displays title and child count, and provides common open
   and delete actions. Opening is available for every type.
4. Type-specific editing is available only for supported types and is routed
   to the matching editor. Unknown rows have no edit action.
5. Deleting any node type uses the existing common delete operation and removes
   its descendants as the current backend contract specifies. Refresh the
   current parent list after successful deletion; report failures without
   silently removing the row.

### Supported type behavior

- **NOTE:** preserve the existing create/edit fields and priority behavior.
  NOTE remains creatable and editable through the existing dialog path.
- **TODO:** preserve the current database representation (`NodeDataTodo.status`
  and `NodeMetaData.mode`). Display the TODO progress/status in its renderer.
  Manual progress remains bounded to 0–100%; automatic progress remains based
  on TODO children as currently intended. Creating/editing TODO-specific data
  must update metadata and custom data transactionally. Do not reinterpret
  existing TODO rows or silently reset status/mode.
- **CALC:** preserve `NodeDataCalc.operator` and `value`. A value CALC displays
  its stored numeric value; an evaluated CALC displays the derived result from
  direct CALC children in sibling order. Non-CALC children do not participate.
  Invalid values/division propagate as specified in ADR 0002 and are shown as
  an invalid result state, not as a fabricated numeric value. CALC create/edit
  persists operator/value and shared metadata transactionally.
- Type-specific fields should be returned by the Python read path in a
  predictable shape suitable for QML. Database reads remain authoritative;
  do not persist derived CALC results.

## Non-goals

- Database migration or schema changes.
- Org export/import.
- Public or dynamically discovered plugins.
- Selection, cut/paste, reorder, or movement controls.
- Editing unknown node types or inventing unknown-type custom data.
- Redesigning the app's visual language beyond shared shell and type renderer
  needs.

## Compatibility and error behavior

- Existing databases and stored NOTE/TODO/CALC data remain readable without
  migration.
- Missing typed data on a malformed/legacy row must not make the whole list
  fail. Render shared metadata and a clear type-specific unavailable/invalid
  state; do not fabricate defaults and write them back during reads.
- Python entry points preserve the current structured `{success, error}` write
  result convention.
- List refreshes after create, edit, and delete preserve the current parent
  page; opening/back behavior is unchanged by type.

## Validation

- Python tests use temporary SQLite databases and cover all node types,
  position ordering, custom-data joins, transactional writes, deletion, and
  CALC evaluation/error propagation.
- Run the full Python test suite after backend changes.
- Build and run with the Sailfish OS 5.1.0.11 IDE emulator kit. Verify all four
  row categories in one list, ordering, varied wrapped heights, bidirectional
  scrolling, nested navigation/back, common delete, supported editors, unknown
  fallback, and preservation of existing records.
- Use the reviewed prototype as the runtime interaction baseline. Do not
  change its validated ListView/Loader shape without recording a reason.

## Ordered implementation tickets

1. `.scratch/heterogeneous-node-list/issues/01-typed-node-read-model.md`
2. `.scratch/heterogeneous-node-list/issues/02-shared-heterogeneous-list.md`
3. `.scratch/heterogeneous-node-list/issues/03-common-navigation-and-delete.md`
4. `.scratch/heterogeneous-node-list/issues/04-todo-data-and-editor.md`
5. `.scratch/heterogeneous-node-list/issues/05-calc-data-and-evaluation.md`
6. `.scratch/heterogeneous-node-list/issues/06-type-editing-and-regression-validation.md`

Tickets are ordered by dependency. Each ticket has a testable completion
boundary; the final ticket integrates the supported editing flows and runs the
full target-kit regression pass.
