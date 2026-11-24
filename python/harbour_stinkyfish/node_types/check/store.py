"""Persistence operations for CHECK node instances."""

import sqlite3
from pathlib import Path
from typing import Any, Dict

from harbour_stinkyfish.database import open_database
from harbour_stinkyfish.node_types.check.settings import DEFAULT_SETTINGS
from harbour_stinkyfish.node_writer import NodeMetadata, NodeWriter


CHECK_NODE_TYPE = 'CHECK'


def _validate_boolean(value: bool, field_name: str) -> None:
    if type(value) is not bool:
        raise ValueError(f'CHECK {field_name} must be a boolean')


def enrich_check_payload(
    connection: sqlite3.Connection,
    row: sqlite3.Row,
    payload: Dict[str, Any],
) -> None:
    del connection, row
    for field_name in ('is_checked', 'auto_delete', 'move_to_end'):
        if field_name in payload:
            payload[field_name] = bool(payload[field_name])


class CheckStore:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.writer = NodeWriter(database_path)

    def create(
        self,
        parent_id: int,
        title: str,
        description: str,
        auto_delete: bool | None = None,
        move_to_end: bool | None = None,
    ) -> int:
        auto_delete = (
            DEFAULT_SETTINGS['auto_delete_default']
            if auto_delete is None else auto_delete
        )
        move_to_end = (
            DEFAULT_SETTINGS['move_to_end_default']
            if move_to_end is None else move_to_end
        )
        _validate_boolean(auto_delete, 'auto_delete')
        _validate_boolean(move_to_end, 'move_to_end')
        metadata = NodeMetadata(
            parent_id=parent_id,
            node_type=CHECK_NODE_TYPE,
            title=title,
            description=description,
        )
        return self.writer.create_node(
            metadata,
            lambda connection, node_id: self._insert_check_data(
                connection,
                node_id,
                auto_delete,
                move_to_end,
            ),
        )

    def update(
        self,
        node_id: int,
        title: str,
        description: str,
        auto_delete: bool,
        move_to_end: bool,
    ) -> None:
        _validate_boolean(auto_delete, 'auto_delete')
        _validate_boolean(move_to_end, 'move_to_end')
        self.writer.update_node(
            node_id,
            CHECK_NODE_TYPE,
            {'title': title, 'description': description},
            lambda connection: self._update_check_options(
                connection,
                node_id,
                auto_delete,
                move_to_end,
            ),
        )

    def set_checked(self, node_id: int, is_checked: bool) -> None:
        _validate_boolean(is_checked, 'is_checked')
        connection = open_database(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                check = connection.execute(
                    'SELECT node.parentId AS parent_id, check_data.move_to_end '
                    'FROM NodeMetaData AS node '
                    'JOIN NodeDataCheck AS check_data ON check_data.refId = node.id '
                    'WHERE node.id = ? AND node.type = ?',
                    (node_id, CHECK_NODE_TYPE),
                ).fetchone()
                if check is None:
                    raise ValueError(f'CHECK data does not exist: {node_id}')
                cursor = connection.execute(
                    'UPDATE NodeDataCheck SET is_checked = ? '
                    'WHERE refId = ?',
                    (int(is_checked), node_id),
                )
                if cursor.rowcount != 1:
                    raise ValueError(f'CHECK data does not exist: {node_id}')
                if is_checked and check['move_to_end']:
                    self._move_to_sibling_end(connection, node_id, check['parent_id'])
        finally:
            connection.close()

    @staticmethod
    def _move_to_sibling_end(
        connection: sqlite3.Connection,
        node_id: int,
        parent_id: int | None,
    ) -> None:
        sibling_ids = CheckStore._sibling_ids(connection, parent_id)
        if not sibling_ids or sibling_ids[-1] == node_id:
            return

        reordered_ids = [sibling_id for sibling_id in sibling_ids if sibling_id != node_id]
        reordered_ids.append(node_id)
        CheckStore._write_sibling_order(connection, parent_id, sibling_ids, reordered_ids)

    @staticmethod
    def _sibling_ids(
        connection: sqlite3.Connection,
        parent_id: int | None,
    ) -> list[int]:
        rows = connection.execute(
            'SELECT id FROM NodeMetaData WHERE parentId IS ? '
            'ORDER BY position, id',
            (parent_id,),
        ).fetchall()
        return [row['id'] for row in rows]

    @staticmethod
    def _write_sibling_order(
        connection: sqlite3.Connection,
        parent_id: int | None,
        sibling_ids: list[int],
        reordered_ids: list[int],
    ) -> None:
        maximum_position = connection.execute(
            'SELECT COALESCE(MAX(position), -1) FROM NodeMetaData WHERE parentId IS ?',
            (parent_id,),
        ).fetchone()[0]
        offset = maximum_position + len(sibling_ids) + 1
        connection.execute(
            'UPDATE NodeMetaData SET position = position + ? WHERE parentId IS ?',
            (offset, parent_id),
        )
        connection.executemany(
            'UPDATE NodeMetaData SET position = ? WHERE id = ?',
            ((position, sibling_id) for position, sibling_id in enumerate(reordered_ids)),
        )

    @staticmethod
    def _insert_check_data(
        connection: sqlite3.Connection,
        node_id: int,
        auto_delete: bool,
        move_to_end: bool,
    ) -> None:
        connection.execute(
            'INSERT INTO NodeDataCheck '
            '(refId, is_checked, auto_delete, move_to_end) '
            'VALUES (?, ?, ?, ?)',
            (node_id, 0, int(auto_delete), int(move_to_end)),
        )

    @staticmethod
    def _update_check_options(
        connection: sqlite3.Connection,
        node_id: int,
        auto_delete: bool,
        move_to_end: bool,
    ) -> None:
        cursor = connection.execute(
            'UPDATE NodeDataCheck SET auto_delete = ?, move_to_end = ? '
            'WHERE refId = ?',
            (int(auto_delete), int(move_to_end), node_id),
        )
        if cursor.rowcount != 1:
            raise ValueError(f'CHECK data does not exist: {node_id}')
