"""Shared transactional writes for node metadata and typed data."""

from dataclasses import dataclass
import sqlite3
from pathlib import Path
from typing import Any, Callable, Dict

from harbour_stinkyfish.database import open_database


TypeDataWriter = Callable[[sqlite3.Connection, int], None]
TypeDataUpdater = Callable[[sqlite3.Connection], None]

_METADATA_COLUMNS = {
    'title': 'title',
    'description': 'description',
    'priority': 'priority',
    'mode': 'mode',
}


@dataclass(frozen=True)
class NodeMetadata:
    parent_id: int
    node_type: str
    title: str
    description: str
    priority: int = 0
    mode: int = 0


class NodeWriter:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)

    def create_node(
        self,
        metadata: NodeMetadata,
        write_type_data: TypeDataWriter,
    ) -> int:
        connection = open_database(self.database_path)
        try:
            with connection:
                node_id = self._insert_node_metadata(connection, metadata)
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
        connection = open_database(self.database_path)
        try:
            with connection:
                self._update_node_metadata(connection, node_id, node_type, metadata)
                if update_type_data is not None:
                    update_type_data(connection)
        finally:
            connection.close()

    @staticmethod
    def _insert_node_metadata(
        connection: sqlite3.Connection,
        metadata: NodeMetadata,
    ) -> int:
        position = connection.execute(
            'SELECT COALESCE(MAX(position), -1) + 1 '
            'FROM NodeMetaData WHERE parentId = ?',
            (metadata.parent_id,),
        ).fetchone()[0]
        cursor = connection.execute(
            'INSERT INTO NodeMetaData '
            '(parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            (
                metadata.parent_id,
                position,
                metadata.node_type,
                metadata.title,
                metadata.description,
                metadata.priority,
                '',
                metadata.mode,
            ),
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
