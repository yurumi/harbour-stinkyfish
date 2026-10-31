import sqlite3

import pytest

from harbour_stinkyfish.node_store import NodeStore


def test_children_of_returns_all_child_types_in_position_order(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TABLE NodeMetaData ('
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
        connection.executemany(
            'INSERT INTO NodeMetaData '
            '(id, parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
            [
                (11, 7, 1, 'TODO', 'Second', '', 0, '', 0),
                (12, 7, 0, 'NOTE', 'First', 'first description', 2, '', 0),
                (13, 12, 0, 'NOTE', 'Grandchild', '', 0, '', 0),
                (14, 8, 0, 'NOTE', 'Other parent', '', 0, '', 0),
            ],
        )

    children = NodeStore(database_path).children_of(7)

    assert [
        (node['id'], node['parent_id'], node['position'], node['type'], node['title'], node['num_children'])
        for node in children
    ] == [
        (12, 7, 0, 'NOTE', 'First', 1),
        (11, 7, 1, 'TODO', 'Second', 0),
    ]


def test_create_note_appends_and_is_retrievable(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TABLE NodeMetaData ('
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
        connection.execute('CREATE TABLE NodeDataNote (refId INTEGER NOT NULL)')
        connection.execute(
            'INSERT INTO NodeMetaData '
            '(id, parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (11, 7, 0, ?, ?, ?, 0, ?, 0)',
            ('TODO', 'Existing', '', ''),
        )

    store = NodeStore(database_path)
    note_id = store.create_note(7, 'New note', 'Note description')
    children = store.children_of(7)

    assert [
        (node['id'], node['position'], node['type'], node['title'], node['description'])
        for node in children
    ] == [
        (11, 0, 'TODO', 'Existing', ''),
        (note_id, 1, 'NOTE', 'New note', 'Note description'),
    ]


def test_update_note_changes_content_without_moving_it(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TABLE NodeMetaData ('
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
        connection.execute('CREATE TABLE NodeDataNote (refId INTEGER NOT NULL)')
        connection.execute(
            'INSERT INTO NodeMetaData '
            '(id, parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (11, 7, 0, ?, ?, ?, 0, ?, 0)',
            ('NOTE', 'Existing', '', ''),
        )

    store = NodeStore(database_path)
    note_id = store.create_note(7, 'Original title', 'Original description')
    store.update_note(note_id, 'Updated title', 'Updated description')
    children = store.children_of(7)

    assert [
        (node['id'], node['parent_id'], node['position'], node['title'], node['description'])
        for node in children
    ] == [
        (11, 7, 0, 'Existing', ''),
        (note_id, 7, 1, 'Updated title', 'Updated description'),
    ]
