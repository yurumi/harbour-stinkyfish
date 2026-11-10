# Selection controls prototype

Standalone Sailfish QML prototype for reviewing the selection and reorder
control placement alongside `heterogeneous-listview`. It keeps the app's
Silica list and row styling, and offers three layouts:

- **A · Panels** — current top selection panel and bottom movement panel.
- **B · Bottom** — movement and selection actions grouped into one bottom panel.
- **C · Side controls** — a right-side `DockedPanel` movement palette stays
  fixed while the list scrolls, with enlarged movement actions centered
  vertically and Cut at the bottom. A floating selection-count badge sits at
  the top-left. Pending Cut shows Paste/Cancel stacked in a column in the dock.
  Use the panel's native
  swipe-to-hide gesture (or swipe right anywhere over the dock) to leave
  Selection Mode.

The list uses dummy in-memory rows. Selection and reorder actions are local
visual behavior only. Cut/Paste controls demonstrate their pending-state
appearance but do not transfer or persist anything.

## Run in the Sailfish IDE

1. Open `harbour-stinkyfish-selection-prototype.pro` in Sailfish IDE / Qt Creator.
2. Select the Sailfish OS emulator kit.
3. Build, deploy, and run `harbour-stinkyfish-selection-prototype`.

The `rpm/` directory contains the packaging metadata required by the Sailfish
SDK build engine when qmake is invoked from the IDE.

Pull down or use a row's `Select` context action to enter Selection Mode. Tap
rows to toggle selection; use Top, Up, Down, and Bottom to reorder the dummy
list. `Done` or the pull-down menu leaves Selection Mode. Switch layouts using
the fixed bar at the bottom.
