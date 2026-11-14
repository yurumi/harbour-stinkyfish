# Integrate and validate hierarchical node search

Status: ready-for-agent

## Goal

Verify the complete Search experience and protect existing list navigation and
node management behavior.

## Scope

- Resolve end-to-end issues across search endpoint, Search page, result
  navigation, selection, Cut, and Delete.
- Add missing regression coverage at valid backend/UI seams.
- Verify translations, QML resource registration, packaging, and Sailfish menu
  and edge-swipe behavior.
- Run the full Python suite, qmake/QRC checks, and available static validation.
- Document target-device checks that cannot run in CI or this environment.

## Acceptance criteria

- Full Python test suite passes, including search and cross-parent operation
  tests.
- App and relevant prototype/resource checks pass; no missing QML component
  references or `git diff --check` issues remain.
- Target Sailfish validation covers search from Home and nested lists, every
  scope/filter behavior, Unicode query, debounce/paging/groups, opening a result
  from another branch, edge-swipe hierarchy, standard row actions, cross-parent
  Cut/Paste, cycle rejection, and bulk Delete.
- Existing NodePage list, normal Selection Mode, and same-parent operations
  regressions pass.

## Depends on

- `.scratch/node-search/issues/03-result-navigation.md`
- `.scratch/node-search/issues/05-search-selection-actions.md`
