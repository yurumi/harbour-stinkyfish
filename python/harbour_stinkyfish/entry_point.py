"""Python entry points exposed to QML through PyOtherSide."""

from pathlib import Path
import sqlite3
from typing import Any, Callable, Dict, List

from harbour_stinkyfish.application_settings import (
    default_node_type_for_new_node as resolve_default_node_type_for_new_node,
    read_application_settings as read_application_preferences,
    record_last_created_node_type,
    save_add_node_type_for_new_node as resolve_save_add_node_type_for_new_node,
    write_application_settings as write_application_preferences,
)
from harbour_stinkyfish.database import default_database_path, open_database
from harbour_stinkyfish.node_search import (
    NodeSearchCriteria,
    NodeSearchDateOperator,
    NodeSearchScope,
)
from harbour_stinkyfish.node_store import NodeStore
from harbour_stinkyfish.node_types.registry import (
    create_node_type_stores,
    read_type_settings,
    write_type_settings,
)
from harbour_stinkyfish.settings_store import SettingsStore


DATABASE_PATH: Path = default_database_path()
node_store: NodeStore = NodeStore(DATABASE_PATH)
node_type_stores = create_node_type_stores(DATABASE_PATH)
note_store = node_type_stores['NOTE']
todo_store = node_type_stores['TODO']
calc_store = node_type_stores['CALC']
check_store = node_type_stores['CHECK']
settings_store: SettingsStore = SettingsStore()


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
        scope=NodeSearchScope(criteria['scope']),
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


def _call_with_qml_settings_result(operation: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
    try:
        return operation()
    except Exception as error:
        return {'success': False, 'error': str(error)}


def _create_registered_node(
    node_type: str,
    operation: Callable[[], int],
) -> Dict[str, Any]:
    result = _call_with_qml_result(operation, result_key='node_id')
    if not result['success']:
        return result

    try:
        record_last_created_node_type(node_type, settings_store)
    except Exception as error:
        result['warning'] = (
            f'Node created, but its type preference was not saved: {error}'
        )
    return result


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


def move_node_after(node_id: int, sibling_id: int) -> Dict[str, Any]:
    """Place a newly created node after a sibling and return the change result."""
    return _call_with_qml_result(
        lambda: node_store.move_node_after(
            _normalize_qml_integer(node_id),
            _normalize_qml_integer(sibling_id),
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


def clone_nodes_to_parent(
    node_ids: List[int],
    destination_parent_id: int,
) -> Dict[str, Any]:
    """Clone selected node subtrees and return their new root IDs to QML."""
    return _call_with_qml_result(
        lambda: node_store.clone_nodes_to_parent(
            [_normalize_qml_integer(node_id) for node_id in node_ids],
            _normalize_qml_integer(destination_parent_id),
        ),
        result_key='node_ids',
    )


def read_node_type_settings(node_type: str) -> Dict[str, Any]:
    """Read type-owned settings and defaults for QML."""
    return _call_with_qml_settings_result(
        lambda: read_type_settings(node_type, settings_store)
    )


def write_node_type_settings(
    node_type: str,
    values: Dict[str, Any],
) -> Dict[str, Any]:
    """Persist a type-owned settings update from QML."""
    return _call_with_qml_result(
        lambda: write_type_settings(node_type, values, settings_store)
    )


def read_application_settings() -> Dict[str, Any]:
    """Read application-wide preferences and defaults for QML."""
    return _call_with_qml_settings_result(
        lambda: read_application_preferences(settings_store)
    )


def write_application_settings(values: Dict[str, Any]) -> Dict[str, Any]:
    """Persist application-wide preferences supplied by QML."""
    return _call_with_qml_result(
        lambda: write_application_preferences(values, settings_store)
    )


def get_default_node_type() -> Dict[str, Any]:
    """Resolve the selected default node type for a new-node form."""
    return _call_with_qml_settings_result(
        lambda: {
            'success': True,
            'node_type': resolve_default_node_type_for_new_node(settings_store),
        }
    )


def get_save_add_node_type() -> Dict[str, Any]:
    """Resolve the node type for the next Save + Add form."""
    return _call_with_qml_settings_result(
        lambda: {
            'success': True,
            'node_type': resolve_save_add_node_type_for_new_node(
                settings_store
            ),
        }
    )


def create_note(
    parent_id: int,
    title: str,
    description: str,
    priority: int = 0,
) -> Dict[str, Any]:
    """Create a NOTE node and return its ID to QML."""
    return _create_registered_node(
        'NOTE',
        lambda: note_store.create(parent_id, title, description, priority),
    )


def create_todo(
    parent_id: int,
    title: str,
    description: str,
    status: int | float = 0,
    mode: int | float = 0,
) -> Dict[str, Any]:
    """Create a TODO node and return its ID to QML."""
    return _create_registered_node(
        'TODO',
        lambda: todo_store.create(
            parent_id,
            title,
            description,
            _normalize_qml_integer(status),
            _normalize_qml_integer(mode),
        ),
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
    return _create_registered_node(
        'CALC',
        lambda: calc_store.create(
            parent_id,
            title,
            description,
            operator,
            value,
            _normalize_qml_integer(mode),
        ),
    )


def create_check(
    parent_id: int,
    title: str,
    description: str,
    completion_action: str | None = None,
) -> Dict[str, Any]:
    """Create a CHECK node and return its ID to QML."""
    return _create_registered_node(
        'CHECK',
        lambda: check_store.create(
            parent_id,
            title,
            description,
            completion_action,
        ),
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


def update_check(
    node_id: int,
    title: str,
    description: str,
    completion_action: str,
) -> Dict[str, Any]:
    """Update a CHECK node's metadata and completion action."""
    return _call_with_qml_result(
        lambda: check_store.update(
            node_id,
            title,
            description,
            completion_action,
        )
    )


def set_check_state(node_id: int, is_checked: bool) -> Dict[str, Any]:
    """Set a CHECK node's checked state from QML."""
    return _call_with_qml_result(
        lambda: check_store.set_checked(node_id, is_checked)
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
