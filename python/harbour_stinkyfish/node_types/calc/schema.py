"""SQLite schema contribution for CALC nodes."""

import sqlite3


TYPED_DATA_TABLE = 'NodeDataCalc'


def initialize_schema(connection: sqlite3.Connection) -> None:
    connection.execute(
        f'CREATE TABLE IF NOT EXISTS {TYPED_DATA_TABLE} ('
        'refId INTEGER NOT NULL, '
        'operator TEXT, '
        'value TEXT, '
        'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
    )
