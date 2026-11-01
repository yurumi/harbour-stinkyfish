"""Read operations for the hierarchical node database."""

import sqlite3
from pathlib import Path


class NodeStore:
    def __init__(self, database_path):
        self.database_path = Path(database_path)
        if not self.database_path.is_file():
            self._initialize_database()

    def _initialize_database(self):
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(self.database_path))
        try:
            with connection:
                connection.execute(
                    'CREATE TABLE IF NOT EXISTS NodeMetaData ('
                    'id INTEGER PRIMARY KEY, '
                    'parentId INTEGER, '
                    'position INTEGER, '
                    'type TEXT, '
                    'title TEXT, '
                    'description TEXT, '
                    'priority INTEGER, '
                    'due_date DATETIME, '
                    'mode INTEGER)'
                )
                connection.execute(
                    'CREATE TABLE IF NOT EXISTS NodeDataNote ('
                    'refId INTEGER NOT NULL, '
                    'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
                )
                connection.execute(
                    'CREATE TABLE IF NOT EXISTS NodeDataTodo ('
                    'refId INTEGER NOT NULL, '
                    'status INTEGER, '
                    'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
                )
                connection.execute(
                    'CREATE TABLE IF NOT EXISTS NodeDataCalc ('
                    'refId INTEGER NOT NULL, '
                    'operator TEXT, '
                    'value TEXT, '
                    'FOREIGN KEY(refId) REFERENCES NodeMetaData(id) ON DELETE CASCADE)'
                )
        finally:
            connection.close()

    def children_of(self, parent_id):
        if not self.database_path.is_file():
            raise FileNotFoundError(f'Node database does not exist: {self.database_path}')

        connection_uri = f'{self.database_path.resolve().as_uri()}?mode=ro'
        connection = sqlite3.connect(connection_uri, uri=True)
        connection.row_factory = sqlite3.Row  # Return each query result as sqlite3.Row -> access columns by name or position.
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

    def node_by_id(self, node_id):
        if not self.database_path.is_file():
            raise FileNotFoundError(f'Node database does not exist: {self.database_path}')

        connection_uri = f'{self.database_path.resolve().as_uri()}?mode=ro'
        connection = sqlite3.connect(connection_uri, uri=True)
        connection.row_factory = sqlite3.Row
        try:
            row = connection.execute(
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
                'WHERE node.id = ?',
                (node_id,),
            ).fetchone()
        finally:
            connection.close()

        return dict(row) if row is not None else None

    def create_note(self, parent_id, title, description, priority=0):
        if not self.database_path.is_file():
            raise FileNotFoundError(f'Node database does not exist: {self.database_path}')

        connection = sqlite3.connect(str(self.database_path))
        try:
            with connection:
                position = connection.execute(
                    'SELECT COALESCE(MAX(position), -1) + 1 '
                    'FROM NodeMetaData WHERE parentId = ?',
                    (parent_id,),
                ).fetchone()[0]
                cursor = connection.execute(
                    'INSERT INTO NodeMetaData '
                    '(parentId, position, type, title, description, priority, due_date, mode) '
                    'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                    (parent_id, position, 'NOTE', title, description, priority, '', 0),
                )
                node_id = cursor.lastrowid
                connection.execute(
                    'INSERT INTO NodeDataNote (refId) VALUES (?)',
                    (node_id,),
                )
        finally:
            connection.close()

        return node_id

    def update_note(self, node_id, title, description, priority=None):
        if not self.database_path.is_file():
            raise FileNotFoundError(f'Node database does not exist: {self.database_path}')

        connection = sqlite3.connect(str(self.database_path))
        try:
            with connection:
                if priority is None:
                    cursor = connection.execute(
                        'UPDATE NodeMetaData SET title = ?, description = ? '
                        'WHERE id = ? AND type = ?',
                        (title, description, node_id, 'NOTE'),
                    )
                else:
                    cursor = connection.execute(
                        'UPDATE NodeMetaData SET title = ?, description = ?, priority = ? '
                        'WHERE id = ? AND type = ?',
                        (title, description, priority, node_id, 'NOTE'),
                    )
                if cursor.rowcount != 1:
                    raise ValueError(f'NOTE node does not exist: {node_id}')
        finally:
            connection.close()

    def delete_node(self, node_id):
        if not self.database_path.is_file():
            raise FileNotFoundError(f'Node database does not exist: {self.database_path}')

        connection = sqlite3.connect(str(self.database_path))
        try:
            with connection:
                rows = connection.execute(
                    'WITH RECURSIVE descendants(id) AS ('
                    'SELECT id FROM NodeMetaData WHERE id = ? '
                    'UNION ALL '
                    'SELECT child.id FROM NodeMetaData AS child '
                    'JOIN descendants ON child.parentId = descendants.id'
                    ') '
                    'SELECT id FROM descendants',
                    (node_id,),
                ).fetchall()
                node_ids = [row[0] for row in rows]
                if not node_ids:
                    return

                placeholders = ', '.join('?' for _ in node_ids)
                for table in ('NodeDataNote', 'NodeDataTodo', 'NodeDataCalc'):
                    connection.execute(
                        f'DELETE FROM {table} WHERE refId IN ({placeholders})',
                        node_ids,
                    )
                connection.execute(
                    f'DELETE FROM NodeMetaData WHERE id IN ({placeholders})',
                    node_ids,
                )
        finally:
            connection.close()
