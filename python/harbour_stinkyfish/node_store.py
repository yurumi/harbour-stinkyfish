"""Read operations for the hierarchical node database."""

import sqlite3
from pathlib import Path


class NodeStore:
    def __init__(self, database_path):
        self.database_path = Path(database_path)

    def children_of(self, parent_id):
        if not self.database_path.is_file():
            raise FileNotFoundError(f'Node database does not exist: {self.database_path}')

        connection_uri = f'{self.database_path.resolve().as_uri()}?mode=ro'
        connection = sqlite3.connect(connection_uri, uri=True)
        connection.row_factory = sqlite3.Row
        try:
            rows = connection.execute(
                'SELECT node.id, '
                'node.parentId AS parent_id, '
                'node.position, '
                'node.type, '
                'node.title, '
                'node.description, '
                'node.priority, '
                'node.due_date, '
                'node.mode, '
                '(SELECT COUNT(*) FROM NodeMetaData AS child '
                'WHERE child.parentId = node.id) AS num_children '
                'FROM NodeMetaData AS node '
                'WHERE node.parentId = ? '
                'ORDER BY node.position',
                (parent_id,),
            ).fetchall()
        finally:
            connection.close()

        return [dict(row) for row in rows]
