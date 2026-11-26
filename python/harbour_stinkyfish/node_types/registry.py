"""Static node-type registration for QML and type-owned settings."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

from harbour_stinkyfish.node_types.calc.store import CalcStore
from harbour_stinkyfish.node_types.check import settings as check_settings
from harbour_stinkyfish.node_types.check.store import CHECK_NODE_TYPE, CheckStore
from harbour_stinkyfish.node_types.note.store import NoteStore
from harbour_stinkyfish.node_types.todo.store import TodoStore


@dataclass(frozen=True)
class NodeTypeDefinition:
    type_id: str
    store_type: Any
    settings_module: Any | None = None


NODE_TYPE_DEFINITIONS: Tuple[NodeTypeDefinition, ...] = (
    NodeTypeDefinition('NOTE', NoteStore),
    NodeTypeDefinition('TODO', TodoStore),
    NodeTypeDefinition('CALC', CalcStore),
    NodeTypeDefinition(CHECK_NODE_TYPE, CheckStore, check_settings),
)
NODE_TYPE_IDS: Tuple[str, ...] = tuple(
    definition.type_id for definition in NODE_TYPE_DEFINITIONS
)
_NODE_TYPE_BY_ID: Dict[str, NodeTypeDefinition] = {
    definition.type_id: definition for definition in NODE_TYPE_DEFINITIONS
}


def definition_for_type(type_id: str) -> NodeTypeDefinition:
    try:
        return _NODE_TYPE_BY_ID[type_id]
    except KeyError as error:
        raise ValueError(f'Unregistered node type: {type_id}') from error


def node_types_with_settings() -> List[NodeTypeDefinition]:
    return [
        definition
        for definition in NODE_TYPE_DEFINITIONS
        if definition.settings_module is not None
    ]


def create_node_type_stores(database_path: str | Path) -> Dict[str, Any]:
    return {
        definition.type_id: definition.store_type(database_path)
        for definition in NODE_TYPE_DEFINITIONS
    }


def read_type_settings(type_id: str, settings_store: Any) -> Dict[str, Any]:
    definition = _settings_definition(type_id)
    settings, warning = settings_store.read_namespace(type_id)
    normalized, warnings = definition.settings_module.normalize_settings(settings)
    if warning:
        warnings.insert(0, warning)
    return {
        'success': True,
        'settings': normalized,
        'warning': ' '.join(warnings),
    }


def write_type_settings(
    type_id: str,
    values: Any,
    settings_store: Any,
) -> Dict[str, Any]:
    definition = _settings_definition(type_id)
    validated = definition.settings_module.validate_settings_update(values)
    obsolete_keys = getattr(
        definition.settings_module,
        'OBSOLETE_SETTINGS_KEYS',
        (),
    )
    settings_store.update_namespace(type_id, validated, obsolete_keys)
    return {'success': True}


def _settings_definition(type_id: str) -> NodeTypeDefinition:
    definition = definition_for_type(type_id)
    if definition.settings_module is None:
        raise ValueError(f'Node type has no settings: {type_id}')
    return definition
