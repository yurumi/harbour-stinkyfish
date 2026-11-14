# Add scope-aware node search query endpoint

Status: ready-for-agent

## Goal

Provide a tested Python/SQLite search API for hierarchical scope, Unicode text,
field filtering, dynamic type options, hierarchy grouping, and pagination.

## Scope

- Add a dedicated search operation to the node store and expose it via the
  existing Python entry-point result contract.
- Implement current-level, current-subtree (excluding the anchor), and all-node
  scopes, including the defined Home behavior.
- Implement trimmed title/description substring matching using Unicode
  lowercasing, preserving the distinction between ß and SS.
- Implement type and priority multi-select filters, unset priority, due-date
  operators and no-date alternative, and AND/OR criterion combination.
- Return available node types from scope alone, independent of other filters.
- Return complete node records and full Home-to-parent paths for renderer use,
  group separators, and navigation.
- Implement deterministic one-time parent-path grouping, depth-first/sibling
  order within groups, offset/limit paging, and continuation across batches.
- Do not change the database schema or QML-filter the full database.

## Acceptance criteria

- Temporary-SQLite tests cover scope membership, Home, exclusion of subtree
  anchor, traversal through type mismatches, and all stored node types.
- Text tests cover case-insensitive Unicode, literal substrings, trimmed input,
  independent fields, short/inactive queries, and ß remaining distinct from SS.
- Filter tests cover alternatives within fields, AND/OR across active criteria,
  NULL/blank/unparseable dates, strict Before/After, inclusive Between,
  no-date alternative, and absent selected types.
- Results and type options are stable and deterministic; pagination continues
  groups without duplicating their separators and follows documented order.
- Backend failures use the established structured result contract; no schema
  migration is required.

## Depends on

- None.
