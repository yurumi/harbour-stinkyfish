"""Scope-aware search over hierarchical node records."""

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Tuple

from harbour_stinkyfish.database import open_database
from harbour_stinkyfish.node_record_reader import NodeRecordReader


class NodeSearchScope(str, Enum):
    CURRENT_LEVEL = 'current_level'
    CURRENT_SUBTREE = 'current_subtree'
    ALL_NODES = 'all_nodes'


class NodeSearchMatchMode(str, Enum):
    AND = 'AND'
    OR = 'OR'


class NodeSearchDateOperator(str, Enum):
    BEFORE = 'before'
    AFTER = 'after'
    BETWEEN = 'between'


def _validate_enum_value(value: Any, enum_type: type[Enum], field_name: str) -> None:
    if not isinstance(value, enum_type):
        raise ValueError(f'{field_name} must be a {enum_type.__name__} value')


@dataclass(frozen=True)
class NodeSearchCriteria:
    anchor_id: int
    scope: NodeSearchScope = NodeSearchScope.CURRENT_LEVEL
    query: str = ''
    node_types: Tuple[str, ...] = ()
    priorities: Tuple[int | None, ...] = ()
    date_operator: NodeSearchDateOperator | None = None
    date_start: str | None = None
    date_end: str | None = None
    include_no_date: bool = False
    match_mode: NodeSearchMatchMode = NodeSearchMatchMode.AND
    offset: int = 0
    query_batch_size: int = 50

    def __post_init__(self) -> None:
        _validate_enum_value(self.scope, NodeSearchScope, 'Search scope')
        _validate_enum_value(self.match_mode, NodeSearchMatchMode, 'Match mode')
        if self.date_operator is not None:
            _validate_enum_value(
                self.date_operator,
                NodeSearchDateOperator,
                'Due-date operator',
            )


def _parse_search_date(value: Any) -> date | None:
    if value is None or not str(value).strip():
        return None
    normalized_value = str(value).strip().replace('Z', '+00:00')
    try:
        return datetime.fromisoformat(normalized_value).date()
    except ValueError:
        try:
            return date.fromisoformat(normalized_value)
        except ValueError:
            return None


def _validate_search_criteria(criteria: NodeSearchCriteria) -> None:
    if criteria.date_operator is not None:
        if _parse_search_date(criteria.date_start) is None:
            raise ValueError('A valid date range start is required')
        if criteria.date_operator == NodeSearchDateOperator.BETWEEN:
            if _parse_search_date(criteria.date_end) is None:
                raise ValueError('A valid date range end is required')
            if _parse_search_date(criteria.date_start) > _parse_search_date(criteria.date_end):
                raise ValueError('Invalid date range: start must not be after end')
    if criteria.offset < 0 or criteria.query_batch_size < 1:
        raise ValueError(
            'Search offset must be non-negative and query batch size must be positive'
        )


def _sort_node_rows(rows: List[sqlite3.Row]) -> List[sqlite3.Row]:
    return sorted(
        rows,
        key=lambda row: (
            row['position'] is None,
            row['position'] if row['position'] is not None else 0,
            row['id'],
        ),
    )


def _walk_search_scope(
    rows: List[sqlite3.Row],
    criteria: NodeSearchCriteria,
) -> List[sqlite3.Row]:
    by_parent: Dict[int | None, List[sqlite3.Row]] = {}
    by_id = {row['id']: row for row in rows}
    for row in rows:
        by_parent.setdefault(row['parent_id'], []).append(row)
    for siblings in by_parent.values():
        siblings[:] = _sort_node_rows(siblings)

    if criteria.scope == NodeSearchScope.CURRENT_LEVEL:
        return list(by_parent.get(criteria.anchor_id, []))

    roots = (
        list(by_parent.get(0, []))
        if criteria.scope == NodeSearchScope.ALL_NODES
        else list(by_parent.get(criteria.anchor_id, []))
    )
    visited: set[int] = set()
    ordered: List[sqlite3.Row] = []
    stack = list(reversed(roots))
    while stack:
        row = stack.pop()
        if row['id'] in visited:
            continue
        visited.add(row['id'])
        ordered.append(row)
        stack.extend(reversed(by_parent.get(row['id'], [])))

    if criteria.scope == NodeSearchScope.ALL_NODES:
        for row in _sort_node_rows(list(by_id.values())):
            if row['id'] in visited:
                continue
            stack = [row]
            while stack:
                current = stack.pop()
                if current['id'] in visited:
                    continue
                visited.add(current['id'])
                ordered.append(current)
                stack.extend(reversed(by_parent.get(current['id'], [])))
    return ordered


def _node_matches_search_criteria(
    row: sqlite3.Row,
    criteria: NodeSearchCriteria,
) -> bool:
    normalized_query = criteria.query.strip().lower()
    active_checks: List[bool] = []
    if len(normalized_query) >= 2:
        active_checks.append(
            normalized_query in (row['title'] or '').lower()
            or normalized_query in (row['description'] or '').lower()
        )
    if criteria.node_types:
        active_checks.append(row['type'] in criteria.node_types)
    if criteria.priorities:
        active_checks.append(row['priority'] in criteria.priorities)
    if criteria.date_operator is not None or criteria.include_no_date:
        active_checks.append(_matches_due_date(row['due_date'], criteria))
    if not active_checks:
        return False
    return (
        all(active_checks)
        if criteria.match_mode == NodeSearchMatchMode.AND
        else any(active_checks)
    )


def _matches_due_date(value: Any, criteria: NodeSearchCriteria) -> bool:
    parsed_value = _parse_search_date(value)
    if parsed_value is None:
        return criteria.include_no_date and (value is None or not str(value).strip())
    if criteria.date_operator is None:
        return False
    start = _parse_search_date(criteria.date_start)
    if criteria.date_operator == NodeSearchDateOperator.BEFORE:
        return parsed_value < start
    if criteria.date_operator == NodeSearchDateOperator.AFTER:
        return parsed_value > start
    end = _parse_search_date(criteria.date_end)
    return start <= parsed_value <= end


def _node_parent_path(
    row: sqlite3.Row,
    rows_by_id: Dict[int, sqlite3.Row],
) -> List[sqlite3.Row]:
    path: List[sqlite3.Row] = []
    parent_id = row['parent_id']
    visited: set[int] = set()
    while parent_id not in (None, 0) and parent_id in rows_by_id:
        if parent_id in visited:
            break
        visited.add(parent_id)
        parent = rows_by_id[parent_id]
        path.append(parent)
        parent_id = parent['parent_id']
    path.reverse()
    return path


def _group_search_matches(
    rows: List[sqlite3.Row],
    rows_by_id: Dict[int, sqlite3.Row],
) -> List[sqlite3.Row]:
    grouped_rows: Dict[Tuple[int, ...], List[sqlite3.Row]] = {}
    for row in rows:
        path_key = tuple(
            parent['id'] for parent in _node_parent_path(row, rows_by_id)
        )
        grouped_rows.setdefault(path_key, []).append(row)
    return [row for group in grouped_rows.values() for row in group]


class NodeSearch:
    """Execute scope-aware searches over node records."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)

    def search(self, criteria: NodeSearchCriteria) -> Dict[str, Any]:
        _validate_search_criteria(criteria)
        connection = open_database(self.database_path, read_only=True)
        try:
            rows = connection.execute(
                NodeRecordReader.build_query() + ' ORDER BY node.position, node.id'
            ).fetchall()
            scope_rows = _walk_search_scope(rows, criteria)
            available_types = sorted(
                {row['type'] for row in scope_rows if row['type'] is not None}
            )
            matching_rows = [
                row for row in scope_rows
                if _node_matches_search_criteria(row, criteria)
            ]
            rows_by_id = {row['id']: row for row in rows}
            matching_rows = _group_search_matches(matching_rows, rows_by_id)
            total = len(matching_rows)
            page_end = criteria.offset + criteria.query_batch_size
            page_rows = matching_rows[criteria.offset:page_end]
            results = self._result_records(connection, page_rows, rows_by_id)
            return {
                'results': results,
                'available_types': available_types,
                'total': total,
                'has_more': criteria.offset + len(results) < total,
            }
        finally:
            connection.close()

    def _result_records(
        self,
        connection: sqlite3.Connection,
        result_rows: List[sqlite3.Row],
        rows_by_id: Dict[int, sqlite3.Row],
    ) -> List[Dict[str, Any]]:
        required_rows: Dict[int, sqlite3.Row] = {}
        paths: Dict[int, List[sqlite3.Row]] = {}
        for row in result_rows:
            paths[row['id']] = _node_parent_path(row, rows_by_id)
            required_rows[row['id']] = row
            required_rows.update({parent['id']: parent for parent in paths[row['id']]})
        records = {
            node_id: NodeRecordReader.from_row(connection, row).to_dict()
            for node_id, row in required_rows.items()
        }
        return [
            {
                'node': records[row['id']],
                'parent_path': [records[parent['id']] for parent in paths[row['id']]],
            }
            for row in result_rows
        ]
