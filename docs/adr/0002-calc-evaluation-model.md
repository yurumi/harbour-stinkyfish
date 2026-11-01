---
status: accepted
---

# Evaluate CALC nodes from ordered children

CALC nodes use `=` to represent an evaluated node and `+`, `-`, `*`, or `/` to represent a value node. A value node evaluates to its numeric value; its operator describes how its parent combines that value. An evaluated node has no own value and folds its direct CALC children from zero in sibling-position order, applying each child's operator to that child's recursively evaluated result. Non-CALC children do not participate, and children of value nodes do not affect their result. This keeps the distinction between a stored value and a derived result explicit, with results computed from current data rather than persisted.

CALC values are signed decimal numbers. Evaluation uses Python `Decimal` with 28 significant digits; results are rounded only for display to at most six decimal places using half-even rounding. Division by zero is invalid, and invalid child results propagate to their evaluated parents.
