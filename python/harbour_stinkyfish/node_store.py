"""Read operations for the hierarchical node database."""

import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

from harbour_stinkyfish.database import (
    TYPED_DATA_TABLES,
    initialize_database,
    open_database,
)
from harbour_stinkyfish.calc_store import enrich_calc_payload
from harbour_stinkyfish.todo_store import enrich_todo_payload


PayloadEnricher = Callable[[sqlite3.Connection, sqlite3.Row, Dict[str, Any]], None]
_MOVE_DIRECTIONS = {'up', 'down', 'top', 'bottom'}


@dataclass(frozen=True)
class NodePayloadSpec:
    table: str
    alias: str
    fields: Tuple[str, ...]
    enrich_payload: PayloadEnricher | None = None


@dataclass
class NodeRecord:
    id: int
    parent_id: int | None
    position: int | None
    type: str | None
    title: str | None
    description: str | None
    priority: int | None
    due_date: Any
    mode: int | None
    num_children: int
    payload: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


_NODE_PAYLOAD_SPECS: Dict[str, NodePayloadSpec] = {
    'TODO': NodePayloadSpec(
        'NodeDataTodo', 'todo', ('status',), enrich_todo_payload
    ),
    'CALC': NodePayloadSpec(
        'NodeDataCalc', 'calc', ('operator', 'value'), enrich_calc_payload
    ),
}


def _build_node_read_query() -> str:
    typed_columns: List[str] = []
    typed_joins: List[str] = []
    for node_type, payload_spec in _NODE_PAYLOAD_SPECS.items():
        table: str = payload_spec.table
        alias: str = payload_spec.alias
        typed_columns.extend(
            f'{alias}.{field} AS {alias}_{field}'
            for field in payload_spec.fields
        )
        typed_joins.append(
            f'LEFT JOIN {table} AS {alias} '
            f'ON node.type = \'{node_type}\' AND {alias}.refId = node.id '
        )

    return (
        'SELECT node.id, '
        'node.parentId AS parent_id, '
        'node.position, '
        'node.type, '
        'node.title, '
        'node.description, '
        'node.priority, '
        'node.due_date, '
        'node.mode, '
        + ', '.join(typed_columns)
        + ', (SELECT COUNT(*) FROM NodeMetaData AS child '
        'WHERE child.parentId = node.id) AS num_children '
        'FROM NodeMetaData AS node '
        + ''.join(typed_joins)
    )


def _node_record_from_row(
    connection: sqlite3.Connection,
    row: sqlite3.Row,
) -> NodeRecord:
    row_type: str | None = row['type']
    payload: Dict[str, Any] = {}
    payload_spec: NodePayloadSpec | None = (
        _NODE_PAYLOAD_SPECS.get(row_type) if row_type is not None else None
    )
    if payload_spec is not None:
        alias: str = payload_spec.alias
        for field in payload_spec.fields:
            value: Any = row[f'{alias}_{field}']
            if value is not None:
                payload[field] = value
        if payload_spec.enrich_payload is not None:
            payload_spec.enrich_payload(connection, row, payload)

    return NodeRecord(
        id=row['id'],
        parent_id=row['parent_id'],
        position=row['position'],
        type=row_type,
        title=row['title'],
        description=row['description'],
        priority=row['priority'],
        due_date=row['due_date'],
        mode=row['mode'],
        num_children=row['num_children'],
        payload=payload,
    )


def _calculate_siblings_order(
    all_sibling_ids: List[int],
    selected_sibling_ids: set[int],
    direction: str,
) -> List[int]:
    selected = [node_id for node_id in all_sibling_ids if node_id in selected_sibling_ids]
    unselected = [node_id for node_id in all_sibling_ids if node_id not in selected_sibling_ids]
    if direction == 'top':
        return selected + unselected
    if direction == 'bottom':
        return unselected + selected

    stepped_ids = all_sibling_ids.copy()
    indexes = range(len(stepped_ids) - 1, -1, -1) if direction == 'down' else range(len(stepped_ids))
    step = 1 if direction == 'down' else -1
    for index in indexes:
        node_id = stepped_ids[index]
        neighbor_index = index + step
        if node_id not in selected_sibling_ids or not 0 <= neighbor_index < len(stepped_ids):
            continue
        if stepped_ids[neighbor_index] not in selected_sibling_ids:
            stepped_ids[index], stepped_ids[neighbor_index] = (
                stepped_ids[neighbor_index],
                stepped_ids[index],
            )

    if stepped_ids == all_sibling_ids:
        return all_sibling_ids
    stepped_selected = [node_id for node_id in stepped_ids if node_id in selected_sibling_ids]
    selected_indexes = [
        index for index, node_id in enumerate(stepped_ids) if node_id in selected_sibling_ids
    ]
    furthest_index = max(selected_indexes) if direction == 'down' else min(selected_indexes)
    compact_index = furthest_index + (direction == 'down')
    unselected_before = sum(
        node_id not in selected_sibling_ids for node_id in stepped_ids[:compact_index]
    )
    unselected[unselected_before:unselected_before] = stepped_selected
    return unselected


class NodeStore:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        if not self.database_path.is_file():
            initialize_database(self.database_path)

    def children_of(self, parent_id: int) -> List[Dict[str, Any]]:
        return self._read_node_records(
            'WHERE node.parentId = ? ORDER BY node.position',
            (parent_id,),
        )

    def node_by_id(self, node_id: int) -> Dict[str, Any] | None:
        records: List[Dict[str, Any]] = self._read_node_records(
            'WHERE node.id = ?',
            (node_id,),
        )
        return records[0] if records else None

    def delete_node(self, node_id: int) -> None:
        connection: sqlite3.Connection = open_database(self.database_path)
        try:
            with connection:
                rows: List[sqlite3.Row] = connection.execute(
                    'WITH RECURSIVE descendants(id) AS ('
                    'SELECT id FROM NodeMetaData WHERE id = ? '
                    'UNION ALL '
                    'SELECT child.id FROM NodeMetaData AS child '
                    'JOIN descendants ON child.parentId = descendants.id'
                    ') '
                    'SELECT id FROM descendants',
                    (node_id,),
                ).fetchall()
                node_ids: List[int] = [row[0] for row in rows]
                if not node_ids:
                    return

                placeholders: str = ', '.join('?' for _ in node_ids)
                for table in TYPED_DATA_TABLES:
                    connection.execute(
                        f'DELETE FROM {table} WHERE refId IN ({placeholders})',
                        node_ids,
                    )
                connection.execute(
                    f'DELETE FROM NodeMetaData WHERE id IN ({placeholders})',
                    node_ids,
                )
        finally:
            connection.close()

    def move_nodes_in_direction(self, node_ids: List[int], direction: str) -> bool:
        """Move direct siblings together; return False when their order cannot change."""
        if direction not in _MOVE_DIRECTIONS:
            raise ValueError(f'Invalid sibling move direction: {direction}')
        self._validate_node_ids(node_ids)

        connection = open_database(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                connection.execute('BEGIN IMMEDIATE')
                selected_siblings = self._get_selected_nodes(connection, node_ids)
                all_siblings = self._get_children(
                    connection,
                    selected_siblings[0]['parentId'],
                )
                current_ids = [row['id'] for row in all_siblings]
                moved_ids = _calculate_siblings_order(current_ids, set(node_ids), direction)
                if moved_ids == current_ids:
                    return False

                self._write_sibling_order(connection, all_siblings, moved_ids)
            return True
        finally:
            connection.close()

    def transfer_nodes_to_parent(
        self,
        node_ids: List[int],
        destination_parent_id: int,
    ) -> None:
        """Move selected sibling subtrees to a destination parent atomically."""
        self._validate_node_ids(node_ids)
        if type(destination_parent_id) is not int:
            raise ValueError('Destination parent ID must be an integer')

        connection = open_database(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                connection.execute('BEGIN IMMEDIATE')
                selected_nodes = self._get_selected_nodes(connection, node_ids)
                source_parent_id = selected_nodes[0]['parentId']
                self._validate_transfer_destination(
                    connection,
                    node_ids,
                    destination_parent_id,
                )

                if source_parent_id == destination_parent_id:
                    self._append_selected_siblings(connection, source_parent_id, node_ids)
                    return

                self._move_nodes_to_new_parent(
                    connection,
                    source_parent_id,
                    destination_parent_id,
                    node_ids,
                )
        finally:
            connection.close()

    def _read_node_records(
        self,
        where_clause: str,
        parameters: Tuple[int, ...],
    ) -> List[Dict[str, Any]]:
        connection: sqlite3.Connection = open_database(
            self.database_path,
            read_only=True,
        )
        try:
            rows: List[sqlite3.Row] = connection.execute(
                _build_node_read_query() + where_clause,
                parameters,
            ).fetchall()
            return [_node_record_from_row(connection, row).to_dict() for row in rows]
        finally:
            connection.close()

    @staticmethod
    def _get_children(
        connection: sqlite3.Connection,
        parent_id: int | None,
    ) -> List[sqlite3.Row]:
        return connection.execute(
            'SELECT id, parentId, position FROM NodeMetaData '
            'WHERE parentId IS ? ORDER BY position, id',
            (parent_id,),
        ).fetchall()

    @staticmethod
    def _write_sibling_order(
        connection: sqlite3.Connection,
        siblings: List[sqlite3.Row],
        ordered_ids: List[int],
    ) -> None:
        if not siblings or not ordered_ids:
            return
        positions = [row['position'] for row in siblings]
        offset = max(positions) - min(positions) + len(siblings) + 1
        connection.execute(
            'UPDATE NodeMetaData SET position = position + ? WHERE parentId IS ?',
            (offset, siblings[0]['parentId']),
        )
        for position, node_id in enumerate(ordered_ids):
            connection.execute(
                'UPDATE NodeMetaData SET position = ? WHERE id = ?',
                (position, node_id),
            )

    @staticmethod
    def _validate_node_ids(node_ids: List[int]) -> None:
        if not node_ids or any(type(node_id) is not int for node_id in node_ids):
            raise ValueError('Node IDs must be a non-empty list of integers')
        if len(set(node_ids)) != len(node_ids):
            raise ValueError('Node IDs must be unique')

    @staticmethod
    def _validate_transfer_destination(
        connection: sqlite3.Connection,
        node_ids: List[int],
        destination_parent_id: int,
    ) -> None:
        if destination_parent_id != 0 and connection.execute(
            'SELECT 1 FROM NodeMetaData WHERE id = ?',
            (destination_parent_id,),
        ).fetchone() is None:
            raise ValueError('Destination parent does not exist')

        placeholders = ', '.join('?' for _ in node_ids)
        cycle = connection.execute(
            'WITH RECURSIVE descendants(id) AS ('
            f'SELECT id FROM NodeMetaData WHERE id IN ({placeholders}) '
            'UNION ALL '
            'SELECT child.id FROM NodeMetaData AS child '
            'JOIN descendants ON child.parentId = descendants.id'
            ') '
            'SELECT 1 FROM descendants WHERE id = ?',
            (*node_ids, destination_parent_id),
        ).fetchone()
        if cycle is not None:
            raise ValueError('Destination cannot be a moved node or its descendant')

    @staticmethod
    def _get_selected_nodes(
        connection: sqlite3.Connection,
        node_ids: List[int],
    ) -> List[sqlite3.Row]:
        placeholders = ', '.join('?' for _ in node_ids)
        rows = connection.execute(
            f'SELECT id, parentId FROM NodeMetaData WHERE id IN ({placeholders})',
            node_ids,
        ).fetchall()
        if len(rows) != len(node_ids):
            raise ValueError('All selected nodes must exist')
        if len({row['parentId'] for row in rows}) != 1:
            raise ValueError('All selected nodes must share the same parent')
        return rows

    @staticmethod
    def _append_selected_siblings(
        connection: sqlite3.Connection,
        parent_id: int | None,
        node_ids: List[int],
    ) -> None:
        siblings = NodeStore._get_children(connection, parent_id)
        selected_ids = set(node_ids)
        remaining_ids = [row['id'] for row in siblings if row['id'] not in selected_ids]
        selected_in_order = [row['id'] for row in siblings if row['id'] in selected_ids]
        NodeStore._write_sibling_order(
            connection,
            siblings,
            remaining_ids + selected_in_order,
        )

    @staticmethod
    def _move_nodes_to_new_parent(
        connection: sqlite3.Connection,
        source_parent_id: int | None,
        destination_parent_id: int,
        node_ids: List[int],
    ) -> None:
        source_siblings = NodeStore._get_children(connection, source_parent_id)
        destination_siblings = NodeStore._get_children(connection, destination_parent_id)
        selected_ids = set(node_ids)
        moved_ids = [row['id'] for row in source_siblings if row['id'] in selected_ids]
        remaining_source_ids = [row['id'] for row in source_siblings if row['id'] not in selected_ids]

        NodeStore._write_sibling_order(connection, source_siblings, remaining_source_ids)
        connection.executemany(
            'UPDATE NodeMetaData SET parentId = ?, position = ? WHERE id = ?',
            (
                (destination_parent_id, len(destination_siblings) + index, node_id)
                for index, node_id in enumerate(moved_ids)
            ),
        )
        destination_ids = [row['id'] for row in destination_siblings] + moved_ids
        all_destination_siblings = NodeStore._get_children(
            connection,
            destination_parent_id,
        )
        NodeStore._write_sibling_order(
            connection,
            all_destination_siblings,
            destination_ids,
        )
