---
status: accepted
---

# Evaluate CALC nodes from ordered children

CALC nodes use `NodeMetaData.mode` to distinguish value CALCs (`0`) from evaluated CALCs (`1`). `NodeDataCalc.operator` always describes how this CALC contributes to its parent and is one of `+`, `-`, `*`, or `/`. A value CALC evaluates to its stored numeric value. An evaluated CALC has no own value and folds its direct CALC children from zero in sibling-position order, applying each child's contribution operator to that child's recursively evaluated result. Thus evaluated children contribute their derived results to their parent using their own `operator`. Non-CALC children do not participate, and children of value CALCs do not affect their result. Results are computed from current data rather than persisted.


CALC values are signed decimal numbers. Evaluation uses Python `Decimal` with 28 significant digits; results are rounded only for display to at most six decimal places using half-even rounding. Division by zero is invalid, and invalid child results propagate to their evaluated parents.
