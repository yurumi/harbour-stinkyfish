# Heterogeneous ListView prototype

This is a standalone Sailfish QML prototype retained separately from the
production application. It uses fake in-memory nodes only and does not start
the production app's Python or database backend.

## Run in the Sailfish IDE

1. Open `harbour-stinkyfish-list-prototype.pro` from this directory in the
   Sailfish IDE / Qt Creator.
2. Select the Sailfish OS 5.1.0.11 emulator kit (not a desktop Qt kit).
3. Build, deploy, and run the `harbour-stinkyfish-list-prototype` target.
4. Exercise the root list and nested pages against the acceptance criteria in
   `docs/harbour-stinkyfish-list-prototype-handoff.md`.

## Current validation status

- The standalone target compiled with the SailfishOS 5.1.0.11 i486 SDK target.
- `qmllint` and `git diff --check` pass.
- Runtime acceptance was reviewed by the user in the Sailfish IDE with the
  Sailfish OS 5.1.0.11 emulator kit; the user reports that it works as expected.
  The command-line emulator start had failed earlier on the development host,
  but that did not prevent IDE runtime validation.
- See `docs/harbour-stinkyfish-list-prototype-handoff.md` for the recorded
  verdict and implementation handoff.

The main list mixes NOTE, TODO, CALC, and two unknown node types in sibling
position order. Scroll through the list in both directions, open rows with
children, and use the device back action to return. The content components are
selected by the explicit type mapping in `qml/prototype/PrototypePage.qml`;
unknown values use `UnknownRowContent.qml`.

Record the emulator kit/build details, observations, and any UI compromise in
`docs/harbour-stinkyfish-list-prototype-handoff.md` after the runtime review.
Do not write the implementation spec until the user has reviewed that result.
