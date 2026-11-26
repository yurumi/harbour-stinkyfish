"""SQLite schema contribution for TODO nodes."""

import sqlite3


TYPED_DATA_TABLE = 'NodeDataTodo'


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(
        f'CREATE TABLE IF NOT EXISTS {TYPED_DATA_TABLE} ('
        'refId INTEGER NOT NULL, '
        'status INTEGER, '
        'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
    )
