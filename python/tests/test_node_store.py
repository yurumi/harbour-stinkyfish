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
        connection.execute('CREATE TABLE NodeDataTodo (refId INTEGER NOT NULL, status INTEGER)')
        connection.execute(
            'CREATE TABLE NodeDataCalc (refId INTEGER NOT NULL, operator TEXT, value TEXT)'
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


def test_node_reads_return_nested_type_payload_for_mixed_siblings(tmp_path):
    database_path = tmp_path / 'typed-nodes.sqlite'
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
        connection.execute('CREATE TABLE NodeDataTodo (refId INTEGER NOT NULL, status INTEGER)')
        connection.execute(
            'CREATE TABLE NodeDataCalc (refId INTEGER NOT NULL, operator TEXT, value TEXT)'
        )
        connection.executemany(
            'INSERT INTO NodeMetaData '
            '(id, parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
            [
                (11, 7, 3, 'TODO', 'Todo with data', '', 0, '', 1),
                (12, 7, 0, 'NOTE', 'Note', 'description', 2, '', 0),
                (13, 7, 1, 'CALC', 'Calc with data', '', 0, '', 0),
                (14, 7, 2, 'FUTURE_KIND', 'Unknown', '', 0, '', 0),
                (15, 7, 4, 'TODO', 'Todo without data', '', 0, '', 0),
                (16, 7, 5, 'CALC', 'Calc without data', '', 0, '', 0),
                (21, 12, 1, 'CALC', 'Calc child', '', 0, '', 0),
                (22, 12, 0, 'TODO', 'Todo child', '', 0, '', 0),
            ],
        )
        connection.execute('INSERT INTO NodeDataNote (refId) VALUES (12)')
        connection.execute('INSERT INTO NodeDataTodo (refId, status) VALUES (11, 3)')
        connection.execute(
            'INSERT INTO NodeDataCalc (refId, operator, value) VALUES (13, ?, ?)',
            ('+', '42'),
        )

    store = NodeStore(database_path)
    children = store.children_of(7)

    assert [
        (
            node['id'],
            node['type'],
            node['mode'],
            node['payload'],
            node['num_children'],
        )
        for node in children
    ] == [
        (12, 'NOTE', 0, {}, 2),
        (13, 'CALC', 0, {'operator': '+', 'value': '42'}, 0),
        (14, 'FUTURE_KIND', 0, {}, 0),
        (11, 'TODO', 1, {'status': 3, 'progress_mode': 1}, 0),
        (15, 'TODO', 0, {'progress_mode': 0}, 0),
        (16, 'CALC', 0, {}, 0),
    ]

    todo = store.node_by_id(11)
    assert (
        todo['id'],
        todo['parent_id'],
        todo['type'],
        todo['title'],
        todo['mode'],
        todo['num_children'],
        todo['payload'],
    ) == (
        11,
        7,
        'TODO',
        'Todo with data',
        1,
        0,
        {'status': 3, 'progress_mode': 1},
    )

    calc = store.node_by_id(13)
    assert (
        calc['id'],
        calc['parent_id'],
        calc['type'],
        calc['title'],
        calc['mode'],
        calc['num_children'],
        calc['payload'],
    ) == (13, 7, 'CALC', 'Calc with data', 0, 0, {'operator': '+', 'value': '42'})

    assert store.node_by_id(15)['payload'] == {'progress_mode': 0}
    assert store.node_by_id(16)['payload'] == {}


def test_node_by_id_returns_parent_metadata_and_child_count(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    parent_id = store.create_note(0, 'Parent note', 'Parent description')
    child_id = store.create_note(parent_id, 'Child note', 'Child description')

    parent = store.node_by_id(parent_id)

    assert (
        parent['id'],
        parent['parent_id'],
        parent['title'],
        parent['description'],
        parent['num_children'],
    ) == (parent_id, 0, 'Parent note', 'Parent description', 1)
    assert [
        (child['id'], child['parent_id'], child['title'])
        for child in store.children_of(parent_id)
    ] == [(child_id, parent_id, 'Child note')]


def test_todo_progress_mode_is_exposed_in_type_specific_payload(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    todo_id = store.create_todo(0, 'Automatic TODO', '', status=20, mode=1)

    todo = store.node_by_id(todo_id)

    assert todo['mode'] == 1
    assert todo['payload'] == {'status': 20, 'progress_mode': 1}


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
        connection.execute('CREATE TABLE NodeDataTodo (refId INTEGER NOT NULL, status INTEGER)')
        connection.execute(
            'CREATE TABLE NodeDataCalc (refId INTEGER NOT NULL, operator TEXT, value TEXT)'
        )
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


@pytest.mark.parametrize(('status', 'mode'), [(0, 0), (100, 0), (35, 1)])
def test_create_todo_appends_and_persists_typed_data(tmp_path, status, mode):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    note_id = store.create_note(0, 'Existing note', '')

    todo_id = store.create_todo(0, 'New TODO', 'Description', status=status, mode=mode)

    assert [
        (node['id'], node['position'], node['type'], node['title'], node['mode'], node['payload'])
        for node in store.children_of(0)
    ] == [
        (note_id, 0, 'NOTE', 'Existing note', 0, {}),
        (
            todo_id,
            1,
            'TODO',
            'New TODO',
            mode,
            {'status': status, 'progress_mode': mode},
        ),
    ]


@pytest.mark.parametrize('status', [-1, 101, 1.5, True])
def test_create_todo_rejects_invalid_status(tmp_path, status):
    store = NodeStore(tmp_path / 'nodes.sqlite')

    with pytest.raises(ValueError, match='TODO status'):
        store.create_todo(0, 'Invalid TODO', '', status=status)


@pytest.mark.parametrize('mode', [-1, 2, True, 1.0])
def test_create_todo_rejects_invalid_mode(tmp_path, mode):
    store = NodeStore(tmp_path / 'nodes.sqlite')

    with pytest.raises(ValueError, match='TODO mode'):
        store.create_todo(0, 'Invalid TODO', '', mode=mode)


def test_create_todo_rolls_back_metadata_when_typed_insert_fails(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TRIGGER reject_todo_data BEFORE INSERT ON NodeDataTodo '
            "BEGIN SELECT RAISE(ABORT, 'TODO data rejected'); END"
        )

    with pytest.raises(sqlite3.IntegrityError, match='TODO data rejected'):
        store.create_todo(0, 'Rejected TODO', '', status=50)

    assert store.children_of(0) == []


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
        connection.execute('CREATE TABLE NodeDataTodo (refId INTEGER NOT NULL, status INTEGER)')
        connection.execute(
            'CREATE TABLE NodeDataCalc (refId INTEGER NOT NULL, operator TEXT, value TEXT)'
        )
        connection.execute(
            'INSERT INTO NodeMetaData '
            '(id, parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (11, 7, 0, ?, ?, ?, 0, ?, 0)',
            ('NOTE', 'Existing', '', ''),
        )

    store = NodeStore(database_path)
    note_id = store.create_note(7, 'Original title', 'Original description')
    store.update_note(note_id, 'Updated title', 'Updated description', priority=3)
    children = store.children_of(7)

    assert [
        (node['id'], node['parent_id'], node['position'], node['title'], node['description'], node['priority'])
        for node in children
    ] == [
        (11, 7, 0, 'Existing', '', 0),
        (note_id, 7, 1, 'Updated title', 'Updated description', 3),
    ]


def test_delete_node_removes_note_descendants_and_keeps_siblings(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    deleted_note_id = store.create_note(0, 'Delete me', '')
    store.create_note(deleted_note_id, 'Delete my child', '')
    remaining_note_id = store.create_note(0, 'Keep me', '')

    store.delete_node(deleted_note_id)

    assert [
        (node['id'], node['title'])
        for node in store.children_of(0)
    ] == [(remaining_note_id, 'Keep me')]
    assert store.children_of(deleted_note_id) == []


def test_new_database_supports_creating_the_first_note(tmp_path):
    database_path = tmp_path / 'new-nodes.sqlite'
    store = NodeStore(database_path)

    note_id = store.create_note(0, 'First note', 'First description', priority=3)
    children = store.children_of(0)

    assert [
        (node['id'], node['position'], node['type'], node['title'], node['description'], node['priority'])
        for node in children
    ] == [
        (note_id, 0, 'NOTE', 'First note', 'First description', 3),
    ]


def test_existing_database_keeps_note_and_todo_data(tmp_path):
    database_path = tmp_path / 'existing-nodes.sqlite'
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
        connection.execute('CREATE TABLE NodeDataTodo (refId INTEGER NOT NULL, status INTEGER)')
        connection.execute(
            'CREATE TABLE NodeDataCalc (refId INTEGER NOT NULL, operator TEXT, value TEXT)'
        )
        connection.executemany(
            'INSERT INTO NodeMetaData '
            '(id, parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
            [
                (11, 7, 0, 'NOTE', 'Existing note', 'Keep me', 0, '', 0),
                (12, 7, 1, 'TODO', 'Existing todo', '', 0, '', 0),
            ],
        )
        connection.execute('INSERT INTO NodeDataNote (refId) VALUES (11)')
        connection.execute('INSERT INTO NodeDataTodo (refId, status) VALUES (12, 3)')

    store = NodeStore(database_path)
    children = store.children_of(7)
    with sqlite3.connect(database_path) as connection:
        note_data = connection.execute('SELECT refId FROM NodeDataNote').fetchall()
        todo_data = connection.execute('SELECT refId, status FROM NodeDataTodo').fetchall()

    assert [(node['id'], node['type'], node['title']) for node in children] == [
        (11, 'NOTE', 'Existing note'),
        (12, 'TODO', 'Existing todo'),
    ]
    assert note_data == [(11,)]
    assert todo_data == [(12, 3)]
