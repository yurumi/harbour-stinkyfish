# Node-type integration contributions

Status: implemented

Device validation: passed on device (user-reported, 2026-11-26).

## Context

The completed `.scratch/node-type-modules/spec.md` colocated type-owned forms,
row renderers, stores, and optional settings while keeping shared hierarchy and
database behavior in shared modules. A recent CHECK preference change exposed
that Python registration is still only partial: type-specific schema,
read-model hydration, and typed-data cleanup are declared in separate generic
modules.

This effort follows up on that completed work. It does not introduce dynamic
plugins or move shared hierarchy behavior into node types.

## Goal

Make the Python node-type registration contract the source of contributions
required to initialize type-owned storage, hydrate typed payloads, and clean up
typed data. Shared modules should orchestrate these contributions without
hardcoding individual node types.

## Current architectural findings

1. **Registration is fragmented.** `node_types/registry.py` registers type IDs,
   stores, and settings, but `database.py` separately owns typed table names and
   CHECK migration policy; `node_record_reader.py` separately maps types to
   payload tables and enrichers; `node_store.py` separately lists tables for
   deletion. Adding a type can therefore appear complete in the registry while
   missing schema, read, or cleanup integration.
2. **Generic database initialization owns CHECK policy.**
   `database.py::_ensure_check_table` performs CHECK-specific migration and
   assigns `keep` to existing records. Migration behavior is inferred from
   columns, and an existing table with the new column but a missing SQL CHECK
   constraint is not repaired.
3. **Completion-action rules are duplicated.** Allowed values and defaults are
   repeated across Python settings, the CHECK store, QML, and the SQLite
   constraint. The two CHECK UI surfaces also duplicate their option lists.
4. **Obsolete settings keys are retained.** Legacy CHECK JSON keys are ignored
   by the current UI and behavior. They are returned as unknown values and
   remain in the JSON document after saves; this is intentional because cleanup
   is not required for correctness and retaining them supports downgrade
   compatibility.
5. **CHECK creation defaults are split.** The entry point resolves the default
   separately from `CheckStore.create`, so behavior can depend on which
   creation path is used.
6. **Completion deletion coverage is incomplete.** The regression test protects
   the backend guard but does not exercise the UI remorse-delete path or prove
   subtree deletion through that flow.
7. **The QML/Python bridge is explicit per type.** `entry_point.py` and
   `qml/harbour-stinkyfish.qml` each expose type-specific create/update
   functions. This remains understandable today but is another integration
   point to revisit if further node types make the bridge costly to maintain.

## Implementation direction

- Extend static Python type definitions with contributions for type-owned
  schema initialization/migrations, payload hydration, and typed-data cleanup.
- Have shared database initialization, record reading, and node deletion
  compose the registered contributions. Shared code retains ownership of
  hierarchy, transactions, and orchestration.
- Keep migration behavior explicit and test actual schema constraints, not only
  column presence. Do not silently map obsolete CHECK boolean preferences or
  columns into new action values.
- Keep CHECK action choices and defaults behaviorally consistent across Python,
  SQLite, and QML. Avoid duplicating the UI option structure where practical,
  and add consistency tests for the values and defaults that cannot be shared
  across runtimes.
- Keep `SettingsStore` a generic read/merge/write primitive. Preserve unknown
  and obsolete keys when saving; legacy CHECK booleans remain ignored and are
  not mapped to the exclusive action preference.
- Resolve CHECK creation defaults at one Python boundary used by every creation
  path.
- Retain the current explicit QML/Python public operations unless a separate
  design demonstrates that a generic CRUD bridge improves clarity without
  making the QML/Python boundary less discoverable.

## Acceptance checks

- Each registered Python node type has a discoverable schema, payload, and
  cleanup contribution, including an explicit way to contribute nothing.
- Adding or changing a type's typed data no longer requires editing a parallel
  hardcoded type list in shared database, record-reader, or node-deletion code.
- CHECK migration policy lives with CHECK's contribution and is invoked by
  shared database orchestration. Existing rows retain their checked state and
  receive the deliberate `keep` behavior; old option values are not mapped.
- Schema tests validate the actual CHECK constraint and migration outcomes.
- Payload reads and typed-data deletion continue to work for all registered
  types, unknown node types, and nodes without typed payload data.
- CHECK action values, UI options, and defaults agree across their runtime
  boundaries, with regression tests for delete precedence and creation defaults.
- Saving CHECK settings preserves legacy boolean keys and other unknown keys;
  legacy booleans do not affect the selected action.
- The full Python test suite and available QML/build validation pass. Device or
  emulator validation is recorded separately when the Sailfish SDK is
  available.

## Out of scope

- Runtime discovery/loading of third-party node types.
- Moving hierarchy operations, transaction policy, or shared node metadata
  into type modules.
- A generated cross-language QML/Python registry.
- Generalizing the QML/Python create/update bridge without a separate design.
- Changing CHECK completion behavior or mapping legacy boolean settings.

## Work breakdown

The parent issue and its first three sub-issues deliver the central Python
registration refactor. The remaining issues track the adjacent CHECK concerns
identified in the audit and may be scheduled independently.
