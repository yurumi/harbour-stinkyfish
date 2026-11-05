"""Read operations for the hierarchical node database."""

import sqlite3
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Iterator, List, Tuple


@dataclass(frozen=True)
class NodePayloadSpec:
    table: str
    alias: str
    fields: Tuple[str, ...]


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
        result = asdict(self)
        if self.type == 'TODO':
            result['payload']['progress_mode'] = self.mode
        return result


_NODE_PAYLOAD_SPECS: Dict[str, NodePayloadSpec] = {
    'TODO': NodePayloadSpec('NodeDataTodo', 'todo', ('status',)),
    'CALC': NodePayloadSpec('NodeDataCalc', 'calc', ('operator', 'value')),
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


def _node_record_from_row(row: sqlite3.Row) -> NodeRecord:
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


class NodeStore:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        if not self.database_path.is_file():
            self._initialize_database()

    def _initialize_database(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection: sqlite3.Connection = sqlite3.connect(str(self.database_path))
        try:
            with connection:
                connection.execute(
                    'CREATE TABLE IF NOT EXISTS NodeMetaData ('
                    'id INTEGER PRIMARY KEY, '
                    'parentId INTEGER, '
                    'position INTEGER, '
                    'type TEXT, '
                    'title TEXT, '
                    'description TEXT, '
                    'priority INTEGER, '
                    'due_date DATETIME, '
                    'mode INTEGER)'
                )
                connection.execute(
                    'CREATE TABLE IF NOT EXISTS NodeDataNote ('
                    'refId INTEGER NOT NULL, '
                    'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
                )
                connection.execute(
                    'CREATE TABLE IF NOT EXISTS NodeDataTodo ('
                    'refId INTEGER NOT NULL, '
                    'status INTEGER, '
                    'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
                )
                connection.execute(
                    'CREATE TABLE IF NOT EXISTS NodeDataCalc ('
                    'refId INTEGER NOT NULL, '
                    'operator TEXT, '
                    'value TEXT, '
                    'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
                )
        finally:
            connection.close()

    def _read_node_records(
        self,
        where_clause: str,
        parameters: Tuple[int, ...],
    ) -> List[Dict[str, Any]]:
        if not self.database_path.is_file():
            raise FileNotFoundError(f'Node database does not exist: {self.database_path}')

        connection_uri: str = f'{self.database_path.resolve().as_uri()}?mode=ro'
        connection: sqlite3.Connection = sqlite3.connect(connection_uri, uri=True)
        connection.row_factory = sqlite3.Row
        try:
            rows: List[sqlite3.Row] = connection.execute(
                _build_node_read_query() + where_clause,
                parameters,
            ).fetchall()
        finally:
            connection.close()

        return [_node_record_from_row(row).to_dict() for row in rows]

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

    @contextmanager
    def _create_node_transaction(
        self,
        parent_id: int,
        node_type: str,
        title: str,
        description: str,
        priority: int,
        mode: int,
    ) -> Iterator[Tuple[sqlite3.Connection, int]]:
        if not self.database_path.is_file():
            raise FileNotFoundError(f'Node database does not exist: {self.database_path}')

        connection: sqlite3.Connection = sqlite3.connect(str(self.database_path))
        try:
            with connection:
                position: int = connection.execute(
                    'SELECT COALESCE(MAX(position), -1) + 1 '
                    'FROM NodeMetaData WHERE parentId = ?',
                    (parent_id,),
                ).fetchone()[0]
                cursor: sqlite3.Cursor = connection.execute(
                    'INSERT INTO NodeMetaData '
                    '(parentId, position, type, title, description, priority, due_date, mode) '
                    'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                    (parent_id, position, node_type, title, description, priority, '', mode),
                )
                node_id: int | None = cursor.lastrowid
                if node_id is None:
                    raise RuntimeError('SQLite did not return the inserted node ID')
                yield connection, node_id
        finally:
            connection.close()

    def create_note(
        self,
        parent_id: int,
        title: str,
        description: str,
        priority: int = 0,
    ) -> int:
        with self._create_node_transaction(
            parent_id, 'NOTE', title, description, priority, 0
        ) as (connection, node_id):
            connection.execute(
                'INSERT INTO NodeDataNote (refId) VALUES (?)',
                (node_id,),
            )

        return node_id

    def create_todo(
        self,
        parent_id: int,
        title: str,
        description: str,
        status: int = 0,
        mode: int = 0,
    ) -> int:
        if isinstance(status, bool) or not isinstance(status, int) or not 0 <= status <= 100:
            raise ValueError('TODO status must be an integer from 0 to 100')
        if isinstance(mode, bool) or not isinstance(mode, int) or mode not in (0, 1):
            raise ValueError('TODO mode must be 0 (manual) or 1 (automatic)')
        with self._create_node_transaction(
            parent_id, 'TODO', title, description, 0, mode
        ) as (connection, node_id):
            connection.execute(
                'INSERT INTO NodeDataTodo (refId, status) VALUES (?, ?)',
                (node_id, status),
            )

        return node_id

    def update_note(
        self,
        node_id: int,
        title: str,
        description: str,
        priority: int | None = None,
    ) -> None:
        if not self.database_path.is_file():
            raise FileNotFoundError(f'Node database does not exist: {self.database_path}')

        connection: sqlite3.Connection = sqlite3.connect(str(self.database_path))
        try:
            with connection:
                cursor: sqlite3.Cursor
                if priority is None:
                    cursor = connection.execute(
                        'UPDATE NodeMetaData SET title = ?, description = ? '
                        'WHERE id = ? AND type = ?',
                        (title, description, node_id, 'NOTE'),
                    )
                else:
                    cursor = connection.execute(
                        'UPDATE NodeMetaData SET title = ?, description = ?, priority = ? '
                        'WHERE id = ? AND type = ?',
                        (title, description, priority, node_id, 'NOTE'),
                    )
                if cursor.rowcount != 1:
                    raise ValueError(f'NOTE node does not exist: {node_id}')
        finally:
            connection.close()

    def delete_node(self, node_id: int) -> None:
        if not self.database_path.is_file():
            raise FileNotFoundError(f'Node database does not exist: {self.database_path}')

        connection: sqlite3.Connection = sqlite3.connect(str(self.database_path))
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
                for table in ('NodeDataNote', 'NodeDataTodo', 'NodeDataCalc'):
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
