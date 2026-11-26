# Add an application-wide default node type

Status: implemented

## Goal

Let users choose the type preselected when they start creating a new node. The
preference is app-wide, separate from settings owned by a node type.

## Decisions

- The preference options are `last_created` plus all currently registered node
  types; do not maintain a second hard-coded type list for the settings UI.
- A fresh installation defaults to `last_created`.
- When `last_created` is selected, remember the most recently successfully
  created node type across app restarts. Before any node has been created,
  resolve to NOTE.
- A fixed node type selection remains fixed for subsequent new-node forms, but
  successful creations continue updating the remembered last-created type.
- Persist setting changes immediately. Leaving the Settings page does not
  cancel or roll back a saved value.

## Acceptance criteria

- Store `default_node_type` in the existing top-level `application` settings
  object without changing node-type settings or losing unknown keys.
- `default_node_type` accepts `last_created` or a currently registered node
  type ID. Missing values normalize to `last_created`; unsupported saved values
  normalize to `last_created` with a warning, and invalid writes are rejected.
- Remember the actual last-created node type separately from the selected
  preference, persist it across restarts, and update it only after successful
  creation.
- When opening a new-node form from either Add Node action, use the configured
  default. An explicit type already carried into the Save + Add Sibling flow
  takes precedence for that next form.
- With `last_created`, the form uses the remembered type or NOTE if no type has
  been created (also use NOTE if the remembered type is no longer registered).
  With a fixed preference, the form uses that registered type.
- The Settings UI shows `Last created` followed by currently available types
  and writes changes immediately; normal back navigation does not undo them.
- Tests cover normalization/validation, persistence across store reloads,
  creation success/failure tracking, and consistency with the registered type
  list and QML option order.

## Implementation notes

- The `application` settings module validates the preference against the Python
  node-type registry and stores the last successful type separately as
  `last_created_node_type`.
- All registered create entry points update that remembered type only after
  successful creation. The QML Add Node form resolves the configured default;
  Save + Add Sibling keeps its explicit selected type.
- Settings UI options are generated from `NodeTypeRegistry.nodeTypeDefinitions`
  and persist immediately.
- Validation: `PYTHONPATH=python pytest -q python/tests` (161 passed);
  `git diff --check` passed.
- QML lint remains unavailable because the installed wrapper points to a
  missing Qt 5 executable.
