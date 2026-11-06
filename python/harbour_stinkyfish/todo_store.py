"""TODO-specific persistence and validation operations."""

import sqlite3
from pathlib import Path
from typing import Any, Dict

from harbour_stinkyfish.node_writer import NodeWriter


def _validate_status(status: int) -> None:
    if isinstance(status, bool) or not isinstance(status, int) or not 0 <= status <= 100:
        raise ValueError('TODO status must be an integer from 0 to 100')


def _validate_mode(mode: int) -> None:
    if isinstance(mode, bool) or not isinstance(mode, int) or mode not in (0, 1):
        raise ValueError('TODO mode must be 0 (manual) or 1 (automatic)')


class TodoStore:
    def __init__(self, database_path: str | Path) -> None:
        self.writer = NodeWriter(database_path)

    def create(
        self,
        parent_id: int,
        title: str,
        description: str,
        status: int = 0,
        mode: int = 0,
    ) -> int:
        _validate_status(status)
        _validate_mode(mode)
        return self.writer.create_node(
            parent_id,
            'TODO',
            title,
            description,
            0,
            mode,
            lambda connection, node_id: self._insert_todo_data(
                connection, node_id, status
            ),
        )

    def update(
        self,
        node_id: int,
        title: str,
        description: str,
        status: int | None = None,
        mode: int | None = None,
    ) -> None:
        if status is not None:
            _validate_status(status)
        if mode is not None:
            _validate_mode(mode)

        metadata: Dict[str, Any] = {'title': title, 'description': description}
        if mode is not None:
            metadata['mode'] = mode
        update_type_data = lambda connection: self._update_todo_data(
            connection, node_id, status
        )
        self.writer.update_node(node_id, 'TODO', metadata, update_type_data)

    @staticmethod
    def _insert_todo_data(
        connection: sqlite3.Connection,
        node_id: int,
        status: int,
    ) -> None:
        connection.execute(
            'INSERT INTO NodeDataTodo (refId, status) VALUES (?, ?)',
            (node_id, status),
        )

    @staticmethod
    def _update_todo_data(
        connection: sqlite3.Connection,
        node_id: int,
        status: int | None,
    ) -> None:
        if status is None:
            typed_data = connection.execute(
                'SELECT 1 FROM NodeDataTodo WHERE refId = ?',
                (node_id,),
            ).fetchone()
            if typed_data is None:
                raise ValueError(f'TODO data does not exist: {node_id}')
            return

        cursor = connection.execute(
            'UPDATE NodeDataTodo SET status = ? WHERE refId = ?',
            (status, node_id),
        )
        if cursor.rowcount != 1:
            raise ValueError(f'TODO data does not exist: {node_id}')
