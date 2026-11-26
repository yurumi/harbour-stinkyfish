"""SQLite schema contribution for NOTE nodes."""

import sqlite3


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(
        'CREATE TABLE IF NOT EXISTS NodeDataNote ('
        'refId INTEGER NOT NULL, '
        'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
    )
