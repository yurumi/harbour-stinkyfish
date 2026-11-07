"""Python entry points exposed to QML through PyOtherSide."""

from pathlib import Path
import sqlite3
from typing import Any, Callable, Dict, List

from harbour_stinkyfish.calc_store import CalcStore
from harbour_stinkyfish.database import default_database_path, open_database
from harbour_stinkyfish.note_store import NoteStore
from harbour_stinkyfish.node_store import NodeStore
from harbour_stinkyfish.todo_store import TodoStore


DATABASE_PATH: Path = default_database_path()
node_store: NodeStore = NodeStore(DATABASE_PATH)
note_store: NoteStore = NoteStore(DATABASE_PATH)
todo_store: TodoStore = TodoStore(DATABASE_PATH)
calc_store: CalcStore = CalcStore(DATABASE_PATH)


def _normalize_qml_integer(value: Any) -> Any:
    """Convert integral QML doubles to Python integers."""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _call_with_qml_result(
    operation: Callable[[], Any],
    result_key: str | None = None,
) -> Dict[str, Any]:
    """Run an operation and wrap its outcome into a QML result dictionary."""
    try:
        value: Any = operation()
    except Exception as error:
        return {'success': False, 'error': str(error)}

    if result_key is not None:
        return {'success': True, result_key: value}
    return {'success': True}


def children_of(parent_id: int) -> List[Dict[str, Any]]:
    """Return direct child nodes for QML."""
    return node_store.children_of(parent_id)


def node_by_id(node_id: int) -> Dict[str, Any] | None:
    """Return one node's metadata for QML, or None if it does not exist."""
    return node_store.node_by_id(node_id)


def create_note(
    parent_id: int,
    title: str,
    description: str,
    priority: int = 0,
) -> Dict[str, Any]:
    """Create a NOTE node and return its ID to QML."""
    return _call_with_qml_result(
        lambda: note_store.create(parent_id, title, description, priority),
        result_key='node_id',
    )


def create_todo(
    parent_id: int,
    title: str,
    description: str,
    status: int | float = 0,
    mode: int | float = 0,
) -> Dict[str, Any]:
    """Create a TODO node and return its ID to QML."""
    return _call_with_qml_result(
        lambda: todo_store.create(
            parent_id,
            title,
            description,
            _normalize_qml_integer(status),
            _normalize_qml_integer(mode),
        ),
        result_key='node_id',
    )


def create_calc(
    parent_id: int,
    title: str,
    description: str,
    operator: str,
    value: str,
    mode: int | float,
) -> Dict[str, Any]:
    """Create a CALC node and return its ID to QML."""
    return _call_with_qml_result(
        lambda: calc_store.create(
            parent_id,
            title,
            description,
            operator,
            value,
            _normalize_qml_integer(mode),
        ),
        result_key='node_id',
    )


def update_note(
    node_id: int,
    title: str,
    description: str,
    priority: int | None = None,
) -> Dict[str, Any]:
    """Update a NOTE node's title and description from QML."""
    return _call_with_qml_result(
        lambda: note_store.update(node_id, title, description, priority)
    )


def update_todo(
    node_id: int,
    title: str,
    description: str,
    status: int | float | None = None,
    mode: int | float | None = None,
) -> Dict[str, Any]:
    """Update a TODO node and return a structured result to QML."""
    return _call_with_qml_result(
        lambda: todo_store.update(
            node_id,
            title,
            description,
            _normalize_qml_integer(status) if status is not None else None,
            _normalize_qml_integer(mode) if mode is not None else None,
        )
    )


def update_calc(
    node_id: int,
    title: str,
    description: str,
    operator: str,
    value: str,
    mode: int | float,
) -> Dict[str, Any]:
    """Update a CALC node and return a structured result to QML."""
    return _call_with_qml_result(
        lambda: calc_store.update(
            node_id,
            title,
            description,
            operator,
            value,
            _normalize_qml_integer(mode),
        )
    )


def delete_node(node_id: int) -> Dict[str, Any]:
    """Delete a node and its descendants, returning a result to QML."""
    return _call_with_qml_result(lambda: node_store.delete_node(node_id))


def move_nodes(node_ids: List[int], direction: str) -> Dict[str, Any]:
    """Move selected sibling nodes and return the change result to QML."""
    return _call_with_qml_result(
        lambda: node_store.move_nodes(node_ids, direction),
        result_key='changed',
    )


def read_python_database_sample() -> Dict[str, Any]:
    """Read one node from the Python-owned database without writing."""
    connection: sqlite3.Connection = open_database(DATABASE_PATH, read_only=True)
    try:
        row: Any = connection.execute(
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
