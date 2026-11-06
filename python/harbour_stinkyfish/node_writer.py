"""Shared transactional writes for node metadata and typed data."""

import sqlite3
from pathlib import Path
from typing import Any, Callable, Dict


TypeDataWriter = Callable[[sqlite3.Connection, int], None]
TypeDataUpdater = Callable[[sqlite3.Connection], None]

_METADATA_COLUMNS = {
    'title': 'title',
    'description': 'description',
    'priority': 'priority',
    'mode': 'mode',
}


class NodeWriter:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)

    def create_node(
        self,
        parent_id: int,
        node_type: str,
        title: str,
        description: str,
        priority: int,
        mode: int,
        write_type_data: TypeDataWriter,
    ) -> int:
        connection = self._connect()
        try:
            with connection:
                node_id = self._insert_node_metadata(
                    connection, parent_id, node_type, title, description, priority, mode
                )
                write_type_data(connection, node_id)
            return node_id
        finally:
            connection.close()

    def update_node(
        self,
        node_id: int,
        node_type: str,
        metadata: Dict[str, Any],
        update_type_data: TypeDataUpdater | None = None,
    ) -> None:
        connection = self._connect()
        try:
            with connection:
                self._update_node_metadata(connection, node_id, node_type, metadata)
                if update_type_data is not None:
                    update_type_data(connection)
        finally:
            connection.close()

    def _connect(self) -> sqlite3.Connection:
        if not self.database_path.is_file():
            raise FileNotFoundError(f'Node database does not exist: {self.database_path}')
        return sqlite3.connect(str(self.database_path))

    @staticmethod
    def _insert_node_metadata(
        connection: sqlite3.Connection,
        parent_id: int,
        node_type: str,
        title: str,
        description: str,
        priority: int,
        mode: int,
    ) -> int:
        position = connection.execute(
            'SELECT COALESCE(MAX(position), -1) + 1 '
            'FROM NodeMetaData WHERE parentId = ?',
            (parent_id,),
        ).fetchone()[0]
        cursor = connection.execute(
            'INSERT INTO NodeMetaData '
            '(parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            (parent_id, position, node_type, title, description, priority, '', mode),
        )
        node_id = cursor.lastrowid
        if node_id is None:
            raise RuntimeError('SQLite did not return the inserted node ID')
        return node_id

    @staticmethod
    def _update_node_metadata(
        connection: sqlite3.Connection,
        node_id: int,
        node_type: str,
        metadata: Dict[str, Any],
    ) -> None:
        if not metadata or any(field not in _METADATA_COLUMNS for field in metadata):
            raise ValueError('Invalid node metadata fields')

        assignments = ', '.join(
            f'{_METADATA_COLUMNS[field]} = ?' for field in metadata
        )
        cursor = connection.execute(
            f'UPDATE NodeMetaData SET {assignments} WHERE id = ? AND type = ?',
            (*metadata.values(), node_id, node_type),
        )
        if cursor.rowcount != 1:
            raise ValueError(f'{node_type} node does not exist: {node_id}')
