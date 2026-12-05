import sqlite3

import pytest

import harbour_stinkyfish.node_types.registry as node_type_registry
from harbour_stinkyfish.database import initialize_database
from harbour_stinkyfish.node_store import NodeStore
from harbour_stinkyfish.node_types.registry import (
    NODE_TYPE_DEFINITIONS,
    NodeTypeDefinition,
    definition_for_type,
)
from harbour_stinkyfish.node_types.check.store import CheckStore
from harbour_stinkyfish.node_types.calc.store import CalcStore
from harbour_stinkyfish.node_types.note.store import NoteStore
from harbour_stinkyfish.node_types.todo.store import TodoStore
from harbour_stinkyfish.settings_store import SettingsStore


def test_registered_types_declare_typed_payload_specs():
    expected_specs = {
        'NOTE': None,
        'TODO': ('NodeDataTodo', ('status',)),
        'CALC': ('NodeDataCalc', ('operator', 'value')),
        'CHECK': ('NodeDataCheck', ('is_checked', 'completion_action')),
    }

    for type_id, expected_spec in expected_specs.items():
        definition = definition_for_type(type_id)
        payload_spec = definition.payload_spec
        actual_spec = (
            None
            if payload_spec is None
            else (payload_spec.table, payload_spec.fields)
        )
        assert actual_spec == expected_spec
        if payload_spec is not None:
            assert definition.typed_data_table == payload_spec.table


def test_database_initialization_skips_types_without_schema(tmp_path, monkeypatch):
    monkeypatch.setattr(
        node_type_registry,
        'NODE_TYPE_DEFINITIONS',
        (
            NodeTypeDefinition(
                type_id='FUTURE',
                store_type=object,
                schema_initializer=None,
                payload_spec=None,
            ),
        ),
    )
    database_path = tmp_path / 'no-type-schema.sqlite'

    initialize_database(database_path)

    with sqlite3.connect(database_path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

    assert tables == {'NodeMetaData'}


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
        (
            13,
            'CALC',
            0,
            {
                'operator': '+',
                'value': '42',
                'result_state': 'valid',
                'result': '42',
            },
            0,
        ),
        (14, 'FUTURE_KIND', 0, {}, 0),
        (11, 'TODO', 1, {'status': 3, 'progress_mode': 1, 'progress': 0}, 0),
        (15, 'TODO', 0, {'progress_mode': 0}, 0),
        (16, 'CALC', 0, {'result_state': 'invalid'}, 0),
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
        {'status': 3, 'progress_mode': 1, 'progress': 0},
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
    ) == (
        13,
        7,
        'CALC',
        'Calc with data',
        0,
        0,
        {
            'operator': '+',
            'value': '42',
            'result_state': 'valid',
            'result': '42',
        },
    )

    assert store.node_by_id(15)['payload'] == {'progress_mode': 0}
    assert store.node_by_id(16)['payload'] == {'result_state': 'invalid'}


def test_node_by_id_returns_parent_metadata_and_child_count(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    note_store = NoteStore(store.database_path)
    parent_id = note_store.create(0, 'Parent note', 'Parent description')
    child_id = note_store.create(parent_id, 'Child note', 'Child description')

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
    todo_id = TodoStore(store.database_path).create(
        0, 'Automatic TODO', '', status=20, mode=1
    )

    todo = store.node_by_id(todo_id)

    assert todo['mode'] == 1
    assert todo['payload'] == {'status': 20, 'progress_mode': 1, 'progress': 0}


def test_automatic_todo_aggregates_todo_children_and_ignores_other_types(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    note_store = NoteStore(store.database_path)
    todo_store = TodoStore(store.database_path)

    parent_todo_id = todo_store.create(0, 'Parent TODO', '', status=15, mode=1)
    todo_store.create(parent_todo_id, 'Manual child 1', '', status=25, mode=0)
    note_store.create(parent_todo_id, 'Ignored NOTE child', '')
    nested_auto_id = todo_store.create(parent_todo_id, 'Nested auto child', '', status=10, mode=1)
    todo_store.create(nested_auto_id, 'Grandchild 1', '', status=50, mode=0)
    todo_store.create(nested_auto_id, 'Grandchild 2', '', status=100, mode=0)

    parent_todo = store.node_by_id(parent_todo_id)
    root_children = store.children_of(0)

    assert parent_todo['payload'] == {
        'status': 15,
        'progress_mode': 1,
        'progress': 50,
    }
    assert root_children[0]['payload'] == {
        'status': 15,
        'progress_mode': 1,
        'progress': 50,
    }


def test_calc_store_rolls_back_create_when_typed_insert_fails(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    calc_store = CalcStore(database_path)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TRIGGER reject_calc_data BEFORE INSERT ON NodeDataCalc '
            "BEGIN SELECT RAISE(ABORT, 'CALC data rejected'); END"
        )

    with pytest.raises(sqlite3.IntegrityError, match='CALC data rejected'):
        calc_store.create(0, 'Rejected CALC', '', '+', '3', mode=0)

    assert store.children_of(0) == []


def test_calc_store_rolls_back_update_when_typed_update_fails(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    calc_store = CalcStore(database_path)
    calc_id = calc_store.create(0, 'Original CALC', 'Original', '+', '3', mode=0)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TRIGGER reject_calc_update BEFORE UPDATE ON NodeDataCalc '
            "BEGIN SELECT RAISE(ABORT, 'CALC update rejected'); END"
        )

    with pytest.raises(sqlite3.IntegrityError, match='CALC update rejected'):
        calc_store.update(calc_id, 'Updated CALC', 'Updated', '*', '4', mode=0)

    calc = store.node_by_id(calc_id)
    assert (calc['title'], calc['description'], calc['payload']) == (
        'Original CALC',
        'Original',
        {
            'operator': '+',
            'value': '3',
            'result_state': 'valid',
            'result': '3',
        },
    )


def test_calc_store_rejects_unknown_operator_without_writing(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    calc_store = CalcStore(database_path)

    with pytest.raises(ValueError, match='CALC operator'):
        calc_store.create(0, 'Invalid CALC', '', '=', '3', mode=0)

    assert store.children_of(0) == []


def test_value_calc_read_exposes_rounded_display_result(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    calc_id = CalcStore(store.database_path).create(
        0, 'Value CALC', '', '+', '12.50000004', mode=0
    )

    calc = store.node_by_id(calc_id)

    assert calc['payload'] == {
        'operator': '+',
        'value': '12.50000004',
        'result_state': 'valid',
        'result': '12.5',
    }


def test_evaluated_calc_folds_ordered_calc_children_from_zero(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    calc_store = CalcStore(store.database_path)
    root_id = calc_store.create(0, 'Evaluated CALC', '', '+', '', mode=1)
    calc_store.create(root_id, 'Add', '', '+', '10', mode=0)
    NoteStore(store.database_path).create(root_id, 'Ignored NOTE', '')
    calc_store.create(root_id, 'Multiply', '', '*', '2', mode=0)
    calc_store.create(root_id, 'Subtract', '', '-', '3', mode=0)

    result = store.node_by_id(root_id)['payload']

    assert result == {
        'operator': '+',
        'value': '',
        'result_state': 'valid',
        'result': '17',
    }


def test_invalid_calc_result_propagates_from_division_by_zero(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    calc_store = CalcStore(store.database_path)
    parent_id = calc_store.create(0, 'Parent', '', '+', '', mode=1)
    calc_store.create(parent_id, 'Zero denominator', '', '+', '0', mode=0)
    calc_store.create(parent_id, 'Divide by zero', '', '/', '0', mode=0)

    assert store.node_by_id(parent_id)['payload'] == {
        'operator': '+',
        'value': '',
        'result_state': 'invalid',
    }


def test_evaluated_child_contributes_its_computed_result_to_parent(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    calc_store = CalcStore(store.database_path)
    parent_id = calc_store.create(0, 'Parent', '', '+', '', mode=1)
    calc_store.create(parent_id, 'Initial addend', '', '+', '5', mode=0)
    child_id = calc_store.create(parent_id, 'Evaluated child', '', '*', '', mode=1)
    calc_store.create(child_id, 'Child addend', '', '+', '4', mode=0)
    calc_store.create(child_id, 'Child addend', '', '+', '3', mode=0)

    assert store.node_by_id(child_id)['payload']['result'] == '7'
    assert store.node_by_id(parent_id)['payload']['result'] == '35'


def test_calc_mode_is_persisted_and_controls_value_vs_evaluated_result(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    calc_store = CalcStore(store.database_path)
    value_id = calc_store.create(0, 'Value', '', '+', '9', mode=0)
    evaluated_id = calc_store.create(0, 'Evaluated', '', '+', '', mode=1)

    assert store.node_by_id(value_id)['mode'] == 0
    assert store.node_by_id(value_id)['payload']['result'] == '9'
    assert store.node_by_id(evaluated_id)['mode'] == 1
    assert store.node_by_id(evaluated_id)['payload']['result'] == '0'


def test_evaluated_calc_update_persists_mode_without_moving_node(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    calc_store = CalcStore(store.database_path)
    calc_store.create(0, 'Sibling', '', '+', '2', mode=0)
    calc_id = calc_store.create(0, 'Before', '', '+', '5', mode=0)

    calc_store.update(calc_id, 'After', '', '/', '', mode=1)

    calc = store.node_by_id(calc_id)
    assert (calc['position'], calc['mode'], calc['payload']['result']) == (1, 1, '0')


def test_invalid_numeric_value_produces_invalid_calc_result(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    calc_id = CalcStore(store.database_path).create(
        0, 'Invalid value CALC', '', '+', 'not a number', mode=0
    )

    assert store.node_by_id(calc_id)['payload'] == {
        'operator': '+',
        'value': 'not a number',
        'result_state': 'invalid',
    }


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
    note_id = NoteStore(database_path).create(7, 'New note', 'Note description')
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
    note_store = NoteStore(store.database_path)
    todo_store = TodoStore(store.database_path)
    note_id = note_store.create(0, 'Existing note', '')

    todo_id = todo_store.create(0, 'New TODO', 'Description', status=status, mode=mode)
    expected_payload = {'status': status, 'progress_mode': mode}
    if mode == 1:
        expected_payload['progress'] = 0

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
            expected_payload,
        ),
    ]


@pytest.mark.parametrize('status', [-1, 101, 1.5, True])
def test_create_todo_rejects_invalid_status(tmp_path, status):
    database_path = tmp_path / 'nodes.sqlite'
    NodeStore(database_path)
    todo_store = TodoStore(database_path)

    with pytest.raises(ValueError, match='TODO status'):
        todo_store.create(0, 'Invalid TODO', '', status=status)


@pytest.mark.parametrize('mode', [-1, 2, True, 1.0])
def test_create_todo_rejects_invalid_mode(tmp_path, mode):
    database_path = tmp_path / 'nodes.sqlite'
    NodeStore(database_path)
    todo_store = TodoStore(database_path)

    with pytest.raises(ValueError, match='TODO mode'):
        todo_store.create(0, 'Invalid TODO', '', mode=mode)


def test_create_todo_rolls_back_metadata_when_typed_insert_fails(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    todo_store = TodoStore(database_path)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TRIGGER reject_todo_data BEFORE INSERT ON NodeDataTodo '
            "BEGIN SELECT RAISE(ABORT, 'TODO data rejected'); END"
        )

    with pytest.raises(sqlite3.IntegrityError, match='TODO data rejected'):
        todo_store.create(0, 'Rejected TODO', '', status=50)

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
    note_store = NoteStore(store.database_path)
    note_id = note_store.create(7, 'Original title', 'Original description')
    note_store.update(note_id, 'Updated title', 'Updated description', priority=3)
    children = store.children_of(7)

    assert [
        (node['id'], node['parent_id'], node['position'], node['title'], node['description'], node['priority'])
        for node in children
    ] == [
        (11, 7, 0, 'Existing', '', 0),
        (note_id, 7, 1, 'Updated title', 'Updated description', 3),
    ]


def test_update_todo_changes_fields_without_moving_or_resetting_data(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    todo_store = TodoStore(store.database_path)
    first_todo_id = todo_store.create(7, 'First TODO', '', status=10, mode=0)
    todo_id = todo_store.create(7, 'Original TODO', 'Original description', status=35, mode=1)

    todo_store.update(todo_id, 'Updated TODO', 'Updated description')

    assert [
        (todo['id'], todo['position'], todo['title'], todo['description'], todo['mode'], todo['payload'])
        for todo in store.children_of(7)
    ] == [
        (first_todo_id, 0, 'First TODO', '', 0, {'status': 10, 'progress_mode': 0}),
        (
            todo_id,
            1,
            'Updated TODO',
            'Updated description',
            1,
            {'status': 35, 'progress_mode': 1, 'progress': 0},
        ),
    ]


def test_update_todo_persists_status_and_progress_mode(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    todo_store = TodoStore(store.database_path)
    todo_id = todo_store.create(0, 'TODO', '', status=15, mode=0)

    todo_store.update(todo_id, 'TODO', 'Description', status=100, mode=1)

    todo = store.node_by_id(todo_id)
    assert todo['mode'] == 1
    assert todo['payload'] == {'status': 100, 'progress_mode': 1, 'progress': 0}


def test_update_todo_can_change_one_typed_field_without_resetting_the_other(tmp_path):
    store = NodeStore(tmp_path / 'nodes.sqlite')
    todo_store = TodoStore(store.database_path)
    todo_id = todo_store.create(0, 'TODO', '', status=35, mode=0)

    todo_store.update(todo_id, 'TODO', '', mode=1)
    todo = store.node_by_id(todo_id)
    assert (todo['mode'], todo['payload']['status']) == (1, 35)

    todo_store.update(todo_id, 'TODO', '', status=80)
    todo = store.node_by_id(todo_id)
    assert (todo['mode'], todo['payload']['status']) == (1, 80)


@pytest.mark.parametrize('status', [-1, 101, 1.5, True])
def test_update_todo_rejects_invalid_status(tmp_path, status):
    database_path = tmp_path / 'nodes.sqlite'
    NodeStore(database_path)
    todo_store = TodoStore(database_path)
    todo_id = todo_store.create(0, 'TODO', '')

    with pytest.raises(ValueError, match='TODO status'):
        todo_store.update(todo_id, 'TODO', '', status=status)


@pytest.mark.parametrize('mode', [-1, 2, True, 1.0])
def test_update_todo_rejects_invalid_mode(tmp_path, mode):
    database_path = tmp_path / 'nodes.sqlite'
    NodeStore(database_path)
    todo_store = TodoStore(database_path)
    todo_id = todo_store.create(0, 'TODO', '')

    with pytest.raises(ValueError, match='TODO mode'):
        todo_store.update(todo_id, 'TODO', '', mode=mode)


def test_update_todo_rolls_back_metadata_when_typed_update_fails(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    todo_store = TodoStore(database_path)
    todo_id = todo_store.create(0, 'Original TODO', 'Original description', status=25, mode=0)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TRIGGER reject_todo_update BEFORE UPDATE ON NodeDataTodo '
            "BEGIN SELECT RAISE(ABORT, 'TODO update rejected'); END"
        )

    with pytest.raises(sqlite3.IntegrityError, match='TODO update rejected'):
        todo_store.update(todo_id, 'Updated TODO', 'Updated description', status=75, mode=1)

    todo = store.node_by_id(todo_id)
    assert (todo['title'], todo['description'], todo['mode'], todo['payload']) == (
        'Original TODO',
        'Original description',
        0,
        {'status': 25, 'progress_mode': 0},
    )


def test_delete_nodes_removes_note_descendants_and_keeps_siblings(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(store.database_path)
    deleted_note_id = note_store.create(0, 'Delete me', '')
    note_store.create(deleted_note_id, 'Delete my child', '')
    remaining_note_id = note_store.create(0, 'Keep me', '')

    store.delete_nodes(deleted_note_id)

    assert [
        (node['id'], node['title'])
        for node in store.children_of(0)
    ] == [(remaining_note_id, 'Keep me')]
    assert store.children_of(deleted_note_id) == []


def test_delete_nodes_removes_mixed_type_descendants_and_typed_data(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    todo_store = TodoStore(database_path)
    check_store = CheckStore(database_path)
    root_id = note_store.create(0, 'Delete mixed tree', '')
    todo_id = todo_store.create(root_id, 'TODO child', '', status=40, mode=1)
    nested_note_id = note_store.create(todo_id, 'Nested NOTE', '')
    check_id = check_store.create(
        root_id,
        'CHECK child',
        '',
        completion_action='keep',
    )
    with sqlite3.connect(database_path) as connection:
        calc_cursor = connection.execute(
            'INSERT INTO NodeMetaData '
            '(parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            (root_id, 1, 'CALC', 'CALC child', '', 0, '', 0),
        )
        calc_id = calc_cursor.lastrowid
        connection.execute(
            'INSERT INTO NodeDataCalc (refId, operator, value) VALUES (?, ?, ?)',
            (calc_id, '+', '3'),
        )
        unknown_cursor = connection.execute(
            'INSERT INTO NodeMetaData '
            '(parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            (nested_note_id, 0, 'FUTURE_KIND', 'Unknown child', '', 0, '', 0),
        )
        unknown_id = unknown_cursor.lastrowid

    store.delete_nodes(root_id)

    assert store.node_by_id(root_id) is None
    assert store.node_by_id(todo_id) is None
    assert store.node_by_id(nested_note_id) is None
    assert store.node_by_id(check_id) is None
    assert store.node_by_id(calc_id) is None
    assert store.node_by_id(unknown_id) is None
    with sqlite3.connect(database_path) as connection:
        assert connection.execute('SELECT refId FROM NodeDataNote').fetchall() == []
        assert connection.execute('SELECT refId FROM NodeDataTodo').fetchall() == []
        assert connection.execute('SELECT refId FROM NodeDataCalc').fetchall() == []
        assert connection.execute('SELECT refId FROM NodeDataCheck').fetchall() == []


def test_delete_nodes_cleans_typed_data_for_every_registered_type(tmp_path):
    database_path = tmp_path / 'registered-node-data.sqlite'
    store = NodeStore(database_path)
    root_id = NoteStore(database_path).create(0, 'Delete registered nodes', '')
    definitions_with_typed_data = [
        definition
        for definition in NODE_TYPE_DEFINITIONS
        if definition.typed_data_table is not None
    ]
    registered_ids = []

    with sqlite3.connect(database_path) as connection:
        for position, definition in enumerate(definitions_with_typed_data):
            table = definition.typed_data_table
            assert table is not None
            cursor = connection.execute(
                'INSERT INTO NodeMetaData '
                '(parentId, position, type, title, description, priority, due_date, mode) '
                'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
                (root_id, position, definition.type_id, 'Typed child', '', 0, '', 0),
            )
            node_id = cursor.lastrowid
            registered_ids.append(node_id)
            connection.execute(
                f'INSERT INTO {table} (refId) VALUES (?)',
                (node_id,),
            )

    store.delete_nodes(root_id)

    assert all(store.node_by_id(node_id) is None for node_id in registered_ids)
    with sqlite3.connect(database_path) as connection:
        for definition in definitions_with_typed_data:
            table = definition.typed_data_table
            assert table is not None
            assert connection.execute(
                f'SELECT refId FROM {table}'
            ).fetchall() == []


def test_check_completion_moves_to_end_once_and_keeps_order_when_unchecked(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    check_store = CheckStore(database_path)
    first_id = NoteStore(database_path).create(0, 'First', '')
    check_id = check_store.create(
        0,
        'Complete me',
        '',
        completion_action='move_to_end',
    )
    last_id = NoteStore(database_path).create(0, 'Last', '')

    check_store.set_checked(check_id, True)
    checked_order = [node['id'] for node in store.children_of(0)]
    check_store.set_checked(check_id, False)
    unchecked_order = [node['id'] for node in store.children_of(0)]

    assert checked_order == [first_id, last_id, check_id]
    assert unchecked_order == checked_order


def test_check_store_uses_registered_default_and_honors_explicit_action(tmp_path):
    database_path = tmp_path / 'check-default.sqlite'
    settings_store = SettingsStore(tmp_path / 'settings.json')
    settings_store.update_namespace('CHECK', {
        'completion_action_default': 'move_to_end',
    })
    node_store = NodeStore(database_path)
    check_store = CheckStore(database_path, settings_store)

    default_id = check_store.create(0, 'Configured default', '')
    explicit_id = check_store.create(
        0,
        'Explicit action',
        '',
        completion_action='keep',
    )

    assert node_store.node_by_id(default_id)['payload']['completion_action'] == (
        'move_to_end'
    )
    assert node_store.node_by_id(explicit_id)['payload']['completion_action'] == 'keep'
    with pytest.raises(ValueError, match='must be one of'):
        check_store.create(
            0,
            'Invalid action',
            '',
            completion_action='unsupported',
        )


def test_check_schema_replaces_old_options_without_mapping_them(tmp_path):
    database_path = tmp_path / 'legacy-checks.sqlite'
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TABLE NodeMetaData ('
            'id INTEGER PRIMARY KEY, parentId INTEGER, position INTEGER, '
            'type TEXT, title TEXT, description TEXT, priority INTEGER, '
            'due_date DATETIME, mode INTEGER)'
        )
        connection.execute(
            'CREATE TABLE NodeDataCheck ('
            'refId INTEGER NOT NULL, is_checked INTEGER NOT NULL DEFAULT 0, '
            'auto_delete INTEGER NOT NULL, move_to_end INTEGER NOT NULL)'
        )
        connection.execute(
            'INSERT INTO NodeMetaData '
            '(id, parentId, position, type, title, description) '
            "VALUES (1, 0, 0, 'CHECK', 'Legacy CHECK', '')"
        )
        connection.execute(
            'INSERT INTO NodeDataCheck '
            '(refId, is_checked, auto_delete, move_to_end) VALUES (1, 1, 1, 1)'
        )

    store = NodeStore(database_path)
    legacy_check = store.node_by_id(1)
    new_check_id = CheckStore(database_path).create(
        0,
        'New CHECK',
        '',
        completion_action='delete',
    )
    with sqlite3.connect(database_path) as connection:
        columns = {
            row[1]
            for row in connection.execute('PRAGMA table_info(NodeDataCheck)')
        }

    assert legacy_check['payload'] == {
        'is_checked': True,
        'completion_action': 'keep',
    }
    assert store.node_by_id(new_check_id)['payload'] == {
        'is_checked': False,
        'completion_action': 'delete',
    }
    assert 'auto_delete' not in columns
    assert 'move_to_end' not in columns


def test_registered_schemas_are_created_and_reopened_idempotently(tmp_path):
    database_path = tmp_path / 'registered-schemas.sqlite'

    NodeStore(database_path)
    with sqlite3.connect(database_path) as connection:
        initial_schemas = {
            row[0]: row[1]
            for row in connection.execute(
                "SELECT name, sql FROM sqlite_master "
                "WHERE type = 'table' AND name LIKE 'NodeData%'"
            )
        }

    NodeStore(database_path)
    with sqlite3.connect(database_path) as connection:
        reopened_schemas = {
            row[0]: row[1]
            for row in connection.execute(
                "SELECT name, sql FROM sqlite_master "
                "WHERE type = 'table' AND name LIKE 'NodeData%'"
            )
        }

    assert set(initial_schemas) == {
        'NodeDataNote',
        'NodeDataTodo',
        'NodeDataCalc',
        'NodeDataCheck',
    }
    assert reopened_schemas == initial_schemas
    assert "CHECK(completion_action IN ('keep', 'move_to_end', 'delete'))" in (
        initial_schemas['NodeDataCheck']
    )


def test_check_schema_repairs_missing_action_constraint(tmp_path):
    database_path = tmp_path / 'incomplete-check-schema.sqlite'
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TABLE NodeMetaData ('
            'id INTEGER PRIMARY KEY, parentId INTEGER, position INTEGER, '
            'type TEXT, title TEXT, description TEXT, priority INTEGER, '
            'due_date DATETIME, mode INTEGER)'
        )
        connection.execute(
            'CREATE TABLE NodeDataCheck ('
            'refId INTEGER NOT NULL, is_checked INTEGER NOT NULL DEFAULT 0, '
            "completion_action TEXT NOT NULL DEFAULT 'keep')"
        )
        connection.execute(
            'INSERT INTO NodeMetaData '
            '(id, parentId, position, type, title, description) '
            "VALUES (1, 0, 0, 'CHECK', 'Existing CHECK', '')"
        )
        connection.execute(
            'INSERT INTO NodeMetaData '
            '(id, parentId, position, type, title, description) '
            "VALUES (2, 0, 1, 'CHECK', 'Invalid CHECK', '')"
        )
        connection.execute(
            'INSERT INTO NodeDataCheck (refId, is_checked, completion_action) '
            "VALUES (1, 1, 'delete')"
        )
        connection.execute(
            'INSERT INTO NodeDataCheck (refId, is_checked, completion_action) '
            "VALUES (2, 0, 'unsupported')"
        )

    store = NodeStore(database_path)

    assert store.node_by_id(1)['payload'] == {
        'is_checked': True,
        'completion_action': 'delete',
    }
    assert store.node_by_id(2)['payload'] == {
        'is_checked': False,
        'completion_action': 'keep',
    }
    with sqlite3.connect(database_path) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                'INSERT INTO NodeDataCheck '
                '(refId, is_checked, completion_action) VALUES (2, 0, ?)',
                ('unsupported',),
            )


def test_delete_nodes_removes_normalized_subtrees_from_multiple_parents(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    todo_store = TodoStore(database_path)
    calc_store = CalcStore(database_path)
    first_source_id = note_store.create(0, 'First source', '')
    second_source_id = note_store.create(0, 'Second source', '')
    first_root_id = note_store.create(first_source_id, 'First root', '')
    child_id = todo_store.create(first_root_id, 'TODO child', '', status=55)
    grandchild_id = note_store.create(child_id, 'Nested note', '')
    second_root_id = calc_store.create(second_source_id, 'CALC root', '', '+', '4', mode=0)
    unrelated_id = todo_store.create(0, 'Keep this TODO', '', status=12)

    store.delete_nodes([second_root_id, child_id, first_root_id])

    assert store.node_by_id(first_root_id) is None
    assert store.node_by_id(child_id) is None
    assert store.node_by_id(grandchild_id) is None
    assert store.node_by_id(second_root_id) is None
    assert store.node_by_id(unrelated_id)['payload']['status'] == 12
    assert [node['id'] for node in store.children_of(0)] == [
        first_source_id,
        second_source_id,
        unrelated_id,
    ]
    with sqlite3.connect(database_path) as connection:
        assert connection.execute(
            'SELECT refId FROM NodeDataNote WHERE refId IN (?, ?, ?)',
            (first_root_id, grandchild_id, unrelated_id),
        ).fetchall() == []
        assert connection.execute(
            'SELECT refId FROM NodeDataTodo WHERE refId IN (?, ?)',
            (child_id, unrelated_id),
        ).fetchall() == [(unrelated_id,)]
        assert connection.execute(
            'SELECT refId FROM NodeDataCalc WHERE refId = ?',
            (second_root_id,),
        ).fetchall() == []


def test_delete_nodes_rolls_back_all_subtrees_when_typed_delete_fails(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    todo_store = TodoStore(database_path)
    note_id = note_store.create(0, 'Delete note', '')
    todo_id = todo_store.create(0, 'Delete TODO', '', status=55)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TRIGGER reject_todo_delete BEFORE DELETE ON NodeDataTodo '
            "BEGIN SELECT RAISE(ABORT, 'TODO delete rejected'); END"
        )

    with pytest.raises(sqlite3.IntegrityError, match='TODO delete rejected'):
        store.delete_nodes([note_id, todo_id])

    assert store.node_by_id(note_id) is not None
    assert store.node_by_id(todo_id)['payload']['status'] == 55


def test_delete_nodes_rejects_list_containing_missing_id_without_deleting_anything(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    first_id = note_store.create(0, 'First', '')
    second_id = note_store.create(0, 'Second', '')

    with pytest.raises(ValueError, match='All selected nodes must exist'):
        store.delete_nodes([first_id, 999])

    assert store.node_by_id(first_id) is not None
    assert store.node_by_id(second_id) is not None


@pytest.mark.parametrize(
    ('direction', 'selected_indexes', 'expected_titles'),
    [
        ('up', (1,), ['B', 'A', 'C', 'D']),
        ('up', (0,), ['A', 'B', 'C', 'D']),
        ('up', (0, 2), ['A', 'C', 'B', 'D']),
        ('down', (1,), ['A', 'C', 'B', 'D']),
        ('down', (3,), ['A', 'B', 'C', 'D']),
        ('down', (0, 2), ['B', 'D', 'A', 'C']),
        ('top', (1, 3), ['B', 'D', 'A', 'C']),
        ('bottom', (0, 2), ['B', 'D', 'A', 'C']),
    ],
)
def test_move_nodes_reorders_selected_siblings(
    tmp_path,
    direction,
    selected_indexes,
    expected_titles,
):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    nodes = [
        note_store.create(0, title, '')
        for title in ['A', 'B', 'C', 'D']
    ]
    selected_ids = [nodes[index] for index in selected_indexes]

    changed = store.move_nodes_in_direction(selected_ids, direction)

    children = store.children_of(0)
    assert changed is (expected_titles != ['A', 'B', 'C', 'D'])
    assert [node['title'] for node in children] == expected_titles
    assert [node['position'] for node in children] == list(range(4))


def test_move_nodes_preserves_parent_and_descendant_relationships(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    first_id = note_store.create(0, 'First', '')
    child_id = note_store.create(first_id, 'Child', '')
    second_id = note_store.create(0, 'Second', '')

    assert store.move_nodes_in_direction([first_id], 'bottom') is True

    assert [(node['id'], node['parent_id']) for node in store.children_of(0)] == [
        (second_id, 0),
        (first_id, 0),
    ]
    assert [(node['id'], node['parent_id']) for node in store.children_of(first_id)] == [
        (child_id, first_id),
    ]


def test_move_nodes_reorders_mixed_and_unknown_siblings(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    todo_store = TodoStore(database_path)
    node_ids = [
        note_store.create(0, 'Note A', ''),
        todo_store.create(0, 'TODO B', ''),
        note_store.create(0, 'Note C', ''),
    ]
    with sqlite3.connect(database_path) as connection:
        cursor = connection.execute(
            'INSERT INTO NodeMetaData '
            '(parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (0, 3, ?, ?, ?, 0, ?, 0)',
            ('FUTURE_KIND', 'Unknown D', '', ''),
        )
        node_ids.append(cursor.lastrowid)

    assert store.move_nodes_in_direction([node_ids[0], node_ids[2]], 'bottom') is True

    assert [
        (node['id'], node['type'], node['position'])
        for node in store.children_of(0)
    ] == [
        (node_ids[1], 'TODO', 0),
        (node_ids[3], 'FUTURE_KIND', 1),
        (node_ids[0], 'NOTE', 2),
        (node_ids[2], 'NOTE', 3),
    ]


def test_move_nodes_reorders_selected_mixed_and_unknown_siblings(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    todo_store = TodoStore(database_path)
    note_id = note_store.create(0, 'Note', '')
    todo_id = todo_store.create(0, 'TODO', '')
    with sqlite3.connect(database_path) as connection:
        unknown_cursor = connection.execute(
            'INSERT INTO NodeMetaData '
            '(parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (0, 2, ?, ?, ?, 0, ?, 0)',
            ('FUTURE_KIND', 'Unknown', '', ''),
        )
        unknown_id = unknown_cursor.lastrowid
        other_cursor = connection.execute(
            'INSERT INTO NodeMetaData '
            '(parentId, position, type, title, description, priority, due_date, mode) '
            'VALUES (0, 3, ?, ?, ?, 0, ?, 0)',
            ('OTHER_KIND', 'Other', '', ''),
        )
        other_id = other_cursor.lastrowid

    assert store.move_nodes_in_direction([todo_id, unknown_id], 'top') is True

    assert [
        (node['id'], node['type'], node['position'])
        for node in store.children_of(0)
    ] == [
        (todo_id, 'TODO', 0),
        (unknown_id, 'FUTURE_KIND', 1),
        (note_id, 'NOTE', 2),
        (other_id, 'OTHER_KIND', 3),
    ]


def test_move_nodes_updates_evaluated_calc_result(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    calc_store = CalcStore(database_path)
    evaluated_id = calc_store.create(0, 'Evaluated', '', '+', '', mode=1)
    first_id = calc_store.create(evaluated_id, 'Add three', '', '+', '3', mode=0)
    second_id = calc_store.create(evaluated_id, 'Multiply by two', '', '*', '2', mode=0)
    assert store.node_by_id(evaluated_id)['payload']['result'] == '6'

    assert store.move_nodes_in_direction([second_id], 'top') is True

    assert [node['id'] for node in store.children_of(evaluated_id)] == [
        second_id,
        first_id,
    ]
    assert store.node_by_id(evaluated_id)['payload']['result'] == '3'


def test_transfer_nodes_to_parent_moves_mixed_subtrees_and_appends_in_source_order(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    todo_store = TodoStore(database_path)
    calc_store = CalcStore(database_path)
    source_parent_id = note_store.create(0, 'Source', '')
    destination_parent_id = note_store.create(0, 'Destination', '')
    first_id = todo_store.create(source_parent_id, 'TODO root', '', status=63)
    note_store.create(first_id, 'TODO child', '')
    grandchild_id = calc_store.create(first_id, 'CALC grandchild', '', '+', '2', mode=0)
    second_id = calc_store.create(source_parent_id, 'CALC root', '', '*', '4', mode=0)
    existing_child_id = calc_store.create(
        destination_parent_id, 'Existing child', '', '+', '1', mode=0
    )
    last_source_id = note_store.create(source_parent_id, 'Remaining source', '')

    store.transfer_nodes_to_parent([second_id, first_id], destination_parent_id)

    assert [node['id'] for node in store.children_of(source_parent_id)] == [last_source_id]
    moved_roots = store.children_of(destination_parent_id)
    assert [node['id'] for node in moved_roots] == [
        existing_child_id,
        first_id,
        second_id,
    ]
    assert [node['position'] for node in moved_roots] == [0, 1, 2]
    assert moved_roots[1]['type'] == 'TODO'
    assert moved_roots[1]['payload']['status'] == 63
    assert moved_roots[2]['type'] == 'CALC'
    assert moved_roots[2]['payload']['operator'] == '*'
    assert moved_roots[2]['payload']['value'] == '4'
    assert moved_roots[2]['payload']['result'] == '4'
    assert store.children_of(first_id)[1]['id'] == grandchild_id
    assert store.node_by_id(grandchild_id)['parent_id'] == first_id
    assert [node['position'] for node in store.children_of(source_parent_id)] == [0]


def test_clone_nodes_to_parent_copies_mixed_subtrees_and_normalizes_selection(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    todo_store = TodoStore(database_path)
    calc_store = CalcStore(database_path)
    check_store = CheckStore(database_path)
    first_source_id = note_store.create(0, 'First source', '')
    second_source_id = note_store.create(0, 'Second source', '')
    destination_id = note_store.create(0, 'Destination', '')
    first_root_id = todo_store.create(
        first_source_id, 'TODO root', 'preserve root', status=37, mode=1
    )
    check_child_id = check_store.create(
        first_root_id, 'CHECK child', 'preserve check', completion_action='keep'
    )
    check_store.set_checked(check_child_id, True)
    calc_grandchild_id = calc_store.create(
        check_child_id, 'CALC grandchild', 'preserve calculation', '+', '3', mode=0
    )
    second_root_id = note_store.create(
        second_source_id, 'NOTE root', 'preserve note', priority=2
    )
    note_child_id = note_store.create(second_root_id, 'NOTE child', 'nested')
    existing_destination_id = note_store.create(destination_id, 'Existing', '')

    cloned_root_ids = store.clone_nodes_to_parent(
        [second_root_id, calc_grandchild_id, first_root_id],
        destination_id,
    )

    destination_children = store.children_of(destination_id)
    assert [node['id'] for node in destination_children] == [
        existing_destination_id,
        *cloned_root_ids,
    ]
    assert [node['position'] for node in destination_children] == [0, 1, 2]
    assert cloned_root_ids[0] != second_root_id
    assert cloned_root_ids[1] != first_root_id

    cloned_note = destination_children[1]
    cloned_todo = destination_children[2]
    assert (cloned_note['type'], cloned_note['title'], cloned_note['description']) == (
        'NOTE', 'NOTE root', 'preserve note'
    )
    assert cloned_note['priority'] == 2
    assert cloned_todo['type'] == 'TODO'
    assert cloned_todo['payload']['status'] == 37
    assert cloned_todo['mode'] == 1

    cloned_note_child = store.children_of(cloned_note['id'])[0]
    assert cloned_note_child['id'] != note_child_id
    assert (cloned_note_child['title'], cloned_note_child['description']) == (
        'NOTE child', 'nested'
    )
    cloned_check = store.children_of(cloned_todo['id'])[0]
    assert cloned_check['id'] != check_child_id
    assert cloned_check['payload']['is_checked'] is True
    assert cloned_check['payload']['completion_action'] == 'keep'
    cloned_calc = store.children_of(cloned_check['id'])[0]
    assert cloned_calc['id'] != calc_grandchild_id
    assert cloned_calc['payload']['operator'] == '+'
    assert cloned_calc['payload']['value'] == '3'

    assert [node['id'] for node in store.children_of(first_source_id)] == [first_root_id]
    assert [node['id'] for node in store.children_of(second_source_id)] == [second_root_id]
    assert store.children_of(first_root_id)[0]['id'] == check_child_id
    assert store.children_of(check_child_id)[0]['id'] == calc_grandchild_id
    assert store.children_of(second_root_id)[0]['id'] == note_child_id


@pytest.mark.parametrize(
    ('node_ids', 'destination_parent_id', 'error_message'),
    [
        ([1, 1], 2, 'unique'),
        ([1, 99], 2, 'exist'),
        ([1], 99, 'Destination parent does not exist'),
        ([1], 1, 'Destination cannot be a selected node or its descendant'),
        ([1], 3, 'Destination cannot be a selected node or its descendant'),
        ([], 2, 'non-empty'),
        ([1], 1.5, 'must be an integer'),
    ],
)
def test_clone_nodes_to_parent_rejects_invalid_requests_without_writing(
    tmp_path,
    node_ids,
    destination_parent_id,
    error_message,
):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    first_id = note_store.create(0, 'First', '')
    second_id = note_store.create(0, 'Second', '')
    child_id = note_store.create(first_id, 'Child', '')
    id_by_placeholder = {1: first_id, 2: second_id, 3: child_id}
    resolved_ids = [id_by_placeholder.get(node_id, node_id) for node_id in node_ids]
    resolved_destination_id = id_by_placeholder.get(
        destination_parent_id,
        destination_parent_id,
    )
    before = [
        (node['id'], node['parent_id'], node['position'])
        for parent_id in [0, first_id, second_id]
        for node in store.children_of(parent_id)
    ]

    with pytest.raises(ValueError, match=error_message):
        store.clone_nodes_to_parent(resolved_ids, resolved_destination_id)

    after = [
        (node['id'], node['parent_id'], node['position'])
        for parent_id in [0, first_id, second_id]
        for node in store.children_of(parent_id)
    ]
    assert after == before


def test_clone_nodes_to_parent_rolls_back_when_typed_data_insert_fails(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    todo_store = TodoStore(database_path)
    source_id = note_store.create(0, 'Source', '')
    destination_id = note_store.create(0, 'Destination', '')
    note_root_id = note_store.create(source_id, 'NOTE root', '')
    root_id = todo_store.create(source_id, 'TODO root', '', status=51)
    todo_store.create(root_id, 'TODO child', '', status=73)
    existing_destination_id = note_store.create(destination_id, 'Existing', '')
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TRIGGER reject_todo_clone BEFORE INSERT ON NodeDataTodo '
            "BEGIN SELECT RAISE(ABORT, 'typed data insert rejected'); END",
        )

    with sqlite3.connect(database_path) as connection:
        before_counts = (
            connection.execute('SELECT COUNT(*) FROM NodeMetaData').fetchone()[0],
            connection.execute('SELECT COUNT(*) FROM NodeDataTodo').fetchone()[0],
        )
    before_destination = [
        (node['id'], node['parent_id'], node['position'])
        for node in store.children_of(destination_id)
    ]

    with pytest.raises(sqlite3.IntegrityError, match='typed data insert rejected'):
        store.clone_nodes_to_parent([note_root_id, root_id], destination_id)

    with sqlite3.connect(database_path) as connection:
        after_counts = (
            connection.execute('SELECT COUNT(*) FROM NodeMetaData').fetchone()[0],
            connection.execute('SELECT COUNT(*) FROM NodeDataTodo').fetchone()[0],
        )
    after_destination = [
        (node['id'], node['parent_id'], node['position'])
        for node in store.children_of(destination_id)
    ]
    assert after_counts == before_counts
    assert after_destination == before_destination
    assert after_destination[0][0] == existing_destination_id


def test_transfer_nodes_to_parent_moves_roots_from_multiple_parents_in_submitted_order(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    todo_store = TodoStore(database_path)
    calc_store = CalcStore(database_path)
    first_source_id = note_store.create(0, 'First source', '')
    second_source_id = note_store.create(0, 'Second source', '')
    destination_id = note_store.create(0, 'Destination', '')
    first_root_id = todo_store.create(first_source_id, 'TODO root', '', status=37)
    child_id = calc_store.create(first_root_id, 'CALC child', '', '+', '3', mode=0)
    first_remaining_id = note_store.create(first_source_id, 'First remaining', '')
    second_root_id = note_store.create(second_source_id, 'NOTE root', 'keep this')
    second_remaining_id = note_store.create(second_source_id, 'Second remaining', '')
    existing_destination_id = note_store.create(destination_id, 'Existing', '')

    store.transfer_nodes_to_parent([second_root_id, child_id, first_root_id], destination_id)

    destination_children = store.children_of(destination_id)
    assert [node['id'] for node in destination_children] == [
        existing_destination_id,
        second_root_id,
        first_root_id,
    ]
    assert [node['position'] for node in destination_children] == [0, 1, 2]
    assert destination_children[1]['description'] == 'keep this'
    assert destination_children[2]['payload']['status'] == 37
    assert store.children_of(first_root_id)[0]['id'] == child_id
    assert store.node_by_id(child_id)['parent_id'] == first_root_id
    assert [node['id'] for node in store.children_of(first_source_id)] == [first_remaining_id]
    assert [node['id'] for node in store.children_of(second_source_id)] == [second_remaining_id]
    assert [node['position'] for node in store.children_of(first_source_id)] == [0]
    assert [node['position'] for node in store.children_of(second_source_id)] == [0]


def test_transfer_nodes_to_parent_keeps_source_order_when_normalization_leaves_one_parent(
    tmp_path,
):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    source_parent_id = note_store.create(0, 'Source', '')
    destination_id = note_store.create(0, 'Destination', '')
    first_root_id = note_store.create(source_parent_id, 'First', '')
    child_id = note_store.create(first_root_id, 'Covered child', '')
    second_root_id = note_store.create(source_parent_id, 'Second', '')

    store.transfer_nodes_to_parent([second_root_id, child_id, first_root_id], destination_id)

    assert [node['id'] for node in store.children_of(destination_id)] == [
        first_root_id,
        second_root_id,
    ]
    assert store.children_of(source_parent_id) == []
    assert store.node_by_id(child_id)['parent_id'] == first_root_id


def test_transfer_nodes_to_parent_rolls_back_all_sources_when_cross_parent_move_fails(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    first_source_id = note_store.create(0, 'First source', '')
    second_source_id = note_store.create(0, 'Second source', '')
    destination_id = note_store.create(0, 'Destination', '')
    first_root_id = note_store.create(first_source_id, 'First root', '')
    first_remaining_id = note_store.create(first_source_id, 'First remaining', '')
    second_root_id = note_store.create(second_source_id, 'Second root', '')
    second_remaining_id = note_store.create(second_source_id, 'Second remaining', '')
    existing_destination_id = note_store.create(destination_id, 'Existing', '')
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TRIGGER reject_cross_parent_move BEFORE UPDATE OF parentId '
            'ON NodeMetaData '
            "BEGIN SELECT RAISE(ABORT, 'parent update rejected'); END",
        )

    affected_parent_ids = [first_source_id, second_source_id, destination_id]
    before = [
        (node['id'], node['parent_id'], node['position'])
        for parent_id in affected_parent_ids
        for node in store.children_of(parent_id)
    ]

    with pytest.raises(sqlite3.IntegrityError, match='parent update rejected'):
        store.transfer_nodes_to_parent([second_root_id, first_root_id], destination_id)

    after = [
        (node['id'], node['parent_id'], node['position'])
        for parent_id in affected_parent_ids
        for node in store.children_of(parent_id)
    ]
    assert after == before
    assert first_remaining_id in [node['id'] for node in store.children_of(first_source_id)]
    assert second_remaining_id in [node['id'] for node in store.children_of(second_source_id)]
    assert existing_destination_id in [node['id'] for node in store.children_of(destination_id)]


def test_transfer_nodes_to_parent_same_parent_appends_selected_roots(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    node_ids = [note_store.create(0, title, '') for title in ['A', 'B', 'C', 'D']]

    store.transfer_nodes_to_parent([node_ids[0], node_ids[2]], 0)

    assert [node['id'] for node in store.children_of(0)] == [
        node_ids[1],
        node_ids[3],
        node_ids[0],
        node_ids[2],
    ]
    assert [node['position'] for node in store.children_of(0)] == list(range(4))


def test_transfer_nodes_to_parent_can_move_all_source_children(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    source_parent_id = note_store.create(0, 'Source', '')
    destination_parent_id = note_store.create(0, 'Destination', '')
    node_ids = [
        note_store.create(source_parent_id, title, '')
        for title in ['First', 'Second']
    ]

    store.transfer_nodes_to_parent(node_ids, destination_parent_id)

    assert store.children_of(source_parent_id) == []
    destination_children = store.children_of(destination_parent_id)
    assert [node['id'] for node in destination_children] == node_ids
    assert [node['position'] for node in destination_children] == [0, 1]


@pytest.mark.parametrize(
    ('selection', 'destination', 'error_message'),
    [
        ([1, 1], 2, 'unique'),
        ([1, 99], 2, 'exist'),
        ([1], 99, 'Destination parent does not exist'),
        ([1], 1, 'Destination cannot'),
        ([1], 3, 'Destination cannot'),
        ([], 2, 'non-empty'),
    ],
)
def test_transfer_nodes_to_parent_rejects_invalid_requests_without_writing(
    tmp_path,
    selection,
    destination,
    error_message,
):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    first_id = note_store.create(0, 'First', '')
    second_id = note_store.create(0, 'Second', '')
    child_id = note_store.create(first_id, 'Child', '')
    before = [
        (node['id'], node['parent_id'], node['position'])
        for parent_id in [0, first_id]
        for node in store.children_of(parent_id)
    ]
    node_ids = [
        {1: first_id, 2: second_id, 3: child_id}.get(node_id, node_id)
        for node_id in selection
    ]
    destination_parent_id = {
        1: first_id,
        2: second_id,
        3: child_id,
    }.get(destination, destination)

    with pytest.raises(ValueError, match=error_message):
        store.transfer_nodes_to_parent(node_ids, destination_parent_id)

    after = [
        (node['id'], node['parent_id'], node['position'])
        for parent_id in [0, first_id]
        for node in store.children_of(parent_id)
    ]
    assert after == before


def test_transfer_nodes_to_parent_rolls_back_source_when_destination_write_fails(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    source_parent_id = note_store.create(0, 'Source', '')
    destination_parent_id = note_store.create(0, 'Destination', '')
    first_id = note_store.create(source_parent_id, 'First', '')
    second_id = note_store.create(source_parent_id, 'Second', '')
    remaining_id = note_store.create(source_parent_id, 'Remaining', '')
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TRIGGER reject_move BEFORE UPDATE OF parentId '
            'ON NodeMetaData '
            "BEGIN SELECT RAISE(ABORT, 'parent update rejected'); END",
        )

    before = [
        (node['id'], node['parent_id'], node['position'])
        for parent_id in [source_parent_id, destination_parent_id]
        for node in store.children_of(parent_id)
    ]
    with pytest.raises(sqlite3.IntegrityError, match='parent update rejected'):
        store.transfer_nodes_to_parent([first_id, second_id], destination_parent_id)

    after = [
        (node['id'], node['parent_id'], node['position'])
        for parent_id in [source_parent_id, destination_parent_id]
        for node in store.children_of(parent_id)
    ]
    assert after == before
    assert remaining_id in [node['id'] for node in store.children_of(source_parent_id)]


@pytest.mark.parametrize(
    ('node_ids', 'direction', 'error_message'),
    [
        ([1, 1], 'up', 'unique'),
        ([1, 99], 'up', 'exist'),
        ([1, 3], 'up', 'same parent'),
        ([1], 'sideways', 'direction'),
        ([], 'up', 'non-empty'),
    ],
)
def test_move_nodes_rejects_invalid_requests_without_writing(
    tmp_path,
    node_ids,
    direction,
    error_message,
):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    first_id = note_store.create(0, 'First', '')
    second_id = note_store.create(0, 'Second', '')
    child_id = note_store.create(first_id, 'Child', '')
    before = [
        (node['id'], node['parent_id'], node['position'])
        for parent_id in [0, first_id]
        for node in store.children_of(parent_id)
    ]
    resolved_node_ids = [
        {1: first_id, 2: second_id, 3: child_id}.get(node_id, node_id)
        for node_id in node_ids
    ]

    with pytest.raises(ValueError, match=error_message):
        store.move_nodes_in_direction(resolved_node_ids, direction)

    after = [
        (node['id'], node['parent_id'], node['position'])
        for parent_id in [0, first_id]
        for node in store.children_of(parent_id)
    ]
    assert after == before


def test_move_nodes_rolls_back_when_position_write_fails(tmp_path):
    database_path = tmp_path / 'nodes.sqlite'
    store = NodeStore(database_path)
    note_store = NoteStore(database_path)
    node_ids = [note_store.create(0, title, '') for title in ['A', 'B', 'C']]
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            'CREATE TRIGGER reject_position_update BEFORE UPDATE OF position '
            'ON NodeMetaData BEGIN '
            "SELECT RAISE(ABORT, 'position update rejected'); END"
        )

    with pytest.raises(sqlite3.IntegrityError, match='position update rejected'):
        store.move_nodes_in_direction([node_ids[0]], 'bottom')

    assert [
        (node['id'], node['position']) for node in store.children_of(0)
    ] == list(zip(node_ids, range(3)))


def test_new_database_supports_creating_the_first_note(tmp_path):
    database_path = tmp_path / 'new-nodes.sqlite'
    store = NodeStore(database_path)

    note_id = NoteStore(database_path).create(
        0, 'First note', 'First description', priority=3
    )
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
    check_id = CheckStore(database_path).create(
        7,
        'New CHECK',
        'Added after upgrade',
        completion_action='move_to_end',
    )
    children = store.children_of(7)
    with sqlite3.connect(database_path) as connection:
        note_data = connection.execute('SELECT refId FROM NodeDataNote').fetchall()
        todo_data = connection.execute('SELECT refId, status FROM NodeDataTodo').fetchall()

    assert [(node['id'], node['type'], node['title']) for node in children] == [
        (11, 'NOTE', 'Existing note'),
        (12, 'TODO', 'Existing todo'),
        (check_id, 'CHECK', 'New CHECK'),
    ]
    assert children[2]['payload'] == {
        'is_checked': False,
        'completion_action': 'move_to_end',
    }
    assert note_data == [(11,)]
    assert todo_data == [(12, 3)]
