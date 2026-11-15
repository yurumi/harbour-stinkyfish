# Hierarchical node search

Status: ready-for-agent

## Goal

Let users find nodes across the hierarchy using live text search and combinable
field filters, then navigate to or act on matching nodes without losing the
hierarchy's normal row presentation and behavior.

## Domain language and decisions

- Use **node**, **node type**, **sibling order**, **Node search**, **Search
  scope**, **Search result order**, **Search result navigation**, **Search
  selection**, **Node priority**, and **Due date** as defined in `GLOSSARY.md`.
- Search starts from the current `NodePage` through its pull-down menu, only in
  VIEW mode, and opens a separate Search page.
- Search scopes are current level (direct children of the launch node), current
  subtree (all descendants, excluding the launch node), and all nodes in the
  database. Current subtree is the default. All three choices remain visible at
  Home, where current subtree and all nodes return the same set.
- Free text is trimmed and, at two or more characters, splits on whitespace.
  Every term must match a case-insensitive Unicode lowercase literal substring
  in either the title or description; terms may match across both fields and in
  any order. Punctuation remains literal; `ß` is not equivalent to `SS`. Queries
  shorter than two trimmed characters are inactive. Text and filter changes
  debounce by 100 ms.
- Filters-only search is supported. If no active criterion remains, show no
  matches rather than every node in scope. A short text query is ignored while
  other active filters still run.
- Node type is a multi-select filter. Its choices are the supported types
  defined in `qml/js/NodeTypeRegistry.js` (NOTE, TODO, and CALC), regardless of
  database contents or selected scope. Unknown stored types are not offered as
  choices. No selected types means any type; selections persist across scope
  changes. Multiple selections within a field are alternatives.
- Priority is a multi-select filter on the shared stored field across all node
  types. The UI offers LOW, MEDIUM, and HIGH. No selection means any priority,
  including stored NO (0) and unset values. Multiple selections within this
  field are alternatives.
- Due-date filtering provides one strict Before, strict After, or inclusive
  Between operator. Dates are selected with the native Sailfish date picker and
  sent to the backend as ISO `YYYY-MM-DD`; required but unselected dates and
  reversed Between ranges show a validation error and pause search. Active date
  conditions match only valid stored dates; NULL, empty, and malformed values do
  not match. With no date operator selected, due dates do not restrict results.
  Compare calendar dates, ignoring time-of-day.
- Active text, type, priority, and due-date criteria always combine with AND.
  Multiple selected values within a field are alternatives. Both Between bounds
  always apply.
- The filter controls live inside an expandable Filters section. Query and
  scope remain visible. Search results update live after the shared 100 ms
  debounce. Criteria are locked during Selection Mode. Each changed query,
  filter, or scope resets pagination to the first 50. Load more appends results
  without a scroll jump.
- Results are grouped once by full parent path from Home. Groups are ordered by
  the first matching node in depth-first hierarchy traversal. Within a group,
  matching rows preserve traversal order and sibling order. Group separators
  omit Home and join ancestor titles with a Unicode right arrow (→). A group
  continues across pagination boundaries without a repeated separator.
- Every result uses the same type-specific row renderer and standard node
  actions as the normal node list. Tapping a result exits Search and makes the
  tapped node the current parent, showing its children in the normal list. The
  visible page stack is rebuilt along its actual path from Home; edge-swipe up
  follows the actual hierarchy. Search selection retains Select, Edit, and
  Delete node actions where applicable; bulk Search Selection Mode supports
  only Cut and Delete, never sibling reorder.
- Search selection can span parents. If both an ancestor and descendant are
  selected, the ancestor is normalized as the sole action root. Bulk Delete
  deletes normalized selected subtrees atomically, exits Selection Mode, keeps
  Search open, and refreshes the same criteria/results. Search Selection Mode
  is local to Search and does not activate sibling reorder on the hidden launch
  NodePage.
- Search Cut stages normalized selected roots globally, leaves Search, and
  returns to the NodePage that launched Search in Pending Cut mode. Pasting
  makes each staged root a direct child of the destination, preserves each
  subtree, and appends roots in search hierarchy order. Reject destinations
  inside any staged subtree and keep the cut pending. Search selection exposes
  only Cut/Delete bulk actions.
- Search reads and filtering run through a dedicated Python/SQLite endpoint,
  not by loading the database into QML. Search result and option requests must
  ignore stale responses. Search does not change the database schema.

## Functional requirements

1. Search starts from any node list in VIEW mode and preserves that list under
   the Search page until Search is exited or a result is opened.
2. Scope selection, live text matching, field filters, AND-only logic, type
   picker behavior, validation, debounce, and pagination follow the decisions
   above.
3. Backend results include the complete node data required by the standard row
   renderers and context actions, and the full ancestor path for grouping and
   navigation.
4. Search result grouping and ordering are deterministic across pages. A
   repeated group at a page boundary has one continuing separator.
5. Tapping a result replaces the search/list navigation path with the actual
   Home-to-result path, leaving the result node's child list open.
6. Search Selection Mode keeps the visible result set fixed and offers Cut and
   Delete only. Selection may span parents and ancestor overlap is normalized.
7. Search bulk Delete is all-or-nothing and subtree-aware. Search Cut supports
   roots from multiple parents, preserves source/destination sibling positions,
   appends roots in the submitted search order, and rejects cycles atomically.
8. Existing single-parent list selection, reorder, cut/paste, delete, and
   navigation behavior remains unchanged.

## Non-goals

- Search query syntax, fuzzy matching, or sorting controls.
- Searching TODO/CALC type-specific payload fields in free text or as filters.
- Database schema changes or persisted search history.
- A dedicated node detail page.
- Reordering search results or search selections.
- Plugin discovery for node types.

## Compatibility and error behavior

- Existing SQLite databases remain readable without migration.
- Empty or inactive search criteria do not return the entire scope.
- Invalid date ranges prevent query execution and show a clear inline validation
  message.
- Backend errors use the existing structured `{success, error}` convention.
- Failed Cut/Delete leaves data and pending selection state intact.
- Stale asynchronous search responses must not replace newer results.

## Validation

- Temporary-SQLite tests cover scope boundaries, Unicode matching, all
  operators/filters and logic, unknown types, date edge cases, deterministic
  grouping/order, pagination, and stale request handling where applicable.
- Backend tests cover atomic cross-parent subtree Cut/Delete, ancestor
  normalization, source/destination position continuity, order preservation,
  cycle rejection, and rollback.
- Target-device validation covers the full Sailfish flow: launch from nested
  lists, live controls, groups and paging, result navigation/edge-swipe, normal
  row actions, cross-parent selection, staged Cut/Paste, and bulk Delete.

## Implementation issues

1. `.scratch/node-search/issues/01-search-query-endpoint.md`
2. `.scratch/node-search/issues/02-live-search-page.md`
3. `.scratch/node-search/issues/03-result-navigation.md`
4. `.scratch/node-search/issues/04-cross-parent-bulk-operations.md`
5. `.scratch/node-search/issues/05-search-selection-actions.md`
6. `.scratch/node-search/issues/06-search-integration-validation.md`

Issues are dependency ordered; backend search and bulk-operation work can
proceed independently. Final integration depends on all earlier issues.
