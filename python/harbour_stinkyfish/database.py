"""SQLite database initialization and connection helpers."""

import os
from pathlib import Path
import sqlite3
from typing import Tuple

from harbour_stinkyfish.node_types.schema_registry import (
    initialize_node_type_schemas,
)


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
            initialize_node_type_schemas(connection)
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
