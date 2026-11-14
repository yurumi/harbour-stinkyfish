# Navigate from a search result into its hierarchy

Status: ready-for-agent

## Goal

Make tapping a Search result exit Search and open the result node's children in
the normal list, with the actual hierarchy path available to Sailfish edge-swipe
navigation.

## Scope

- Use result ancestor data to rebuild the page stack from Home through the
  result node, discarding the Search page and unrelated launch path.
- Leave the tapped node as the current parent so its direct children show in
  the regular NodePage.
- Preserve normal list renderers and common row actions after navigation.
- Ensure left-to-right edge-swipe moves up the actual parent hierarchy.
- Handle a result that is itself a top-level node and missing/deleted ancestor
  records safely.

## Acceptance criteria

- Tapping a result from any scope leaves Search and opens the result's child
  list.
- The visible stack follows the canonical Home-to-result ancestry, including
  results in another branch from the launch page.
- Edge-swipe navigates to the actual parent list and shows siblings normally.
- No stale Search page remains in the navigation path.
- Deleted/missing results fail gracefully without constructing a broken stack.

## Depends on

- `.scratch/node-search/issues/01-search-query-endpoint.md`
- `.scratch/node-search/issues/02-live-search-page.md`
