"""Persistence operations for CHECK node instances."""

import sqlite3
from pathlib import Path
from typing import Any, Dict

from harbour_stinkyfish.database import open_database
from harbour_stinkyfish.node_types.check.settings import (
    COMPLETION_ACTIONS,
    DELETE,
    MOVE_TO_END,
    normalize_settings,
)
from harbour_stinkyfish.node_writer import NodeMetadata, NodeWriter
from harbour_stinkyfish.settings_store import SettingsStore


CHECK_NODE_TYPE = 'CHECK'


def _validate_completion_action(action: str) -> None:
    if action not in COMPLETION_ACTIONS:
        choices = ', '.join(COMPLETION_ACTIONS)
        raise ValueError(f'CHECK completion_action must be one of: {choices}')


def _validate_boolean(value: bool, field_name: str) -> None:
    if type(value) is not bool:
        raise ValueError(f'CHECK {field_name} must be a boolean')


def enrich_check_payload(
    connection: sqlite3.Connection,
    row: sqlite3.Row,
    payload: Dict[str, Any],
) -> None:
    del connection, row
    if 'is_checked' in payload:
        payload['is_checked'] = bool(payload['is_checked'])


class CheckStore:
    def __init__(
        self,
        database_path: str | Path,
        settings_store: SettingsStore | None = None,
    ) -> None:
        self.database_path = Path(database_path)
        self.writer = NodeWriter(database_path)
        self.settings_store = (
            settings_store if settings_store is not None else SettingsStore()
        )

    def create(
        self,
        parent_id: int,
        title: str,
        description: str,
        completion_action: str | None = None,
    ) -> int:
        completion_action = self._resolve_completion_action(completion_action)
        _validate_completion_action(completion_action)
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
                completion_action,
            ),
        )

    def _resolve_completion_action(self, completion_action: str | None) -> str:
        if completion_action is not None:
            return completion_action
        settings, _ = self.settings_store.read_namespace(CHECK_NODE_TYPE)
        normalized_settings, _ = normalize_settings(settings)
        return normalized_settings['completion_action_default']

    def update(
        self,
        node_id: int,
        title: str,
        description: str,
        completion_action: str,
    ) -> None:
        _validate_completion_action(completion_action)
        self.writer.update_node(
            node_id,
            CHECK_NODE_TYPE,
            {'title': title, 'description': description},
            lambda connection: self._update_completion_action(
                connection,
                node_id,
                completion_action,
            ),
        )

    def set_checked(self, node_id: int, is_checked: bool) -> None:
        _validate_boolean(is_checked, 'is_checked')
        connection = open_database(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                check = connection.execute(
                    'SELECT node.parentId AS parent_id, check_data.completion_action '
                    'FROM NodeMetaData AS node '
                    'JOIN NodeDataCheck AS check_data ON check_data.refId = node.id '
                    'WHERE node.id = ? AND node.type = ?',
                    (node_id, CHECK_NODE_TYPE),
                ).fetchone()
                if check is None:
                    raise ValueError(f'CHECK data does not exist: {node_id}')
                completion_action = check['completion_action']
                if is_checked and completion_action == DELETE:
                    raise ValueError('CHECK is configured to be deleted when checked')
                cursor = connection.execute(
                    'UPDATE NodeDataCheck SET is_checked = ? '
                    'WHERE refId = ?',
                    (int(is_checked), node_id),
                )
                if cursor.rowcount != 1:
                    raise ValueError(f'CHECK data does not exist: {node_id}')
                if is_checked and completion_action == MOVE_TO_END:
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
        completion_action: str,
    ) -> None:
        connection.execute(
            'INSERT INTO NodeDataCheck '
            '(refId, is_checked, completion_action) '
            'VALUES (?, ?, ?)',
            (node_id, 0, completion_action),
        )

    @staticmethod
    def _update_completion_action(
        connection: sqlite3.Connection,
        node_id: int,
        completion_action: str,
    ) -> None:
        cursor = connection.execute(
            'UPDATE NodeDataCheck SET completion_action = ? '
            'WHERE refId = ?',
            (completion_action, node_id),
        )
        if cursor.rowcount != 1:
            raise ValueError(f'CHECK data does not exist: {node_id}')
