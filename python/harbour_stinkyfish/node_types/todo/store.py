"""Persistence and validation operations for TODO node instances."""

import sqlite3
from pathlib import Path
from typing import Any, Dict, List

from harbour_stinkyfish.node_writer import NodeMetadata, NodeWriter


TODO_NODE_TYPE = 'TODO'
MANUAL_PROGRESS_MODE: int = 0
COMPUTED_PROGRESS_MODE: int = 1


def _validate_status(status: int) -> None:
    if isinstance(status, bool) or not isinstance(status, int) or not 0 <= status <= 100:
        raise ValueError('TODO status must be an integer from 0 to 100')


def _validate_mode(mode: int) -> None:
    if (
        isinstance(mode, bool)
        or not isinstance(mode, int)
        or mode not in (MANUAL_PROGRESS_MODE, COMPUTED_PROGRESS_MODE)
    ):
        raise ValueError('TODO mode must be 0 (manual) or 1 (automatic)')


def compute_progress(
    connection: sqlite3.Connection,
    node_id: int,
) -> int:
    rows: List[sqlite3.Row] = connection.execute(
        'SELECT node.id, node.mode, todo.status '
        'FROM NodeMetaData AS node '
        'LEFT JOIN NodeDataTodo AS todo ON todo.refId = node.id '
        'WHERE node.parentId = ? AND node.type = \'TODO\' '
        'ORDER BY node.position',
        (node_id,),
    ).fetchall()
    sum_progress: float = 0.0
    todo_count: int = 0
    for row in rows:
        if row['mode'] == COMPUTED_PROGRESS_MODE:
            child_progress: int = compute_progress(connection, row['id'])
        else:
            status: Any = row['status']
            if status is None:
                continue
            child_progress = status
        sum_progress += child_progress
        todo_count += 1

    if todo_count == 0:
        return 0
    return int(round(sum_progress / todo_count))


def enrich_todo_payload(
    connection: sqlite3.Connection,
    row: sqlite3.Row,
    payload: Dict[str, Any],
) -> None:
    payload['progress_mode'] = row['mode']
    if row['mode'] == COMPUTED_PROGRESS_MODE:
        payload['progress'] = compute_progress(connection, row['id'])


class TodoStore:
    def __init__(self, database_path: str | Path) -> None:
        self.writer = NodeWriter(database_path)

    def create(
        self,
        parent_id: int,
        title: str,
        description: str,
        status: int = 0,
        mode: int = MANUAL_PROGRESS_MODE,
    ) -> int:
        _validate_status(status)
        _validate_mode(mode)
        metadata = NodeMetadata(
            parent_id=parent_id,
            node_type='TODO',
            title=title,
            description=description,
            mode=mode,
        )
        return self.writer.create_node(
            metadata,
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
