# Register typed payload hydration

Status: ready-for-agent

## Goal

Make each node type's payload table, selected fields, and optional enrichment
available through the Python type-registration contract. The shared record
reader should compose the registered specs instead of maintaining its own
type-to-payload mapping.

## Acceptance criteria

- NOTE, TODO, CALC, and CHECK payload behavior is represented by their type
  contributions, including CHECK completion action fields and CALC enrichment.
- A type without a typed payload can explicitly contribute no payload spec.
- The reader continues to handle missing typed rows and unknown node types
  without breaking shared node records.
- Tests verify current payload fields and enrichment through the public record
  read behavior.
- No type-specific payload table/field mapping remains in the generic reader.

## Depends on

- [01 — Centralize Python node-type contributions](01-centralize-python-type-contributions.md)

## Comments
