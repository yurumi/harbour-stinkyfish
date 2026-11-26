# Preserve legacy CHECK preference keys

Status: wontfix

## Decision

Do not add cleanup or migration for the old CHECK JSON keys. They remain stored
and are returned as unknown preferences, but current CHECK behavior ignores
them. New action preferences are written alongside them.

## Rationale

- Retaining these small values avoids discarding preferences that an older app
  version could use after a downgrade.
- Their presence does not affect current CHECK behavior or require a migration.

## Comments

- `SettingsStore` remains a generic read/merge/write service and preserves
  unknown namespace values when saving.
