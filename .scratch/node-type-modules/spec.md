# Node-type modules and settings contributions

Status: implemented

## Goal

Define a source-added, statically registered structure for node types that keeps
type-specific row rendering, forms, persistence, payload hydration, and optional
type-level settings understandable as one vertical slice. A shared host should
compose type settings without containing type-specific behavior.

All four node types use the same package layout. Type-owned forms, row content,
and Python stores live under per-type directories; shared hierarchy, schema,
record composition, settings persistence, and unknown-type behavior remain in
shared modules.

## Current shape

Type implementations are colocated while shared integration points remain
explicit:

```text
qml/
  js/NodeTypeRegistry.js
  pages/SettingsPage.qml
  node-types/{check,note,todo,calc}/
  delegates/
    NodeRow.qml
    row-content/{NodeDescription,Unknown}RowContent.qml
python/harbour_stinkyfish/
  database.py
  entry_point.py
  node_record_reader.py
  node_types/
    registry.py
    {check,note,todo,calc}/store.py
```

`NodeTypeRegistry.js` maps types to QML forms and row content, with optional
settings contributions. Python's `node_types.registry` statically registers
type IDs and store constructors; CHECK also contributes settings validation and
defaults. `SettingsPage.qml` is a generic settings-contribution host.

## Agreed design decisions

- **Source-added types only.** A developer adds a type in the source tree and
  registers it explicitly. Do not add runtime plugin discovery or
  user-installed node types.
- **A node type owns its behavior and preferences.** A type defines its row
  content, form, persistence/read behavior, and, when needed, an optional
  type-level settings contribution.
- **Settings are optional.** Types without global preferences do not create an
  empty section in Settings.
- **Settings UI is composed by a shared host.** `SettingsPage.qml` enumerates
  registered contributions and renders them. It contains no branches such as
  `if (type === 'CHECK')`.
- **Use one shared, namespaced preference store.** A type owns its preference
  names, defaults, and meaning; shared app-level persistence owns storage. Type
  preferences are not node records and do not belong in `NodeMetaData` or a
  typed node-data table.
- **Separate type preferences from per-node settings.** For CHECK, `auto_delete`
  and `move_to_end` are saved on each CHECK and edited in its form. Global
  defaults seed newly created CHECKs only. Changing a global default must not
  silently modify existing CHECKs.
- **Keep the shared node-row shell.** The type-specific row-content module plugs
  into the existing shared `NodeRow`; the type module does not own navigation,
  selection, or common row actions.
- **Register both runtimes explicitly.** A QML descriptor alone cannot register
  Python persistence. Until there is a genuinely shared manifest, each new type
  must be registered at the QML and Python integration points.

## Implemented layout

```text
qml/
  js/NodeTypeRegistry.js             # static QML type catalog
  pages/SettingsPage.qml             # generic contribution host
  delegates/
    NodeRow.qml                      # shared row shell
    row-content/
      NodeDescription.qml            # shared description label
      UnknownRowContent.qml          # unknown-type fallback
  node-types/check/
    CheckForm.qml                    # per-node auto-delete/move-to-end values
    CheckRowContent.qml
    CheckSettings.qml                # CHECK-wide defaults
  node-types/note/
    NoteForm.qml
    NoteRowContent.qml
  node-types/todo/
    TodoForm.qml
    TodoRowContent.qml
  node-types/calc/
    CalcForm.qml
    CalcRowContent.qml

python/harbour_stinkyfish/
  settings_store.py                  # shared namespaced JSON preferences
  node_types/
    registry.py                      # static Python registry
    check/
      settings.py                    # defaults and validation
      store.py                       # CHECK instance persistence
    note/
      store.py
    todo/
      store.py
    calc/
      store.py
  database.py                        # typed table schema registration
  node_record_reader.py              # typed payload registration
  entry_point.py                     # public operation registration
```

Illustrative preference namespaces (names are not a required storage API):

```text
node_types.CHECK.auto_delete_default
node_types.CHECK.move_to_end_default
```

Global preferences are stored as JSON under `$XDG_CONFIG_HOME/harbour-stinkyfish`
(or `~/.config/harbour-stinkyfish` when unset). The Python store directly
overwrites the JSON file, preserves unknown namespaces and keys on valid files,
and only accepts read/write access through registered type IDs. Malformed files
and invalid known values fall back to defaults with warnings. Do not extend the
legacy `Database.js` LocalStorage path for app preferences.

## Ownership boundaries

Each type directory owns its form, row renderer, and store. CHECK additionally
owns its global-settings UI and settings validation/defaults. Shared behavior
stays outside the type directories:

```text
qml/delegates/NodeRow.qml
  resolves row content through qml/js/NodeTypeRegistry.js
qml/pages/AddNodePage.qml, EditNodePage.qml
  resolve type-owned forms through qml/js/NodeTypeRegistry.js
python/harbour_stinkyfish/node_types/registry.py
  registers each type ID and store constructor
python/harbour_stinkyfish/node_record_reader.py
  registers typed payload hydration
python/harbour_stinkyfish/{node_store,node_writer,database}.py
  shared hierarchy, transactions, and schema initialization
python/harbour_stinkyfish/settings_store.py
  shared namespaced preferences
```

The exact language-specific descriptors may differ, but the registration
contract should make these facts discoverable for each type: stable type ID,
row-content module, form module, persistence/read adapter, and optional settings
contribution. Common hierarchy operations remain in shared node modules.

## Completed migration

1. CHECK established the package structure and optional settings contribution.
2. NOTE, TODO, and CALC were moved into matching QML and Python type directories.
3. Public QML/Python operations and stored type IDs remain unchanged. Shared
   hierarchy operations, schema initialization, and unknown-type fallback stay
   in shared modules.

## Acceptance checks

- Adding a source-defined node type has a finite registration
  checklist covering QML rendering/forms/settings and Python persistence/read
  behavior.
- The shared Settings page does not know individual type IDs or preference
  names.
- A type with no global preferences contributes no settings UI.
- Type-level settings persist across restarts through the shared app-preference
  module and are namespaced by stable node type ID.
- Per-node settings remain in that node type's payload and are not overridden
  when global defaults change.
- Adding/reorganizing a type does not change the hierarchy, shared sibling
  ordering, unknown-type handling, or Python-owned SQL authority.
- No runtime plugin loader is introduced without a separate requirement.

## Out of scope

- Runtime installation/discovery of node types.
- Moving global user preferences into node metadata or typed node tables.
- A single cross-language generated registry; the initial contract may use
  explicit static registration in QML and Python.
- Replacing the shared `NodeRow` or shared hierarchy/persistence operations.
