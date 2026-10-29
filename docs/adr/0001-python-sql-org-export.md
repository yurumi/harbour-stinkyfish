---
status: accepted
---

# Use Python with SQL storage and Org export

Keep QML as the UI, use Python for application logic, and retain SQL as the authoritative store; provide an Org-roam-style exporter for interoperability. This separates the preference for Python over JavaScript from the desire to work with Org files, while avoiding making Org parsing and round-trip behavior part of the app's core persistence path.

The initial exporter is one-way: external edits to exported Org files are not imported or reconciled. The exact export schema remains to be specified.

## Considered options

- **Keep JavaScript/QML/SQL:** retains the existing storage model, but does not address the preference to avoid JavaScript.
- **Make Org files the authoritative store:** offers direct editing in Org tools, but couples core persistence to the Org representation and its parsing and consistency rules; this is not needed if export meets the interoperability goal.
