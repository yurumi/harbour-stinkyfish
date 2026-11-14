# Harbour Stinkyfish

This context models user-authored nodes arranged in a hierarchy, with different node types carrying different meanings and behavior.

## Language

**Node**:
An item in the user’s hierarchy with a node type and a position among its siblings.

**Node type**:
The category of a node, such as NOTE, TODO, or CALC, which determines its meaning and type-specific data.

**Node search**:
Finding nodes by a case-insensitive substring in their title or description, optionally combined with selected node-field filters.

**Search scope**:
The part of the node hierarchy included in a node search: the current node's direct children, all descendants of the current node, or all nodes in the database. At Home, current subtree and all nodes return the same set, but remain distinct choices.

**Search result navigation**:
Opening a search result exits search and makes that node the current parent in the normal node list; moving up follows the node's actual parent hierarchy.

**Search result order**:
Search results are grouped once by their full parent path from Home. Groups are ordered by the first matching node encountered in a depth-first traversal; rows within a group preserve that traversal order and their sibling order.

**Search selection**:
A selection of search results that may span different parents. Bulk actions are Cut and Delete; if a selected node is an ancestor of another selected node, the ancestor covers the descendant for the operation.

**Due date**:
An optional date associated with a node.

**Node priority**:
A shared node field with the values NO, LOW, MEDIUM, or HIGH; it may also be unset.

**Sibling order**:
The order of nodes that share a parent; it is meaningful for both presentation and CALC evaluation.

**Sibling reorder**:
An operation that changes a node's position among its siblings without changing its parent.

**Selection Mode**:
An interaction mode for selecting nodes for bulk actions. In a normal node list it is scoped to one sibling list and supports reorder or Cut; in search results it may span parents and supports only Cut or Delete.

**Cut**:
An operation that stages selected sibling nodes, together with their descendants, to become children of a destination node when pasted.

**Pending cut**:
A cut whose destination has not yet been applied; the staged nodes remain in their source sibling list until Paste succeeds or the cut is canceled.

**TODO progress**:
The manually set completion percentage of a TODO, from 0% to 100%.

**TODO progress mode**:
The TODO-specific choice between manual progress and progress derived from child TODO nodes.

**Evaluated CALC**:
A CALC node whose result is derived from its child CALC nodes.

**Value CALC**:
A CALC node that holds a numeric value and an operator describing how that value contributes when its parent is evaluated.
