"""CHECK node payload description."""

from harbour_stinkyfish.node_types.check.schema import TYPED_DATA_TABLE
from harbour_stinkyfish.node_types.check.store import enrich_check_payload
from harbour_stinkyfish.node_types.payload import NodePayloadSpec


PAYLOAD_SPEC = NodePayloadSpec(
    TYPED_DATA_TABLE,
    'check_data',
    ('is_checked', 'completion_action'),
    enrich_check_payload,
)
