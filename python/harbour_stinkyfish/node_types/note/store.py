"""Persistence operations for NOTE node instances."""

import sqlite3
from pathlib import Path
from typing import Any, Dict

from harbour_stinkyfish.node_writer import NodeMetadata, NodeWriter


class NoteStore:
    def __init__(self, database_path: str | Path) -> None:
        self.writer = NodeWriter(database_path)

    def create(
        self,
        parent_id: int,
        title: str,
        description: str,
        priority: int = 0,
    ) -> int:
        metadata = NodeMetadata(
            parent_id=parent_id,
            node_type='NOTE',
            title=title,
            description=description,
            priority=priority,
        )
        return self.writer.create_node(metadata, self._insert_note_data)

    def update(
        self,
        node_id: int,
        title: str,
        description: str,
        priority: int | None = None,
    ) -> None:
        metadata: Dict[str, Any] = {'title': title, 'description': description}
        if priority is not None:
            metadata['priority'] = priority
        self.writer.update_node(node_id, 'NOTE', metadata)

    @staticmethod
    def _insert_note_data(connection: sqlite3.Connection, node_id: int) -> None:
        connection.execute(
            'INSERT INTO NodeDataNote (refId) VALUES (?)',
            (node_id,),
        )
