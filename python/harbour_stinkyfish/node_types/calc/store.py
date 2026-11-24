"""Persistence and operator validation for CALC node instances."""

from decimal import Decimal, DecimalException, ROUND_HALF_EVEN, localcontext
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

from harbour_stinkyfish.node_writer import NodeMetadata, NodeWriter


CALC_NODE_TYPE = 'CALC'
CALC_OPERATORS = ('+', '-', '*', '/')
CALC_VALUE_MODE = 0
CALC_EVALUATED_MODE = 1
CALC_PRECISION = 28
DISPLAY_DECIMAL_PLACES = 6
DISPLAY_QUANTUM = Decimal('0.000001')


def _validate_operator(operator: str) -> None:
    if operator not in CALC_OPERATORS:
        raise ValueError('CALC operator must be +, -, *, or /')


def _validate_mode(mode: int) -> None:
    if (
        isinstance(mode, bool)
        or not isinstance(mode, int)
        or mode not in (CALC_VALUE_MODE, CALC_EVALUATED_MODE)
    ):
        raise ValueError('CALC mode must be 0 (value) or 1 (evaluated)')


def compute_calc_result(
    connection: sqlite3.Connection,
    node_id: int,
) -> Decimal | None:
    row = connection.execute(
        'SELECT node.mode, calc.operator, calc.value '
        'FROM NodeMetaData AS node '
        'LEFT JOIN NodeDataCalc AS calc ON calc.refId = node.id '
        "WHERE node.id = ? AND node.type = 'CALC'",
        (node_id,),
    ).fetchone()
    if row is None or row['operator'] not in CALC_OPERATORS:
        return None

    operator: str = row['operator']
    if row['mode'] == CALC_VALUE_MODE:
        return _parse_calc_value(row['value'])
    if row['mode'] != CALC_EVALUATED_MODE:
        return None

    children: List[sqlite3.Row] = connection.execute(
        'SELECT node.id, calc.operator '
        'FROM NodeMetaData AS node '
        'LEFT JOIN NodeDataCalc AS calc ON calc.refId = node.id '
        "WHERE node.parentId = ? AND node.type = 'CALC' "
        'ORDER BY node.position',
        (node_id,),
    ).fetchall()
    with localcontext() as context:
        context.prec = CALC_PRECISION
        result = Decimal(0)
        for child in children:
            try:
                if child['operator'] not in CALC_OPERATORS:
                    return None
                child_result = compute_calc_result(connection, child['id'])
                if child_result is None:
                    return None
                result = _apply_operator(result, child['operator'], child_result)
            except (DecimalException, TypeError):
                return None
        return result


def _parse_calc_value(value: Any) -> Decimal | None:
    try:
        parsed_value = Decimal(value)
    except (DecimalException, TypeError, ValueError):
        return None
    return parsed_value if parsed_value.is_finite() else None


def _apply_operator(
    total: Decimal,
    operator: str,
    value: Decimal,
) -> Decimal:
    if operator == '+':
        return total + value
    if operator == '-':
        return total - value
    if operator == '*':
        return total * value
    if operator == '/':
        return total / value
    raise ValueError(f'Unsupported CALC operator: {operator}')


def _format_calc_result(result: Decimal) -> str:
    display_precision = max(CALC_PRECISION, result.adjusted() + DISPLAY_DECIMAL_PLACES + 1)
    with localcontext() as context:
        context.prec = display_precision
        rounded = result.quantize(DISPLAY_QUANTUM, rounding=ROUND_HALF_EVEN)
    return format(rounded.normalize(), 'f')


def enrich_calc_payload(
    connection: sqlite3.Connection,
    row: sqlite3.Row,
    payload: Dict[str, Any],
) -> None:
    result = compute_calc_result(connection, row['id'])
    if result is None:
        payload['result_state'] = 'invalid'
        return
    payload['result_state'] = 'valid'
    payload['result'] = _format_calc_result(result)


class CalcStore:
    def __init__(self, database_path: str | Path) -> None:
        self.writer = NodeWriter(database_path)

    def create(
        self,
        parent_id: int,
        title: str,
        description: str,
        operator: str,
        value: str,
        mode: int,
    ) -> int:
        _validate_operator(operator)
        _validate_mode(mode)
        metadata = NodeMetadata(
            parent_id=parent_id,
            node_type='CALC',
            title=title,
            description=description,
            mode=mode,
        )
        return self.writer.create_node(
            metadata,
            lambda connection, node_id: self._insert_calc_data(
                connection, node_id, operator, value
            ),
        )

    def update(
        self,
        node_id: int,
        title: str,
        description: str,
        operator: str,
        value: str,
        mode: int,
    ) -> None:
        _validate_operator(operator)
        _validate_mode(mode)
        metadata: Dict[str, Any] = {'title': title, 'description': description}
        metadata['mode'] = mode
        self.writer.update_node(
            node_id,
            'CALC',
            metadata,
            lambda connection: self._update_calc_data(
                connection, node_id, operator, value
            ),
        )

    @staticmethod
    def _insert_calc_data(
        connection: sqlite3.Connection,
        node_id: int,
        operator: str,
        value: str,
    ) -> None:
        connection.execute(
            'INSERT INTO NodeDataCalc (refId, operator, value) VALUES (?, ?, ?)',
            (node_id, operator, value),
        )

    @staticmethod
    def _update_calc_data(
        connection: sqlite3.Connection,
        node_id: int,
        operator: str,
        value: str,
    ) -> None:
        cursor = connection.execute(
            'UPDATE NodeDataCalc SET operator = ?, value = ? WHERE refId = ?',
            (operator, value, node_id),
        )
        if cursor.rowcount != 1:
            raise ValueError(f'CALC data does not exist: {node_id}')
