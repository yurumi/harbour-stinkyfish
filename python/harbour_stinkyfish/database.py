"""SQLite database initialization and connection helpers."""

import os
from pathlib import Path
import sqlite3
from typing import Tuple


TYPED_DATA_TABLES: Tuple[str, ...] = (
    'NodeDataNote',
    'NodeDataTodo',
    'NodeDataCalc',
    'NodeDataCheck',
)


def default_database_path() -> Path:
    data_home: Path = Path(
        os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share'))
    )
    return (
        data_home
        / 'harbour-stinkyfish'
        / 'harbour-stinkyfish'
        / 'data'
        / 'stinkyfish.sqlite'
    )


def initialize_database(database_path: Path) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection: sqlite3.Connection = sqlite3.connect(str(database_path))
    try:
        with connection:
            connection.execute(
                'CREATE TABLE IF NOT EXISTS NodeMetaData ('
                'id INTEGER PRIMARY KEY, '
                'parentId INTEGER, '
                'position INTEGER, '
                'type TEXT, '
                'title TEXT, '
                'description TEXT, '
                'priority INTEGER, '
                'due_date DATETIME, '
                'mode INTEGER)'
            )
            connection.execute(
                'CREATE TABLE IF NOT EXISTS NodeDataNote ('
                'refId INTEGER NOT NULL, '
                'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
            )
            connection.execute(
                'CREATE TABLE IF NOT EXISTS NodeDataTodo ('
                'refId INTEGER NOT NULL, '
                'status INTEGER, '
                'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
            )
            connection.execute(
                'CREATE TABLE IF NOT EXISTS NodeDataCalc ('
                'refId INTEGER NOT NULL, '
                'operator TEXT, '
                'value TEXT, '
                'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
            )
            connection.execute(
                'CREATE TABLE IF NOT EXISTS NodeDataCheck ('
                'refId INTEGER NOT NULL, '
                'is_checked INTEGER NOT NULL DEFAULT 0, '
                'auto_delete INTEGER NOT NULL, '
                'move_to_end INTEGER NOT NULL, '
                'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
            )
    finally:
        connection.close()


def open_database(
    database_path: Path,
    read_only: bool = False,
) -> sqlite3.Connection:
    if not database_path.is_file():
        raise FileNotFoundError(f'Node database does not exist: {database_path}')

    if read_only:
        connection_uri: str = f'{database_path.resolve().as_uri()}?mode=ro'
        connection: sqlite3.Connection = sqlite3.connect(connection_uri, uri=True)
        connection.row_factory = sqlite3.Row
        return connection

    return sqlite3.connect(str(database_path))
