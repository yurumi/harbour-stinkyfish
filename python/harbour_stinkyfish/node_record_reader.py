"""Build and hydrate complete node records from database rows."""

import sqlite3
from dataclasses import asdict, dataclass
from typing import Any, Dict, List

from harbour_stinkyfish.node_types.registry import (
    NODE_TYPE_DEFINITIONS,
    NodeTypeDefinition,
)


@dataclass
class NodeRecord:
    id: int
    parent_id: int | None
    position: int | None
    type: str | None
    title: str | None
    description: str | None
    priority: int | None
    due_date: Any
    mode: int | None
    num_children: int
    payload: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _registered_node_types_with_payloads() -> Dict[str, NodeTypeDefinition]:
    node_types_with_payloads: Dict[str, NodeTypeDefinition] = {}
    for definition in NODE_TYPE_DEFINITIONS:
        if definition.payload_spec is None or definition.typed_data_table is None:
            continue
        node_types_with_payloads[definition.type_id] = definition
    return node_types_with_payloads


_NODE_TYPES_WITH_PAYLOADS = _registered_node_types_with_payloads()


class NodeRecordReader:
    @staticmethod
    def build_query() -> str:
        selected_columns: List[str] = [
            'node.id',
            'node.parentId AS parent_id',
            'node.position',
            'node.type',
            'node.title',
            'node.description',
            'node.priority',
            'node.due_date',
            'node.mode',
        ]
        typed_joins: List[str] = []
        for node_type, definition in _NODE_TYPES_WITH_PAYLOADS.items():
            payload_spec = definition.payload_spec
            table = definition.typed_data_table
            if payload_spec is None or table is None:
                continue
            alias = payload_spec.alias
            selected_columns.extend(
                f'{alias}.{field} AS {alias}_{field}'
                for field in payload_spec.fields
            )
            typed_joins.append(
                f'LEFT JOIN {table} AS {alias} '
                f'ON node.type = \'{node_type}\' AND {alias}.refId = node.id '
            )
        selected_columns.append(
            '(SELECT COUNT(*) FROM NodeMetaData AS child '
            'WHERE child.parentId = node.id) AS num_children'
        )

        return (
            'SELECT '
            + ', '.join(selected_columns)
            + ' FROM NodeMetaData AS node '
            + ''.join(typed_joins)
        )

    @staticmethod
    def from_row(
        connection: sqlite3.Connection,
        row: sqlite3.Row,
    ) -> NodeRecord:
        row_type: str | None = row['type']
        payload: Dict[str, Any] = {}
        definition = (
            _NODE_TYPES_WITH_PAYLOADS.get(row_type) if row_type is not None else None
        )
        payload_spec = definition.payload_spec if definition is not None else None
        if payload_spec is not None:
            for field in payload_spec.fields:
                value = row[f'{payload_spec.alias}_{field}']
                if value is not None:
                    payload[field] = value
            if payload_spec.enrich_payload is not None:
                payload_spec.enrich_payload(connection, row, payload)

        return NodeRecord(
            id=row['id'],
            parent_id=row['parent_id'],
            position=row['position'],
            type=row_type,
            title=row['title'],
            description=row['description'],
            priority=row['priority'],
            due_date=row['due_date'],
            mode=row['mode'],
            num_children=row['num_children'],
            payload=payload,
        )
