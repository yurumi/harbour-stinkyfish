# Harbour Stinkyfish

This context models user-authored nodes arranged in a hierarchy, with different node types carrying different meanings and behavior.

## Language

**Node**:
An item in the user’s hierarchy with a node type and a position among its siblings.

**Node type**:
The category of a node, such as NOTE, TODO, or CALC, which determines its meaning and type-specific data.

**Sibling order**:
The order of nodes that share a parent; it is meaningful for both presentation and CALC evaluation.

**Sibling reorder**:
An operation that changes a node's position among its siblings without changing its parent.

**Selection Mode**:
An interaction mode scoped to one sibling list, where selected nodes can be reordered together or cut as a group.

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
