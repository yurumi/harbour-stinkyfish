# Harbour Stinkyfish — heterogeneous ListView prototype handoff

## Purpose

In a fresh session, build a throwaway standalone Sailfish QML prototype to answer:

> Does a `ListView` with a shared row shell and `Loader`-selected type renderers handle mixed row types, full wrapped descriptions, varied row heights, scrolling, and navigation reliably on the target Sailfish Qt kit?

This is a UI prototype only. It is not production code and does not connect to Python, SQLite, or the app's existing database.

## Settled design context

- The app is a hierarchical node app. Use **node type** (not “node kind”) for NOTE, TODO, CALC, and future types.
- The shared hierarchy and page-per-parent navigation are type-independent. A page lists the direct children of its parent in sibling-position order; opening a node shows that node's children.
- The first implementation milestone is intended to support NOTE, TODO, and CALC, plus a visible fallback for unknown node types.
- There is no goal to support public/user-installable plugins. For rendering, use an explicit internal QML type-to-component mapping and a fallback, not dynamic discovery.
- The shared row shell is intentionally minimal: common navigation and common per-node context actions. Selection, cut/paste, and reordering are deferred.
- Descriptions remain fully wrapped and content-sized; the prototype should exercise visibly different row heights.
- Unknown node types remain visible with their shared display data and child count; opening and deletion are common actions, while type-specific editing is unavailable.
- The current project targets Sailfish Silica / Qt 5. The reported runtime validation environment is the Sailfish OS 5.1.0.11 emulator kit. Validate on the target IDE kit, not only with host tooling.
- No database migration is in scope for the prototype or the planned refactor.

## Prototype shape

- Keep the prototype standalone and clearly named as a prototype.
- Use fake, in-memory data only; no persistence.
- Include mixed NOTE, TODO, CALC, and unknown-type rows.
- Render each through a shared shell with a `Loader` selecting the type-specific content component from one explicit mapping.
- Include short and long descriptions, child counts, and enough rows to scroll.
- Include a way to open a row and see a second page/list of fake children, demonstrating the page-per-parent navigation shape.
- Keep the prototype focused on rendering, sizing, scrolling, and navigation. Do not add create/edit flows, persistence, or production node behavior.

## Acceptance criteria

Validate in the Sailfish IDE emulator kit that:

1. NOTE, TODO, CALC, and unknown rows all render in their original sibling order using the same list.
2. Loader-selected content adopts its loaded component's height; long wrapped descriptions increase row height without overlap or clipping.
3. Scrolling through mixed short and tall rows remains usable and does not exhibit visible row-height corruption or unexpected position jumps.
4. Opening a row navigates to a second list showing that row's direct fake children, and back navigation returns to the prior list.
5. Unknown types show a fallback rather than disappearing.

Capture any Sailfish Qt limitations or compromises that should constrain the production `ListView` design. Do not proceed to the implementation spec until the user has reviewed the prototype result.

## After the prototype

The user confirmed the design summary and wants this prototype before the implementation spec. After the emulator result is reviewed:

1. Record the prototype verdict and any revised decisions in the appropriate design/spec handoff.
2. Write the implementation spec for the NOTE/TODO/CALC heterogeneous list and node-type behavior.
3. Split the spec into ordered, independently testable tickets before implementation.

## Prototype result — reviewed 2026-11-03

- The user built and ran the standalone prototype in the Sailfish IDE using the
  Sailfish OS 5.1.0.11 emulator kit and reports that it works as expected.
- The reviewed result covers mixed NOTE, TODO, CALC, and unknown rows in
  sibling order; component-selected content and wrapped descriptions at varied
  heights; scrolling; opening nested child lists; and back navigation.
- Unknown node types remain visible with the fallback renderer and can be
  opened. No Sailfish Qt limitation or design compromise was reported from the
  review. The implementation should retain the tested shared-shell plus
  explicit `Loader` mapping approach.
- During prototype bring-up, recursive inline page instantiation produced a
  QML warning. It was corrected by pushing `PrototypePage.qml` by URL; the user
  subsequently confirmed the prototype works as expected.
- The prototype verdict is **pass for the intended UI shape**. This validates
  the prototype behavior on the target kit, not production data integration.
- The implementation spec and ordered tickets are in
  `.scratch/heterogeneous-node-list/`.

The agreed CALC evaluation model is recorded in `docs/adr/0002-calc-evaluation-model.md`. Domain terms are in `GLOSSARY.md`.

## Current checkout notes

- Repository path: `/home/thomske/01_Repos/harbour-stinkyfish`.
- The repository's local issue-tracker guide says specs and tickets live under `.scratch/`, but `.scratch/` does not currently exist.
- At handoff creation, `GLOSSARY.md`, `docs/adr/0002-calc-evaluation-model.md`, and the general `docs/harbour-stinkyfish-handoff.md` are untracked/user work; do not overwrite or discard them.
- A local `harbour-stinkyfish.pro.user` file is also untracked; leave it untouched.
