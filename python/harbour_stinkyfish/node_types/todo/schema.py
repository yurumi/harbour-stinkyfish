"""SQLite schema contribution for TODO nodes."""

import sqlite3


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(
        'CREATE TABLE IF NOT EXISTS NodeDataTodo ('
        'refId INTEGER NOT NULL, '
        'status INTEGER, '
        'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
    )
