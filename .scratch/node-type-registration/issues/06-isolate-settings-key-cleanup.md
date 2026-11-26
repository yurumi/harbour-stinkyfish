# Keep obsolete preference cleanup out of SettingsStore

Status: ready-for-agent

## Goal

Keep `SettingsStore` as a generic persistence primitive while moving
type-specific normalization and removal of explicitly obsolete preference keys
to the node type's settings boundary.

## Acceptance criteria

- The generic settings store no longer accepts CHECK-specific obsolete-key
  policy or otherwise needs to know node-type schema details.
- Saving CHECK preferences removes the explicitly obsolete boolean keys.
- Unknown future CHECK keys and unrelated namespaces remain preserved unless
  explicitly marked obsolete by the type.
- Reading and writing malformed or legacy settings retains the current warning
  and fallback behavior.
- Tests cover both obsolete-key removal and preservation of unknown keys.

## Comments
