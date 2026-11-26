"""SQLite schema and migration contribution for CHECK nodes."""

import sqlite3

from harbour_stinkyfish.node_types.check.settings import (
    COMPLETION_ACTIONS,
    DEFAULT_COMPLETION_ACTION,
)


TYPED_DATA_TABLE = 'NodeDataCheck'
_ALLOWED_ACTIONS_SQL = ', '.join(f"'{action}'" for action in COMPLETION_ACTIONS)
_LEGACY_ACTION_COLUMNS = {'auto_delete', 'move_to_end'}


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(_create_table_sql(TYPED_DATA_TABLE, if_not_exists=True))
    if _has_current_schema(connection):
        return
    _migrate_table(connection)


def _create_table_sql(table_name: str, if_not_exists: bool = False) -> str:
    if_not_exists_sql = 'IF NOT EXISTS ' if if_not_exists else ''
    return (
        f'CREATE TABLE {if_not_exists_sql}{table_name} ('
        'refId INTEGER NOT NULL, '
        'is_checked INTEGER NOT NULL DEFAULT 0, '
        f"completion_action TEXT NOT NULL DEFAULT '{DEFAULT_COMPLETION_ACTION}' "
        f'CHECK(completion_action IN ({_ALLOWED_ACTIONS_SQL})), '
        'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
    )


def _has_current_schema(connection: sqlite3.Connection) -> bool:
    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?",
        (TYPED_DATA_TABLE,),
    ).fetchone()
    if row is None:
        return False
    return _normalize_sql(row[0]) == _normalize_sql(
        _create_table_sql(TYPED_DATA_TABLE)
    )


def _normalize_sql(sql: str) -> str:
    return ' '.join(sql.split())


def _migrate_table(connection: sqlite3.Connection) -> None:
    columns = {
        row[1]
        for row in connection.execute(f'PRAGMA table_info({TYPED_DATA_TABLE})')
    }
    checked_value = 'is_checked' if 'is_checked' in columns else '0'
    completion_action = _completion_action_expression(columns)

    replacement_table = f'{TYPED_DATA_TABLE}_replacement'
    connection.execute(_create_table_sql(replacement_table))
    connection.execute(
        f'INSERT INTO {replacement_table} '
        '(refId, is_checked, completion_action) '
        f'SELECT refId, {checked_value}, {completion_action} '
        f'FROM {TYPED_DATA_TABLE}'
    )
    connection.execute(f'DROP TABLE {TYPED_DATA_TABLE}')
    connection.execute(
        f'ALTER TABLE {replacement_table} RENAME TO {TYPED_DATA_TABLE}'
    )


def _completion_action_expression(columns: set[str]) -> str:
    if 'completion_action' not in columns or _LEGACY_ACTION_COLUMNS & columns:
        return "'keep'"
    return (
        f'CASE WHEN completion_action IN ({_ALLOWED_ACTIONS_SQL}) '
        "THEN completion_action ELSE 'keep' END"
    )
