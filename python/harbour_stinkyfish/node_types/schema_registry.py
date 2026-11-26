"""Static registration of node-type SQLite schema contributions."""

import sqlite3
from typing import Callable, Tuple

from harbour_stinkyfish.node_types.calc.schema import (
    initialize_schema as initialize_calc_schema,
)
from harbour_stinkyfish.node_types.check.schema import (
    initialize_schema as initialize_check_schema,
)
from harbour_stinkyfish.node_types.note.schema import (
    initialize_schema as initialize_note_schema,
)
from harbour_stinkyfish.node_types.todo.schema import (
    initialize_schema as initialize_todo_schema,
)


SchemaInitializer = Callable[[sqlite3.Connection], None]

NODE_TYPE_SCHEMA_INITIALIZERS: Tuple[SchemaInitializer, ...] = (
    initialize_note_schema,
    initialize_todo_schema,
    initialize_calc_schema,
    initialize_check_schema,
)


def initialize_node_type_schemas(connection: sqlite3.Connection) -> None:
    for initialize_schema in NODE_TYPE_SCHEMA_INITIALIZERS:
        initialize_schema(connection)
