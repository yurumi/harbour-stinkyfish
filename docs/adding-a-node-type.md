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
as `NodeDataTodo` and `NodeDataCalc`). For a new type with its own fields:

- Add a typed-data table keyed by the node's `refId`, with a foreign key to
  `NodeMetaData(id)` and the intended deletion behavior.
- Update `NodeStore._initialize_database()` so newly created databases have the
  table.
- Also add an explicit migration for databases that already exist. The current
  initializer only runs when the database file is absent; editing its
  `CREATE TABLE IF NOT EXISTS` statements alone does **not** upgrade existing
  files.
- Track and apply schema changes before normal reads/writes. Make each
  migration safe to run once, transactional where SQLite permits, and preserve
  existing node and typed data. Decide how a failed migration is reported and
  ensure the app does not continue as if it succeeded.
- Do not silently create typed rows or write type defaults during reads.

If the change also introduces new node records from an existing data source,
specify how those records and their type-specific fields are migrated. A table
creation migration alone does not populate typed data for existing nodes.

### 2. Add backend persistence and reads

In `python/harbour_stinkyfish/node_store.py`:

- Add create/update operations that write shared metadata and typed data in one
  transaction. Preserve sibling positions on updates; allocate a position on
  creation according to the existing sibling-order rules.
- Extend the common node read projection so `children_of()` and `node_by_id()`
  both return the new fields under `payload`. Keep the outer shared-field aliases
  stable and retain all nodes in child reads, including unknown types.
- Treat a missing typed-data row as absent data rather than failing the page
  read. Do not infer or persist a default from its absence.
- Include the new table in `delete_nodes()` cleanup so deleting a node and its
  descendants cannot leave orphaned typed data.
- Keep the SQLite schema and read/write SQL consistent with the migration.

The read path uses `_NODE_PAYLOAD_SPECS` as its registry: each type's table, SQL alias,
and fields are declared once in `NodePayloadSpec` dataclass instances.
`_build_node_read_query()` derives the joins and
selected columns from it, and `_node_record_from_row()` derives nested
`payload` assembly into the `NodeRecord` dataclass from the matching descriptor. The record
is converted to a plain dictionary at the Python/QML boundary. Add a type's
read metadata to the registry rather than
maintaining separate query aliases and conversion mappings. This registry only
governs reads; it does not replace explicit type-specific write, migration, or
UI behavior.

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

- Add the type identifier to `qml/js/Database.js` if that module remains the
  project's type-constant home.
- Add a renderer under `qml/delegates/` and register it in the explicit type
  mapping in the shared list/delegate implementation (currently being moved
  toward `Loader`-selected content; see
  `.scratch/heterogeneous-node-list/spec.md`). Unknown types should retain the
  common fallback rather than being filtered out.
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
| Schema and migration | `python/harbour_stinkyfish/node_store.py` and the schema-version/migration code (add that mechanism if none exists) |
| Persistence and read model | `python/harbour_stinkyfish/node_store.py` |
| Python/QML API | `python/harbour_stinkyfish/entry_point.py`, `qml/harbour-stinkyfish.qml` |
| Type identity and rendering | `qml/js/Database.js`, `qml/pages/NodePage.qml` or shared list delegate, `qml/delegates/<type>*.qml` |
| Editing | type-specific QML editor/page plus the Python entry-point/store operations |
| Tests | `python/tests/test_node_store.py`, `python/tests/test_entry_point.py`, and Sailfish emulator validation |
| Packaging | `harbour-stinkyfish.pro` when new QML assets need listing |

Not every type requires every file: an immutable or non-editable type may need
no editor, and a type without custom data may need no typed-data table. For a
persisted, editable type, treat schema migration, reads, writes, deletion,
rendering, and tests as one feature slice.
