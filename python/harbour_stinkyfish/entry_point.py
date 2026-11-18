"""Python entry points exposed to QML through PyOtherSide."""

from pathlib import Path
import sqlite3
from typing import Any, Callable, Dict, List

from harbour_stinkyfish.calc_store import CalcStore
from harbour_stinkyfish.database import default_database_path, open_database
from harbour_stinkyfish.note_store import NoteStore
from harbour_stinkyfish.node_search import (
    NodeSearchCriteria,
    NodeSearchDateOperator,
    NodeSearchScope,
)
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


def _node_search_criteria_from_qml(
    criteria: Dict[str, Any],
) -> NodeSearchCriteria:
    date_operator = criteria.get('date_operator')
    return NodeSearchCriteria(
        anchor_id=_normalize_qml_integer(criteria['anchor_id']),
        scope=NodeSearchScope(
            criteria.get('scope', NodeSearchScope.CURRENT_LEVEL.value)
        ),
        query=criteria.get('query', ''),
        node_types=tuple(criteria.get('node_types', ())),
        priorities=tuple(
            _normalize_qml_integer(priority)
            for priority in criteria.get('priorities', ())
        ),
        date_operator=(
            NodeSearchDateOperator(date_operator)
            if date_operator is not None
            else None
        ),
        date_start=criteria.get('date_start'),
        date_end=criteria.get('date_end'),
        offset=_normalize_qml_integer(criteria.get('offset', 0)),
        query_batch_size=_normalize_qml_integer(
            criteria.get('query_batch_size', 50)
        ),
    )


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


def search_nodes(criteria: Dict[str, Any]) -> Dict[str, Any]:
    """Search nodes from QML and return the established result envelope."""
    return _call_with_qml_result(
        lambda: node_store.search_nodes(_node_search_criteria_from_qml(criteria)),
        result_key='search',
    )


def delete_nodes(node_ids: int | List[int]) -> Dict[str, Any]:
    """Delete selected node subtrees and return the result to QML."""
    normalized_ids = (
        [_normalize_qml_integer(node_id) for node_id in node_ids]
        if isinstance(node_ids, list)
        else _normalize_qml_integer(node_ids)
    )
    return _call_with_qml_result(lambda: node_store.delete_nodes(normalized_ids))


def move_nodes_in_direction(node_ids: List[int], direction: str) -> Dict[str, Any]:
    """Move selected sibling nodes and return the change result to QML."""
    return _call_with_qml_result(
        lambda: node_store.move_nodes_in_direction(
            [_normalize_qml_integer(node_id) for node_id in node_ids],
            direction,
        ),
        result_key='changed',
    )


def transfer_nodes_to_parent(
    node_ids: List[int],
    destination_parent_id: int,
) -> Dict[str, Any]:
    """Transfer selected sibling subtrees and return the result to QML."""
    return _call_with_qml_result(
        lambda: node_store.transfer_nodes_to_parent(
            [_normalize_qml_integer(node_id) for node_id in node_ids],
            _normalize_qml_integer(destination_parent_id),
        ),
    )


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
