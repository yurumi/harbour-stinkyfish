# Add an application-wide default search scope

Status: implemented

## Goal

Persist a user-selected default search scope as an application setting and use
it to initialize new search pages. Keep the Python search interface explicit:
callers must provide a scope rather than relying on a separate backend
fallback.

## Acceptance criteria

- Application settings are stored in a top-level `application` section,
  separate from `node_types`; updates preserve type settings and unknown keys.
- `default_search_scope` accepts `all_nodes`, `current_subtree`, or
  `current_level`; an absent or invalid saved value normalizes to `all_nodes`,
  while invalid writes are rejected.
- Settings UI allows the user to select and save the default search scope.
- Settings are written as they change; the Settings page does not present a
  cancel/reject action or roll the selection back. Done closes the page, while
  normal back navigation leaves already-written values intact.
- A newly opened search page loads that saved default. Changing scope on the
  search page affects that search only and does not save a new default.
- Search requests and `NodeSearchCriteria` require an explicit scope. A Python
  bridge request missing `scope` returns a structured validation error.
- Tests cover application settings persistence/validation, search-page option
  order and Python/QML value consistency, and required-scope behavior.
- Existing node-type settings behavior remains unchanged.

## Implementation notes

- Application preferences use the top-level `application` object in the shared
  settings file; validation and defaults live in
  `python/harbour_stinkyfish/application_settings.py`.
- `qml/application-settings/SearchScope.js` is the QML-side search-scope
  contract shared by the search page and settings UI.
- The settings screen is a normal page, not a cancelable dialog; normal page
  navigation leaves immediately persisted settings intact.
- Validation: `PYTHONPATH=python pytest -q python/tests` (153 passed).
- QML lint was unavailable because the installed `qmllint` wrapper points to a
  missing Qt 5 executable.
