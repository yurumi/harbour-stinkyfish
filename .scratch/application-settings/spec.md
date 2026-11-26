# Application settings

Status: implemented

## Goal

Provide a home for saved preferences that affect the application as a whole,
separate from settings owned by individual node types.

## Decisions

- Store application preferences in an `application` section of the existing
  settings document; keep `node_types` settings unchanged.
- Keep persistence generic. Application-specific defaults, validation, and
  normalization belong to an application-settings module.
- Preserve unknown application keys and unrelated settings when updating one
  application preference.
- Persist preference changes immediately; settings navigation must not imply a
  cancel or rollback action.
- A saved default initializes new UI sessions; changing a control for the
  current operation does not silently rewrite the saved default.

## First setting

The first application preference is the default search scope. Its values are
`all_nodes`, `current_subtree`, and `current_level`; the initial default is
`all_nodes`. Search requests must carry an explicit scope. The UI loads the
saved default and sends its current selection to Python.

## Next setting

The default node type for new nodes offers `last_created` and the currently
registered node types. A fresh installation selects `last_created`; the actual
most recently created type is remembered across app restarts, with NOTE as the
fallback before any node has been created. Settings are still persisted
immediately and are not canceled by leaving the Settings page.

## Out of scope

- Registering application settings as node-type contributions.
- Runtime plugin settings or a generated cross-language settings schema.
- Persisting each search page's temporary selection as a preference.
