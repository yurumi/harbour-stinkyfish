# Derive typed-data cleanup from registration

Status: ready-for-agent

## Goal

Remove the hardcoded typed-table list from generic node deletion. Determine
typed-data cleanup from the same registered type contributions used for schema
and payload behavior.

## Acceptance criteria

- Deleting a node or subtree removes all registered typed data in the same
  transaction as node metadata, including CHECK data.
- Adding a registered type's typed table does not require editing a parallel
  list in `node_store.py`.
- Empty and mixed-type subtrees continue to delete correctly, and transaction
  rollback behavior is unchanged.
- Tests verify that typed rows for every registered type are removed and that
  unknown node types do not cause deletion failures.

## Depends on

- [01 — Centralize Python node-type contributions](01-centralize-python-type-contributions.md)

## Comments
