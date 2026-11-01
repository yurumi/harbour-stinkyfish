# Render a shared heterogeneous node list

Status: ready-for-agent

## Goal

Replace `NodePage.qml`'s NOTE-only imperative `Column` population with one
model-backed Silica list using a shared row shell and explicit Loader-selected
NOTE, TODO, CALC, and unknown renderers.

## Scope

- Consume the all-types read model from ticket 01 and preserve sibling order.
- Implement the explicit internal type-to-component mapping and visible
  unknown fallback.
- Display shared title, fully wrapped description, and child count.
- Make row/list-item height follow loaded renderer content, including long
  descriptions; preserve Silica scrolling behavior.
- Remove the NOTE type filter without restoring selection/reorder controls.
- Provide common row-open interaction; common delete/editor integration is
  covered by later tickets.

## Acceptance criteria

- QML has one list/model for the page; it does not instantiate a separate
  delegate object into a `Column` for each returned row.
- NOTE, TODO, CALC, and unknown nodes appear in their original sibling order.
- Unknown nodes show shared data plus a clearly identifiable fallback.
- Loaded components contribute to row height. Long text is not elided or
  clipped and adjacent rows do not overlap.
- Build and run in the Sailfish OS 5.1.0.11 emulator kit; verify scrolling
  through mixed short/tall rows in both directions without visible height
  corruption or position jumps.
- Existing NOTE display remains correct.

## Depends on

- 01 — typed node read model.
