"""TODO node payload description."""

from harbour_stinkyfish.node_types.payload import NodePayloadSpec
from harbour_stinkyfish.node_types.todo.schema import TYPED_DATA_TABLE
from harbour_stinkyfish.node_types.todo.store import enrich_todo_payload


PAYLOAD_SPEC = NodePayloadSpec(
    TYPED_DATA_TABLE,
    'todo',
    ('status',),
    enrich_todo_payload,
)
