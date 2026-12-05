"""Read operations for the hierarchical node database."""

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Tuple

from harbour_stinkyfish.database import (
    initialize_database,
    open_database,
)
from harbour_stinkyfish.node_search import NodeSearch, NodeSearchCriteria
from harbour_stinkyfish.node_record_reader import NodeRecordReader
from harbour_stinkyfish.node_types.registry import NODE_TYPE_DEFINITIONS


_MOVE_DIRECTIONS = {'up', 'down', 'top', 'bottom'}


def _calculate_siblings_order(
    all_sibling_ids: List[int],
    selected_sibling_ids: set[int],
    direction: str,
) -> List[int]:
    selected = [node_id for node_id in all_sibling_ids if node_id in selected_sibling_ids]
    unselected = [node_id for node_id in all_sibling_ids if node_id not in selected_sibling_ids]
    if direction == 'top':
        return selected + unselected
    if direction == 'bottom':
        return unselected + selected

    stepped_ids = all_sibling_ids.copy()
    indexes = range(len(stepped_ids) - 1, -1, -1) if direction == 'down' else range(len(stepped_ids))
    step = 1 if direction == 'down' else -1
    for index in indexes:
        node_id = stepped_ids[index]
        neighbor_index = index + step
        if node_id not in selected_sibling_ids or not 0 <= neighbor_index < len(stepped_ids):
            continue
        if stepped_ids[neighbor_index] not in selected_sibling_ids:
            stepped_ids[index], stepped_ids[neighbor_index] = (
                stepped_ids[neighbor_index],
                stepped_ids[index],
            )

    if stepped_ids == all_sibling_ids:
        return all_sibling_ids
    stepped_selected = [node_id for node_id in stepped_ids if node_id in selected_sibling_ids]
    selected_indexes = [
        index for index, node_id in enumerate(stepped_ids) if node_id in selected_sibling_ids
    ]
    furthest_index = max(selected_indexes) if direction == 'down' else min(selected_indexes)
    compact_index = furthest_index + (direction == 'down')
    unselected_before = sum(
        node_id not in selected_sibling_ids for node_id in stepped_ids[:compact_index]
    )
    unselected[unselected_before:unselected_before] = stepped_selected
    return unselected


class NodeStore:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        initialize_database(self.database_path)
        self._search = NodeSearch(self.database_path)

    def children_of(self, parent_id: int) -> List[Dict[str, Any]]:
        return self._read_node_records(
            'WHERE node.parentId = ? ORDER BY node.position',
            (parent_id,),
        )

    def node_by_id(self, node_id: int) -> Dict[str, Any] | None:
        records: List[Dict[str, Any]] = self._read_node_records(
            'WHERE node.id = ?',
            (node_id,),
        )
        return records[0] if records else None

    def search_nodes(self, criteria: NodeSearchCriteria) -> Dict[str, Any]:
        """Return matching nodes, paths, and type options for one search page."""
        return self._search.search(criteria)

    def delete_nodes(self, node_ids: int | List[int]) -> None:
        """Delete selected subtrees atomically after normalizing overlapping roots."""
        selected_ids = [node_ids] if type(node_ids) is int else node_ids
        if not isinstance(selected_ids, list):
            raise ValueError('Node IDs must be an integer or a non-empty list of integers')
        self._validate_node_ids(selected_ids)

        connection: sqlite3.Connection = open_database(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                connection.execute('BEGIN IMMEDIATE')
                placeholders = ', '.join('?' for _ in selected_ids)
                selected_nodes = connection.execute(
                    'SELECT id, parentId FROM NodeMetaData '
                    f'WHERE id IN ({placeholders})',
                    selected_ids,
                ).fetchall()
                if not selected_nodes and type(node_ids) is int:
                    return
                if len(selected_nodes) != len(selected_ids):
                    raise ValueError('All selected nodes must exist')

                normalized_root_ids = self._normalize_selected_roots(
                    connection,
                    selected_ids,
                )
                rows: List[sqlite3.Row] = connection.execute(
                    'WITH RECURSIVE descendants(id) AS ('
                    'SELECT id FROM NodeMetaData '
                    f'WHERE id IN ({", ".join("?" for _ in normalized_root_ids)}) '
                    'UNION ALL '
                    'SELECT child.id FROM NodeMetaData AS child '
                    'JOIN descendants ON child.parentId = descendants.id'
                    ') '
                    'SELECT id FROM descendants',
                    normalized_root_ids,
                ).fetchall()
                subtree_ids: List[int] = [row[0] for row in rows]

                placeholders = ', '.join('?' for _ in subtree_ids)
                for definition in NODE_TYPE_DEFINITIONS:
                    table = definition.typed_data_table
                    if table is None:
                        continue
                    connection.execute(
                        f'DELETE FROM {table} WHERE refId IN ({placeholders})',
                        subtree_ids,
                    )
                connection.execute(
                    f'DELETE FROM NodeMetaData WHERE id IN ({placeholders})',
                    subtree_ids,
                )
        finally:
            connection.close()

    def move_nodes_in_direction(self, node_ids: List[int], direction: str) -> bool:
        """Move direct siblings together; return False when their order cannot change."""
        if direction not in _MOVE_DIRECTIONS:
            raise ValueError(f'Invalid sibling move direction: {direction}')
        self._validate_node_ids(node_ids)

        connection = open_database(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                connection.execute('BEGIN IMMEDIATE')
                selected_siblings = self._get_selected_nodes(connection, node_ids)
                all_siblings = self._get_children(
                    connection,
                    selected_siblings[0]['parentId'],
                )
                current_ids = [row['id'] for row in all_siblings]
                moved_ids = _calculate_siblings_order(current_ids, set(node_ids), direction)
                if moved_ids == current_ids:
                    return False

                self._write_sibling_order(connection, all_siblings, moved_ids)
            return True
        finally:
            connection.close()

    def move_node_after(self, node_id: int, sibling_id: int) -> bool:
        """Place a node immediately after one of its siblings."""
        self._validate_node_ids([node_id, sibling_id])
        connection = open_database(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                connection.execute('BEGIN IMMEDIATE')
                nodes = self._get_selected_nodes(connection, [node_id, sibling_id])
                siblings = self._get_children(connection, nodes[0]['parentId'])
                ordered_ids = [row['id'] for row in siblings]
                ordered_ids.remove(node_id)
                insert_index = ordered_ids.index(sibling_id) + 1
                ordered_ids.insert(insert_index, node_id)
                if ordered_ids == [row['id'] for row in siblings]:
                    return False

                self._write_sibling_order(connection, siblings, ordered_ids)
            return True
        finally:
            connection.close()

    def transfer_nodes_to_parent(
        self,
        node_ids: List[int],
        destination_parent_id: int,
    ) -> None:
        """Move selected subtrees atomically, normalizing overlapping roots."""
        self._validate_node_ids(node_ids)
        if type(destination_parent_id) is not int:
            raise ValueError('Destination parent ID must be an integer')

        connection = open_database(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                connection.execute('BEGIN IMMEDIATE')
                selected_nodes = self._get_existing_nodes(connection, node_ids)
                normalized_root_ids = self._normalize_selected_roots(connection, node_ids)
                self._validate_destination_is_outside_subtrees(
                    connection,
                    normalized_root_ids,
                    destination_parent_id,
                )

                normalized_root_id_set = set(normalized_root_ids)
                normalized_source_parent_ids = {
                    row['parentId']
                    for row in selected_nodes
                    if row['id'] in normalized_root_id_set
                }
                if len(normalized_source_parent_ids) == 1:
                    source_parent_id = next(iter(normalized_source_parent_ids))
                    if source_parent_id == destination_parent_id:
                        self._append_selected_siblings(
                            connection,
                            source_parent_id,
                            normalized_root_ids,
                        )
                    else:
                        self._move_nodes_to_new_parent(
                            connection,
                            source_parent_id,
                            destination_parent_id,
                            normalized_root_ids,
                        )
                    return

                self._move_roots_from_multiple_parents(
                    connection,
                    destination_parent_id,
                    normalized_root_ids,
                    selected_nodes,
                )
        finally:
            connection.close()

    def clone_nodes_to_parent(
        self,
        node_ids: List[int],
        destination_parent_id: int,
    ) -> List[int]:
        """Clone selected subtrees atomically and return their new root IDs."""
        self._validate_node_ids(node_ids)
        if type(destination_parent_id) is not int:
            raise ValueError('Destination parent ID must be an integer')

        connection = open_database(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                connection.execute('BEGIN IMMEDIATE')
                self._get_existing_nodes(connection, node_ids)
                if destination_parent_id != 0 and connection.execute(
                    'SELECT 1 FROM NodeMetaData WHERE id = ?',
                    (destination_parent_id,),
                ).fetchone() is None:
                    raise ValueError('Destination parent does not exist')

                root_ids = self._normalize_selected_roots(connection, node_ids)
                self._validate_destination_is_outside_subtrees(
                    connection,
                    root_ids,
                    destination_parent_id,
                )
                next_position = len(self._get_children(connection, destination_parent_id))
                cloned_root_ids = []
                for index, root_id in enumerate(root_ids):
                    cloned_root_ids.append(
                        self._clone_subtree(
                            connection,
                            root_id,
                            destination_parent_id,
                            next_position + index,
                        )
                    )
                return cloned_root_ids
        finally:
            connection.close()

    @staticmethod
    def _clone_subtree(
        connection: sqlite3.Connection,
        root_id: int,
        destination_parent_id: int,
        destination_position: int,
    ) -> int:
        pending = [(root_id, destination_parent_id, destination_position)]
        cloned_root_id = None
        while pending:
            source_id, parent_id, position = pending.pop()
            source = connection.execute(
                'SELECT type, title, description, priority, due_date, mode '
                'FROM NodeMetaData WHERE id = ?',
                (source_id,),
            ).fetchone()
            if source is None:
                raise ValueError(f'Node does not exist: {source_id}')

            cursor = connection.execute(
                'INSERT INTO NodeMetaData '
                '(parentId, position, type, title, description, priority, due_date, mode) '
                'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                (
                    parent_id,
                    position,
                    source['type'],
                    source['title'],
                    source['description'],
                    source['priority'],
                    source['due_date'],
                    source['mode'],
                ),
            )
            cloned_id = cursor.lastrowid
            if cloned_id is None:
                raise RuntimeError('SQLite did not return the cloned node ID')
            if source_id == root_id:
                cloned_root_id = cloned_id

            NodeStore._clone_typed_data(connection, source['type'], source_id, cloned_id)
            children = connection.execute(
                'SELECT id FROM NodeMetaData WHERE parentId = ? '
                'ORDER BY position, id',
                (source_id,),
            ).fetchall()
            for child_position in range(len(children) - 1, -1, -1):
                pending.append(
                    (children[child_position]['id'], cloned_id, child_position)
                )

        if cloned_root_id is None:
            raise RuntimeError(f'Could not clone root node: {root_id}')
        return cloned_root_id

    @staticmethod
    def _clone_typed_data(
        connection: sqlite3.Connection,
        node_type: str | None,
        source_id: int,
        cloned_id: int,
    ) -> None:
        definition = next(
            (
                item
                for item in NODE_TYPE_DEFINITIONS
                if item.type_id == node_type
            ),
            None,
        )
        if definition is None or definition.typed_data_table is None:
            return

        table = definition.typed_data_table
        columns = connection.execute(
            f'PRAGMA table_info("{table}")'
        ).fetchall()
        data_columns = [row['name'] for row in columns if row['name'] != 'refId']
        quoted_table = '"' + table.replace('"', '""') + '"'
        quoted_columns = [
            '"' + column.replace('"', '""') + '"'
            for column in data_columns
        ]
        connection.execute(
            f'INSERT INTO {quoted_table} '
            f'("refId"{", " + ", ".join(quoted_columns) if quoted_columns else ""}) '
            f'SELECT ?{", " + ", ".join(quoted_columns) if quoted_columns else ""} '
            f'FROM {quoted_table} WHERE "refId" = ?',
            (cloned_id, source_id),
        )

    def _read_node_records(
        self,
        where_clause: str,
        parameters: Tuple[int, ...],
    ) -> List[Dict[str, Any]]:
        connection: sqlite3.Connection = open_database(
            self.database_path,
            read_only=True,
        )
        try:
            rows: List[sqlite3.Row] = connection.execute(
                NodeRecordReader.build_query() + where_clause,
                parameters,
            ).fetchall()
            return [
                NodeRecordReader.from_row(connection, row).to_dict()
                for row in rows
            ]
        finally:
            connection.close()

    @staticmethod
    def _get_children(
        connection: sqlite3.Connection,
        parent_id: int | None,
    ) -> List[sqlite3.Row]:
        return connection.execute(
            'SELECT id, parentId, position FROM NodeMetaData '
            'WHERE parentId IS ? ORDER BY position, id',
            (parent_id,),
        ).fetchall()

    @staticmethod
    def _write_sibling_order(
        connection: sqlite3.Connection,
        siblings: List[sqlite3.Row],
        ordered_ids: List[int],
    ) -> None:
        if not siblings or not ordered_ids:
            return
        positions = [row['position'] for row in siblings]
        offset = max(positions) - min(positions) + len(siblings) + 1
        connection.execute(
            'UPDATE NodeMetaData SET position = position + ? WHERE parentId IS ?',
            (offset, siblings[0]['parentId']),
        )
        for position, node_id in enumerate(ordered_ids):
            connection.execute(
                'UPDATE NodeMetaData SET position = ? WHERE id = ?',
                (position, node_id),
            )

    @staticmethod
    def _validate_node_ids(node_ids: List[int]) -> None:
        if not node_ids or any(type(node_id) is not int for node_id in node_ids):
            raise ValueError('Node IDs must be a non-empty list of integers')
        if len(set(node_ids)) != len(node_ids):
            raise ValueError('Node IDs must be unique')

    @staticmethod
    def _validate_destination_is_outside_subtrees(
        connection: sqlite3.Connection,
        node_ids: List[int],
        destination_parent_id: int,
    ) -> None:
        if destination_parent_id != 0 and connection.execute(
            'SELECT 1 FROM NodeMetaData WHERE id = ?',
            (destination_parent_id,),
        ).fetchone() is None:
            raise ValueError('Destination parent does not exist')

        placeholders = ', '.join('?' for _ in node_ids)
        cycle = connection.execute(
            'WITH RECURSIVE descendants(id) AS ('
            f'SELECT id FROM NodeMetaData WHERE id IN ({placeholders}) '
            'UNION ALL '
            'SELECT child.id FROM NodeMetaData AS child '
            'JOIN descendants ON child.parentId = descendants.id'
            ') '
            'SELECT 1 FROM descendants WHERE id = ?',
            (*node_ids, destination_parent_id),
        ).fetchone()
        if cycle is not None:
            raise ValueError('Destination cannot be a selected node or its descendant')

    @staticmethod
    def _get_selected_nodes(
        connection: sqlite3.Connection,
        node_ids: List[int],
    ) -> List[sqlite3.Row]:
        rows = NodeStore._get_existing_nodes(connection, node_ids)
        if len({row['parentId'] for row in rows}) != 1:
            raise ValueError('All selected nodes must share the same parent')
        return rows

    @staticmethod
    def _get_existing_nodes(
        connection: sqlite3.Connection,
        node_ids: List[int],
    ) -> List[sqlite3.Row]:
        placeholders = ', '.join('?' for _ in node_ids)
        rows = connection.execute(
            f'SELECT id, parentId FROM NodeMetaData WHERE id IN ({placeholders})',
            node_ids,
        ).fetchall()
        if len(rows) != len(node_ids):
            raise ValueError('All selected nodes must exist')
        return rows

    @staticmethod
    def _normalize_selected_roots(
        connection: sqlite3.Connection,
        node_ids: List[int],
    ) -> List[int]:
        placeholders = ', '.join('?' for _ in node_ids)
        ancestors = connection.execute(
            'WITH RECURSIVE ancestors(node_id, ancestor_id) AS ('
            'SELECT id, parentId FROM NodeMetaData '
            f'WHERE id IN ({placeholders}) '
            'UNION ALL '
            'SELECT ancestors.node_id, parent.parentId FROM ancestors '
            'JOIN NodeMetaData AS parent ON parent.id = ancestors.ancestor_id '
            'WHERE ancestors.ancestor_id IS NOT NULL'
            ') '
            'SELECT node_id, ancestor_id FROM ancestors',
            node_ids,
        ).fetchall()
        selected_ids = set(node_ids)
        covered_ids = {
            row['node_id'] for row in ancestors if row['ancestor_id'] in selected_ids
        }
        return [node_id for node_id in node_ids if node_id not in covered_ids]

    @staticmethod
    def _append_selected_siblings(
        connection: sqlite3.Connection,
        parent_id: int | None,
        node_ids: List[int],
    ) -> None:
        siblings = NodeStore._get_children(connection, parent_id)
        selected_ids = set(node_ids)
        remaining_ids = [row['id'] for row in siblings if row['id'] not in selected_ids]
        selected_in_order = [row['id'] for row in siblings if row['id'] in selected_ids]
        NodeStore._write_sibling_order(
            connection,
            siblings,
            remaining_ids + selected_in_order,
        )

    @staticmethod
    def _move_nodes_to_new_parent(
        connection: sqlite3.Connection,
        source_parent_id: int | None,
        destination_parent_id: int,
        node_ids: List[int],
    ) -> None:
        source_siblings = NodeStore._get_children(connection, source_parent_id)
        destination_siblings = NodeStore._get_children(connection, destination_parent_id)
        selected_ids = set(node_ids)
        moved_ids = [row['id'] for row in source_siblings if row['id'] in selected_ids]
        remaining_source_ids = [row['id'] for row in source_siblings if row['id'] not in selected_ids]

        NodeStore._write_sibling_order(connection, source_siblings, remaining_source_ids)
        connection.executemany(
            'UPDATE NodeMetaData SET parentId = ?, position = ? WHERE id = ?',
            (
                (destination_parent_id, len(destination_siblings) + index, node_id)
                for index, node_id in enumerate(moved_ids)
            ),
        )
        destination_ids = [row['id'] for row in destination_siblings] + moved_ids
        all_destination_siblings = NodeStore._get_children(
            connection,
            destination_parent_id,
        )
        NodeStore._write_sibling_order(
            connection,
            all_destination_siblings,
            destination_ids,
        )

    @staticmethod
    def _move_roots_from_multiple_parents(
        connection: sqlite3.Connection,
        destination_parent_id: int,
        root_ids: List[int],
        selected_nodes: List[sqlite3.Row],
    ) -> None:
        roots_by_parent: Dict[int | None, set[int]] = {}
        root_id_set = set(root_ids)
        for row in selected_nodes:
            if row['id'] in root_id_set:
                roots_by_parent.setdefault(row['parentId'], set()).add(row['id'])

        for parent_id, moved_ids in roots_by_parent.items():
            siblings = NodeStore._get_children(connection, parent_id)
            remaining_ids = [row['id'] for row in siblings if row['id'] not in moved_ids]
            NodeStore._write_sibling_order(connection, siblings, remaining_ids)

        connection.executemany(
            'UPDATE NodeMetaData SET parentId = ? WHERE id = ?',
            ((destination_parent_id, node_id) for node_id in root_ids),
        )
        destination_siblings = NodeStore._get_children(connection, destination_parent_id)
        destination_ids = [row['id'] for row in destination_siblings if row['id'] not in root_ids]
        destination_ids.extend(root_ids)
        NodeStore._write_sibling_order(
            connection,
            destination_siblings,
            destination_ids,
        )
