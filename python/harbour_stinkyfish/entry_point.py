"""Python entry points exposed to QML through PyOtherSide."""

import os
from pathlib import Path
import sqlite3

from harbour_stinkyfish.note_store import NoteStore
from harbour_stinkyfish.node_store import NodeStore
from harbour_stinkyfish.todo_store import TodoStore


DATA_HOME = Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share')))
DATABASE_PATH = (
    DATA_HOME
    / 'harbour-stinkyfish'
    / 'harbour-stinkyfish'
    / 'data'
    / 'stinkyfish.sqlite'
)
node_store = NodeStore(DATABASE_PATH)
note_store = NoteStore(DATABASE_PATH)
todo_store = TodoStore(DATABASE_PATH)


def _normalize_qml_integer(value):
    """Convert integral QML doubles to Python integers."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def children_of(parent_id):
    """Return direct child nodes for QML."""
    return node_store.children_of(parent_id)


def node_by_id(node_id):
    """Return one node's metadata for QML, or None if it does not exist."""
    return node_store.node_by_id(node_id)


def create_note(parent_id, title, description, priority=0):
    """Create a NOTE node and return its ID to QML."""
    try:
        node_id = note_store.create(parent_id, title, description, priority)
    except Exception as error:
        return {'success': False, 'error': str(error)}

    return {'success': True, 'node_id': node_id}


def create_todo(parent_id, title, description, status=0, mode=0):
    """Create a TODO node and return its ID to QML."""
    try:
        node_id = todo_store.create(
            parent_id,
            title,
            description,
            _normalize_qml_integer(status),
            _normalize_qml_integer(mode),
        )
    except Exception as error:
        return {'success': False, 'error': str(error)}

    return {'success': True, 'node_id': node_id}


def update_note(node_id, title, description, priority=None):
    """Update a NOTE node's title and description from QML."""
    try:
        note_store.update(node_id, title, description, priority)
    except Exception as error:
        return {'success': False, 'error': str(error)}

    return {'success': True}


def update_todo(node_id, title, description, status=None, mode=None):
    """Update a TODO node and return a structured result to QML."""
    try:
        todo_store.update(
            node_id,
            title,
            description,
            _normalize_qml_integer(status) if status is not None else None,
            _normalize_qml_integer(mode) if mode is not None else None,
        )
    except Exception as error:
        return {'success': False, 'error': str(error)}

    return {'success': True}


def delete_node(node_id):
    """Delete a node and its descendants, returning a result to QML."""
    try:
        node_store.delete_node(node_id)
    except Exception as error:
        return {'success': False, 'error': str(error)}

    return {'success': True}


def read_python_database_sample():
    """Read one node from the Python-owned database without writing."""
    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(f'Python-owned database does not exist: {DATABASE_PATH}')

    connection_uri = f'{DATABASE_PATH.resolve().as_uri()}?mode=ro'
    connection = sqlite3.connect(connection_uri, uri=True)
    try:
        row = connection.execute(
            'SELECT id, type, title FROM NodeMetaData ORDER BY id LIMIT 1'
        ).fetchone()
    finally:
        connection.close()

    if row is None:
        return {'database_found': True, 'sample_node': None}

    return {
        'database_found': True,
        'sample_node': {'id': row[0], 'type': row[1], 'title': row[2]},
    }


def ping():
    """Return a fixed marker to verify the Python/QML bridge."""
    return 'python-ready'
