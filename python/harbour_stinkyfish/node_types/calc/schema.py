"""SQLite schema contribution for CALC nodes."""

import sqlite3


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(
        'CREATE TABLE IF NOT EXISTS NodeDataCalc ('
        'refId INTEGER NOT NULL, '
        'operator TEXT, '
        'value TEXT, '
        'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
    )
