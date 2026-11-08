# Triage Labels

The skills speak in terms of five canonical triage roles. In this repo's local Markdown tracker, record the corresponding role string as the issue's `Status:` value. The tracker also supports `implemented` for completed issues.

| Role in mattpocock/skills | Status value in this repo | Meaning                                  |
| ------------------------- | ------------------------ | ---------------------------------------- |
| `needs-triage`            | `needs-triage`           | Maintainer needs to evaluate this issue  |
| `needs-info`              | `needs-info`             | Waiting on reporter for more information |
| `ready-for-agent`         | `ready-for-agent`        | Fully specified, ready for an AFK agent  |
| `ready-for-human`         | `ready-for-human`        | Requires human implementation            |
| `wontfix`                 | `wontfix`                | Will not be actioned                     |
| —                         | `implemented`            | Implementation is complete               |

When a skill mentions a role (e.g. "apply the AFK-ready triage label"), use the corresponding status value from this table. Use `implemented` when an issue's implementation is complete.

Edit the "Status value in this repo" column to match whatever vocabulary you actually use.
