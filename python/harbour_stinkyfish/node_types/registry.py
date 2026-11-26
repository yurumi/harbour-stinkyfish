"""Static registration of Python node-type contributions."""

from dataclasses import dataclass
from pathlib import Path
import sqlite3
from typing import Any, Callable, Dict, List, Tuple

from harbour_stinkyfish.node_types.payload import NodePayloadSpec

# CALC-type
from harbour_stinkyfish.node_types.calc.payload import (
    PAYLOAD_SPEC as CALC_PAYLOAD_SPEC,
)
from harbour_stinkyfish.node_types.calc.schema import (
    initialize_schema as initialize_calc_schema,
)
from harbour_stinkyfish.node_types.calc.store import CalcStore

# CHECK-type
from harbour_stinkyfish.node_types.check import settings as check_settings
from harbour_stinkyfish.node_types.check.payload import (
    PAYLOAD_SPEC as CHECK_PAYLOAD_SPEC,
)
from harbour_stinkyfish.node_types.check.schema import (
    initialize_schema as initialize_check_schema,
)
from harbour_stinkyfish.node_types.check.store import CHECK_NODE_TYPE, CheckStore

# NOTE-type
from harbour_stinkyfish.node_types.note.schema import (
    TYPED_DATA_TABLE as NOTE_TYPED_DATA_TABLE,
    initialize_schema as initialize_note_schema,
)
from harbour_stinkyfish.node_types.note.store import NoteStore

# TODO-type
from harbour_stinkyfish.node_types.todo.payload import (
    PAYLOAD_SPEC as TODO_PAYLOAD_SPEC,
)
from harbour_stinkyfish.node_types.todo.schema import (
    initialize_schema as initialize_todo_schema,
)
from harbour_stinkyfish.node_types.todo.store import TodoStore


SchemaInitializer = Callable[[sqlite3.Connection], None]


@dataclass(frozen=True)
class NodeTypeDefinition:
    type_id: str
    store_type: Any
    schema_initializer: SchemaInitializer | None
    payload_spec: NodePayloadSpec | None
    settings_module: Any | None = None
    typed_data_table: str | None = None


NODE_TYPE_DEFINITIONS: Tuple[NodeTypeDefinition, ...] = (
    NodeTypeDefinition(
        type_id='NOTE',
        store_type=NoteStore,
        schema_initializer=initialize_note_schema,
        payload_spec=None,
        typed_data_table=NOTE_TYPED_DATA_TABLE,
    ),
    NodeTypeDefinition(
        type_id='TODO',
        store_type=TodoStore,
        schema_initializer=initialize_todo_schema,
        payload_spec=TODO_PAYLOAD_SPEC,
        typed_data_table=TODO_PAYLOAD_SPEC.table,
    ),
    NodeTypeDefinition(
        type_id='CALC',
        store_type=CalcStore,
        schema_initializer=initialize_calc_schema,
        payload_spec=CALC_PAYLOAD_SPEC,
        typed_data_table=CALC_PAYLOAD_SPEC.table,
    ),
    NodeTypeDefinition(
        type_id=CHECK_NODE_TYPE,
        store_type=CheckStore,
        schema_initializer=initialize_check_schema,
        payload_spec=CHECK_PAYLOAD_SPEC,
        settings_module=check_settings,
        typed_data_table=CHECK_PAYLOAD_SPEC.table,
    ),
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
    settings_store.update_namespace(type_id, validated)
    return {'success': True}


def _settings_definition(type_id: str) -> NodeTypeDefinition:
    definition = definition_for_type(type_id)
    if definition.settings_module is None:
        raise ValueError(f'Node type has no settings: {type_id}')
    return definition
