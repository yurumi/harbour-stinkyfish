# Adding a persisted node type

This guide describes the end-to-end work for adding a node type with its own
persisted fields. It applies to future features; the “no schema change or
migration” restriction in the heterogeneous-list feature is specific to that
feature, not a permanent rule for new node types.

Use the project vocabulary in `GLOSSARY.md`: a **node** has shared metadata and
a **node type** determines its type-specific data and behavior.

## First decide the contract

Before changing code, write down:

- The type identifier (for example, `CHECKLIST`) and its shared metadata.
- Which fields are type-specific, their storage types, nullability, and valid
  values.
- How create, read, update, and delete behave, including behavior for missing
  or malformed typed-data rows.
- How old databases acquire the new storage and what happens if migration
  fails.
- The user-visible rendering and editing behavior, or the fallback behavior if
  the type is recognized but not yet fully supported.

Keep shared fields such as `id`, `parent_id`, `position`, `type`, `title`,
`description`, `priority`, `due_date`, `mode`, and `num_children` at the node's
top level. Return type-specific fields under `payload`, for example:

```python
{
    'id': 17,
    'type': 'CHECKLIST',
    'parent_id': 3,
    'position': 0,
    'num_children': 2,
    'payload': {'checked_count': 1},
}
```

For a known type whose typed row is absent, and for types without a supported
typed payload, use `payload: {}`. Do not put Python `None` values in a returned
dictionary expecting them to arrive in QML as `null`: the PyOtherSide bridge
omits dictionary entries with `None` values. Keep missing data distinguishable
from fabricated defaults by leaving the relevant key out of the empty mapping.

## Implementation checklist

### 1. Define the database change and migration

Typed data is stored separately from shared metadata (currently in tables such
as `NodeDataTodo` and `NodeDataCalc`). Put a type's schema declaration and any
migration in `python/harbour_stinkyfish/node_types/<type>/schema.py`, exposed as
`initialize_schema(connection)`. The shared `database.initialize_database()`
creates `NodeMetaData`, then invokes the schema initializers from the static
`NODE_TYPE_DEFINITIONS` registration in
`python/harbour_stinkyfish/node_types/registry.py`.

For a new type with its own fields:

- Add a typed-data table keyed by the node's `refId`, with a foreign key to
  `NodeMetaData(id)` and the intended deletion behavior.
- Define a `TYPED_DATA_TABLE` constant with the table name and use it in the
  schema declaration and the type's registration contributions.
- Set `schema_initializer` to the type's initializer in `NodeTypeDefinition`.
  Use `None` when the type has no schema contribution.
- Track and apply schema changes before normal reads/writes. Make each
  initializer safe to run on both fresh and existing databases, preserve
  existing node and typed data, and ensure a failed migration does not appear
  successful. `NodeStore` construction invokes database initialization even
  when the database file already exists.
- Do not silently create typed rows or write type defaults during reads.

If the change also introduces new node records from an existing data source,
specify how those records and their type-specific fields are migrated. A table
creation migration alone does not populate typed data for existing nodes.

### 2. Add backend persistence and reads

Put type-specific create/update behavior in
`python/harbour_stinkyfish/node_types/<type>/store.py`. These stores use the
shared `NodeWriter` for transactional metadata and typed-data writes:

- Add create/update operations that write shared metadata and typed data in one
  transaction. Preserve sibling positions on updates; allocate a position on
  creation according to the existing sibling-order rules.
- Keep shared hierarchy operations in `NodeStore`; use its public
  `children_of()` and `node_by_id()` methods to verify read behavior.
- Define a `NodePayloadSpec` in the type's `payload.py` for its table, SQL
  alias, selected fields, and optional enrichment. Register it as
  `payload_spec`; use `None` when the type contributes no read payload.
- Register the typed table as `typed_data_table`. When the payload spec uses
  that table, keep both declarations consistent. Use `None` for a type with no
  typed table.
- Do not add per-type table or field mappings to `NodeRecordReader`, and do not
  add a per-type cleanup list to `NodeStore.delete_nodes()`. The shared reader
  composes registered payload specs, and deletion composes registered typed
  tables.
- Treat a missing typed-data row as absent data rather than failing the read.
  Unknown node types remain visible with an empty `payload` mapping. Do not
  infer or persist defaults from missing rows.

The static Python registration entry brings the contributions together:

```python
NodeTypeDefinition(
    type_id='CHECKLIST',
    store_type=CheckListStore,
    schema_initializer=initialize_checklist_schema,
    payload_spec=CHECKLIST_PAYLOAD_SPEC,
    typed_data_table=CHECKLIST_TYPED_DATA_TABLE,
)
```

Use `None` for any contribution the type does not have. Keep each type's schema
and payload definitions with that type; `node_types/registry.py` is the single
static registration point consumed by shared database initialization,
record-reading, and deletion code.

### 3. Expose operations to QML

In `python/harbour_stinkyfish/entry_point.py`, add or extend Python entry
points for the type's create/update operations. Follow the existing structured
write result convention (`{'success': True, ...}` or
`{'success': False, 'error': ...}`). Read entry points should continue returning
the same node contract used by `NodeStore`.

In `qml/harbour-stinkyfish.qml`, add facade methods if QML needs to call those
operations. Keep database work in Python; do not create a second write path in
QML JavaScript.

### 4. Add type-specific UI behavior

- Add the type and its form, row-content, and optional settings component paths
  to `qml/js/NodeTypeRegistry.js`.
- Add type-owned UI components under `qml/node-types/<type>/`. Shared hosts
  such as `qml/delegates/NodeRow.qml` and the node pages load components from
  the QML registry. Unknown types should retain the common fallback rather than
  being filtered out.
- Add an editor/create flow only if the type is meant to be user-creatable or
  editable. Wire it through the QML facade and Python entry point.
- Preserve common navigation, child count, and delete behavior. Type-specific
  rendering must not duplicate common row actions.
- Include any new QML files in `harbour-stinkyfish.pro` if they are not already
  included by its packaging setup.

### 5. Test the complete slice

Add temporary-SQLite tests in `python/tests/test_node_store.py` for:

- A fresh database containing the new table.
- Migration of a database created with the previous schema, preserving old
  rows and making the new storage usable.
- Read results from both `children_of()` and `node_by_id()`, including the
  nested `payload` shape and absent typed-data behavior.
- Create/update transaction behavior, validation failures, and preservation of
  sibling position.
- Deletion of the node's typed row and descendants' typed rows.
- Mixed node types and sibling order, ensuring shared child counts include all
  child types.

Add entry-point tests in `python/tests/test_entry_point.py` when its exposed
contract changes. For QML, build and run with the Sailfish OS emulator kit and
verify rendering, editing (if supported), navigation, deletion, and the
existing types. The standalone nested-payload check in
`prototypes/typed-node-payload/` records the PyOtherSide nested-dictionary
behavior.

Run the Python suite from the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=python \
  python3 -m pytest -p no:cacheprovider python/tests
```

## Files typically involved

| Area | Likely files |
| --- | --- |
| Schema and migration | `python/harbour_stinkyfish/node_types/<type>/schema.py`, `python/harbour_stinkyfish/node_types/registry.py`, `python/harbour_stinkyfish/database.py` |
| Persistence | `python/harbour_stinkyfish/node_types/<type>/store.py`, `python/harbour_stinkyfish/node_writer.py` |
| Read model and cleanup | `python/harbour_stinkyfish/node_record_reader.py`, `python/harbour_stinkyfish/node_store.py` |
| Payload contribution | `python/harbour_stinkyfish/node_types/<type>/payload.py`, `python/harbour_stinkyfish/node_types/registry.py` |
| Python/QML API | `python/harbour_stinkyfish/entry_point.py`, `qml/harbour-stinkyfish.qml` |
| Type identity and rendering | `qml/js/NodeTypeRegistry.js`, `qml/node-types/<type>/`, shared pages and delegates |
| Editing | type-specific QML editor/page plus the Python entry-point/store operations |
| Tests | `python/tests/test_node_store.py`, `python/tests/test_entry_point.py`, and Sailfish emulator validation |
| Packaging | `harbour-stinkyfish.pro` when new QML assets need listing |

Not every type requires every file: an immutable or non-editable type may need
no editor, and a type without custom data may need no typed-data table. For a
persisted, editable type, treat schema migration, reads, writes, deletion,
rendering, and tests as one feature slice.
