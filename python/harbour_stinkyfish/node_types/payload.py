"""Shared contract for type-owned typed payload descriptions."""

import sqlite3
from dataclasses import dataclass
from typing import Any, Callable, Dict, Tuple


PayloadEnricher = Callable[[sqlite3.Connection, sqlite3.Row, Dict[str, Any]], None]


@dataclass(frozen=True)
class NodePayloadSpec:
    table: str
    alias: str
    fields: Tuple[str, ...]
    enrich_payload: PayloadEnricher | None = None
