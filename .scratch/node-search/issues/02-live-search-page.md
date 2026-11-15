# Add live Search page and field controls

Status: ready-for-agent

## Goal

Add a Sailfish Search page launched from NodePage, with live debounced criteria,
expandable filters, grouped standard row renderers, and incremental results.

## Scope

- Add a Search item to each NodePage pull-down menu, visible only in VIEW mode.
- Push a separate Search page with launch-node context; keep the originating
  NodePage underneath.
- Add query and scope controls that remain visible, and collapsed-by-default
  expandable controls for type, priority, and due date. Active criteria combine
  with AND only; there is no AND/OR selector.
- Default the scope selector to Current subtree.
- Make criteria changes debounce by 100 ms; activate text only at two
  trimmed characters while permitting filter-only searches.
- Build the type picker from `qml/js/NodeTypeRegistry.js`, always offering NOTE,
  TODO, and CALC regardless of database contents or scope. Unknown stored types
  are not offered as choices.
- Lock criteria during Search Selection Mode and ignore stale backend responses.
- Render result rows using the existing type-specific row renderer and standard
  row shell. Group results by full parent path, preserving the backend order.
- Load 50 results initially; Load more appends smoothly and continues a group
  across page boundaries. Any criteria change resets to the first page.
- Show no matches before criteria are active; use native date pickers and show
  clear validation for missing date bounds or a reversed Between range.

## Acceptance criteria

- Search is available from any NodePage, including Home, only in VIEW mode and
  opens as a separate page.
- Debounce, short query, filter-only, AND-only, filter state, and missing or
  reversed date-range behavior match the spec.
- Result components are the same type-specific renderers as the normal list;
  group paths are visible without duplicate headers at pagination boundaries.
- New criteria reset to page one; Load more retains scroll position.
- Rapid changes cannot show stale results.
- No full-database transfer to QML is introduced.

## Depends on

- `.scratch/node-search/issues/01-search-query-endpoint.md`
