# Node management: sibling reorder and Cut/Paste

Status: ready-for-agent

## Problem Statement

Users can create, edit, open, and delete nodes, but cannot change their order among siblings or move a node and its descendants to a different parent. The legacy app had an incomplete selection/cut interaction; restoring it directly would constrain the feature to old behavior rather than define a coherent interaction around the current page-per-parent list.

## Solution

Add a fresh node-management interaction to the current app. Selection Mode selects one or more nodes from the currently displayed sibling list and offers group reordering or Cut. Reordering updates sibling order transactionally. Cut stages selected nodes and their full subtrees without changing persisted data; the user navigates to a destination node page and pastes the staged nodes as children there. Cancel abandons the pending move.

Keep the existing hierarchy, database representation, Python-owned SQL persistence, and page-per-parent navigation. Design this feature afresh rather than restoring the legacy implementation.

## User Stories

1. As a user browsing a node page, I want to enter Selection Mode from the page pull-down menu, so that I can manage several siblings together.
2. As a user in Selection Mode, I want to select nodes by tapping rows, so that selecting does not accidentally open nodes.
3. As a user in Selection Mode, I want selection to be limited to the currently displayed direct siblings, so that a single operation has one unambiguous sibling list.
4. As a user in Selection Mode, I want selected rows to have a visible highlight, so that I can identify the current selection without relying on a checkbox.
5. As a user in Selection Mode, I want to see the selected-node count, so that I know which nodes an action will affect.
6. As a user in Selection Mode, I want row context menus to be unavailable, so that Edit and Delete do not conflict with selection and group actions.
7. As a user with no nodes selected, I want Cut and all movement actions disabled, so that empty operations cannot be initiated.
8. As a user with selected nodes, I want to move the group up by one sibling position, so that I can adjust sibling order without leaving the page.
9. As a user with selected nodes, I want to move the group down by one sibling position, so that I can adjust sibling order in either direction.
10. As a user with selected nodes, I want to move the group to the top of the sibling list, so that I can prioritize it directly.
11. As a user with selected nodes, I want to move the group to the bottom of the sibling list, so that I can deprioritize it directly.
12. As a user, I want group movement to apply across all direct siblings regardless of node type, so that the displayed sibling order remains one shared order.
13. As a user with a noncontiguous selection, I want Up/Down to move selected nodes one position toward the requested boundary where possible and compact them together at the furthest position reached, so that the whole selection moves coherently without changing selected or unselected relative order.
14. As a user with a noncontiguous selection, I want Top/Bottom to compact selected nodes at that end in their existing sibling order, so that their order remains predictable.
15. As a user, I want movement controls disabled when the selected group cannot move farther in the requested direction, so that boundary actions are clear rather than silent no-ops.
16. As a user, I want a successful reorder to keep Selection Mode active and retain the same selection, so that I can make another adjustment or Cut the same nodes.
17. As a user, I want a failed reorder to leave persisted sibling order unchanged, keep Selection Mode and selection active, and show an error, so that I can retry or exit safely.
18. As a user, I want Selection Mode to provide top and bottom docked panels, so that selection actions and movement controls remain available while browsing the list.
19. As a user, I want the top panel to show selection count and Cut, and the bottom panel to show Up, Down, Top, and Bottom, so that all agreed actions are available directly.
20. As a user, I want swiping the top panel upward or the bottom panel downward to exit Selection Mode and close both panels, so that Silica-native panel gestures provide a clear way to leave the mode.
21. As a user, I want the normal back gesture to clear temporary selection and navigate back, so that Selection Mode does not trap me on a node page.
22. As a user, I want a reorder of CALC siblings to update their sibling order, so that subsequent evaluated CALC reads reflect the new order as defined by the existing CALC evaluation model.
23. As a user, I want to Cut one or more selected siblings as whole subtrees, so that each node's descendants move with it and keep their internal hierarchy.
24. As a user, I want Cut to leave the database and source sibling positions unchanged until Paste succeeds, so that Cancel does not require restoring data.
25. As a user with a pending cut, I want staged nodes to remain visible in the source list but appear dimmed, so that I can distinguish them without confusing them with selected rows.
26. As a user with a pending cut, I want staged nodes to be non-openable and have no row context actions, so that the staged subtree cannot be acted on through those rows.
27. As a user, I want Cut to end Selection Mode, so that I can navigate normally to a destination.
28. As a user with a pending cut, I want the top panel to show the cut-node count, Paste, and Cancel on every node page, so that the pending operation remains visible throughout navigation.
29. As a user with a pending cut, I want the movement panel closed and Selection Mode unavailable, so that reorder and Cut cannot conflict with a pending move.
30. As a user with a pending cut, I want row context menus unavailable, so that pending nodes or other rows cannot be edited or deleted through a context menu before the operation is resolved.
31. As a user with a pending cut, I want normal navigation and back navigation to remain available on non-cut nodes, so that I can reach a destination and still navigate back to the source.
32. As a user, I want Paste on a node's page to make staged nodes children of that node, so that the current page provides an unambiguous destination.
33. As a user, I want Paste to append staged nodes after the destination's existing children in their original sibling order, so that existing children stay ahead and the staged group remains ordered.
34. As a user, I want pasting into the original parent to append the staged nodes after its remaining children, so that same-parent Paste follows the same rule as any other destination.
35. As a user, I want a successful Paste to leave me on the destination page with its list refreshed, so that I can see the moved nodes in place.
36. As a user, I want a failed Paste to roll back all changes and keep the pending cut available, so that I can retry or Cancel without partial movement.
37. As a user, I want Cancel to clear the pending cut without changing node positions or navigation, so that cancellation behaves consistently wherever I am.
38. As a user, I want a pending cut discarded when the app restarts, so that an unfinished UI operation is not restored unexpectedly.
39. As a user, I want Paste to prevent a parent/descendant cycle, so that the hierarchy remains valid even if UI navigation guards are bypassed.

## Implementation Decisions

- Use the existing node persistence boundary as the single backend seam. Keep SQL authoritative and Python responsible for node-management operations; expose them through the existing Python-to-QML entry-point result convention.
- Do not add database tables, columns, or schema migrations. Sibling order continues to be represented by each node's parent and position.
- Reorder all selected direct siblings against all siblings, including mixed and unknown node types. Top/Bottom compact selected nodes at the requested end, preserving selected and unselected relative order.
- For Up/Down, move selected nodes one position toward the requested boundary where possible. Then stably compact the selected nodes, in their prior order, at the furthest position reached by any selected node in that direction. Preserve the relative order of unselected siblings. For example, moving down `A*, B, C*, D` produces `B, D, A*, C*`.
- Persist reorder and Paste as atomic transactions. Renumber each affected sibling list contiguously from zero. A failed transaction must leave all affected lists unchanged.
- A Cut stages selected sibling root IDs and their source order in transient application state. Descendants are not individually staged; moving a root changes that root's parent while its descendants retain their existing relationships.
- The pending cut is in-memory only. No database writes or position changes occur until Paste. Paste changes staged roots to children of the current page's node and appends them after existing children. When source and destination are the same parent, append after the remaining siblings.
- Validate that the destination is not a staged node or any descendant of one, even though the current UI prevents opening staged nodes. Define behavior for externally deleted staged nodes as deferred; it is not part of this contract.
- Selection Mode is entered through the page pull-down menu. It is scoped to the current sibling list and cannot navigate by row taps. A highlighted row is selected; no selection icon is required. The top docked panel contains count and Cut; the bottom docked panel contains Up, Down, Top, and Bottom. Both open on entry.
- Swiping the top panel upward or bottom panel downward exits Selection Mode, clears the temporary selection, and closes both panels. The normal back gesture clears selection and navigates back.
- After Cut, Selection Mode ends and the bottom panel closes. The top panel remains visible on every node page and changes to show the cut count, Paste, and Cancel. The top panel is not used as an implicit cancellation gesture while a pending cut exists; Cancel is explicit. Row context menus are unavailable while a cut is pending, and Selection Mode cannot be re-entered until Paste or Cancel.
- Cut rows remain in the source list and retain their source positions until successful Paste; they are dimmed only, cannot be opened, and have no row actions. Other non-cut rows remain navigable.
- Successful reorder retains selection and Selection Mode. Successful Paste clears pending state and stays at the destination. Cancel clears pending state and stays on the current page.
- Sibling order remains semantically meaningful for CALC evaluation according to the accepted evaluation model. Reordering CALC siblings may change evaluated results; results continue to be derived on read, not persisted.
- Localization and UI text must follow the existing translation workflow. The feature must retain current node types, unknown-type behavior, list navigation, and database compatibility.

## Testing Decisions

- Tests should exercise externally observable behavior through public store operations, Python entry points, and rendered QML interactions; they should not assert private helper algorithms or internal QML object structure.
- Prefer the existing node-store SQLite seam: use temporary databases and verify the resulting `parent_id`, contiguous `position`, sibling ordering, subtree relationships, and read-after-write behavior.
- Test reorder for single and multiple selections, contiguous and noncontiguous selections, boundaries, mixed/unknown node types, preserved selected/unselected relative order, and same-list transaction rollback.
- Test Cut/Paste for multiple roots with descendants, preserved descendant relationships and typed data, original-order append, same-parent append, cycle rejection, source/destination renumbering, Cancel without data changes, and atomic rollback on failure.
- Exercise the Python entry-point operations for success and structured failure results. Verify that a failed write does not mutate the database.
- Follow existing CALC behavior tests: reorder CALC children whose operation order changes the result and verify the read model reports the newly derived result.
- Validate QML in the Sailfish OS 5.1.0.11 emulator kit: entering/exiting Selection Mode, selection highlight/count, action enabled states, both panels open and dismissing correctly, list usability with panels open, reorder refresh and retained selection, cut dimming and non-openability, navigation with the persistent bar, Paste/Cancel outcomes, and normal back behavior.
- Run the full Python test suite and the Sailfish target build. The repository's prior list prototype validated mixed rows, wrapped row heights, scrolling, and page navigation; retain that behavior during this feature.

## Out of Scope

- Replacing the current hierarchy, SQL data model, or page-per-parent navigation.
- Restoring or porting the legacy selection implementation.
- Persisting pending Cut state across application restarts.
- Drag-and-drop reorder, arbitrary insertion points, or selecting nodes across different parent pages.
- Reordering only within a node type; the shared sibling list is the ordering scope.
- Concurrent/external database edits during a pending Cut and recovery behavior for staged nodes deleted outside the UI.
- Schema migrations, new node types, or changes to typed node payloads.
- Changing CALC evaluation semantics or persisting derived CALC results.
- Deleting staged nodes or using row context actions while a pending cut exists.

## Further Notes

- The glossary defines sibling order as meaningful to presentation and CALC evaluation. This feature uses that established language and behavior.
- Accepted ADRs continue to govern Python/SQL ownership and CALC evaluation. No ADR change is required by this feature.
- The implementation tickets are ordered by dependency in the adjacent `issues` directory.
