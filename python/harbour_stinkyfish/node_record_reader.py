"""Build and hydrate complete node records from database rows."""

import sqlite3
from dataclasses import asdict, dataclass
from typing import Any, Callable, Dict, List, Tuple

from harbour_stinkyfish.node_types.calc.store import (
    CALC_NODE_TYPE,
    enrich_calc_payload,
)
from harbour_stinkyfish.node_types.check.store import (
    CHECK_NODE_TYPE,
    enrich_check_payload,
)
from harbour_stinkyfish.node_types.todo.store import (
    TODO_NODE_TYPE,
    enrich_todo_payload,
)


PayloadEnricher = Callable[[sqlite3.Connection, sqlite3.Row, Dict[str, Any]], None]


@dataclass(frozen=True)
class NodePayloadSpec:
    table: str
    alias: str
    fields: Tuple[str, ...]
    enrich_payload: PayloadEnricher | None = None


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


_NODE_PAYLOAD_SPECS: Dict[str, NodePayloadSpec] = {
    TODO_NODE_TYPE: NodePayloadSpec(
        'NodeDataTodo', 'todo', ('status',), enrich_todo_payload
    ),
    CALC_NODE_TYPE: NodePayloadSpec(
        'NodeDataCalc', 'calc', ('operator', 'value'), enrich_calc_payload
    ),
    CHECK_NODE_TYPE: NodePayloadSpec(
        'NodeDataCheck',
        'check_data',
        ('is_checked', 'auto_delete', 'move_to_end'),
        enrich_check_payload,
    ),
}


class NodeRecordReader:
    @staticmethod
    def build_query() -> str:
        typed_columns: List[str] = []
        typed_joins: List[str] = []
        for node_type, payload_spec in _NODE_PAYLOAD_SPECS.items():
            table = payload_spec.table
            alias = payload_spec.alias
            typed_columns.extend(
                f'{alias}.{field} AS {alias}_{field}'
                for field in payload_spec.fields
            )
            typed_joins.append(
                f'LEFT JOIN {table} AS {alias} '
                f'ON node.type = \'{node_type}\' AND {alias}.refId = node.id '
            )

        return (
            'SELECT node.id, '
            'node.parentId AS parent_id, '
            'node.position, '
            'node.type, '
            'node.title, '
            'node.description, '
            'node.priority, '
            'node.due_date, '
            'node.mode, '
            + ', '.join(typed_columns)
            + ', (SELECT COUNT(*) FROM NodeMetaData AS child '
            'WHERE child.parentId = node.id) AS num_children '
            'FROM NodeMetaData AS node '
            + ''.join(typed_joins)
        )

    @staticmethod
    def from_row(
        connection: sqlite3.Connection,
        row: sqlite3.Row,
    ) -> NodeRecord:
        row_type: str | None = row['type']
        payload: Dict[str, Any] = {}
        payload_spec = _NODE_PAYLOAD_SPECS.get(row_type) if row_type is not None else None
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
