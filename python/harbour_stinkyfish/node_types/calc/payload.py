"""CALC node payload description."""

from harbour_stinkyfish.node_types.calc.schema import TYPED_DATA_TABLE
from harbour_stinkyfish.node_types.calc.store import enrich_calc_payload
from harbour_stinkyfish.node_types.payload import NodePayloadSpec


PAYLOAD_SPEC = NodePayloadSpec(
    TYPED_DATA_TABLE,
    'calc',
    ('operator', 'value'),
    enrich_calc_payload,
)
