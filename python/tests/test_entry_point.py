import importlib
import sys

import pytest


@pytest.fixture
def entry_point(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_DATA_HOME', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path / 'config'))
    sys.modules.pop('harbour_stinkyfish.entry_point', None)
    return importlib.import_module('harbour_stinkyfish.entry_point')


def test_note_write_results_are_returned_to_qml(entry_point):
    create_result = entry_point.create_note(
        0,
        'First note',
        'First description',
        priority=2,
    )
    update_result = entry_point.update_note(
        create_result['node_id'],
        'Updated note',
        'Updated description',
        priority=3,
    )

    assert create_result == {'success': True, 'node_id': 1}
    assert update_result == {'success': True}


def test_move_node_after_reorders_created_node_below_sibling(entry_point):
    first_id = entry_point.create_note(0, 'First', '')['node_id']
    second_id = entry_point.create_note(0, 'Second', '')['node_id']
    third_id = entry_point.create_note(0, 'Third', '')['node_id']

    result = entry_point.move_node_after(third_id, first_id)

    assert result == {'success': True, 'changed': True}
    assert [
        (node['id'], node['position'], node['title'])
        for node in entry_point.children_of(0)
    ] == [
        (first_id, 0, 'First'),
        (third_id, 1, 'Third'),
        (second_id, 2, 'Second'),
    ]


def test_move_node_after_returns_no_change_when_already_adjacent(entry_point):
    first_id = entry_point.create_note(0, 'First', '')['node_id']
    second_id = entry_point.create_note(0, 'Second', '')['node_id']

    result = entry_point.move_node_after(second_id, first_id)

    assert result == {'success': True, 'changed': False}


def test_move_node_after_rejects_nodes_from_different_parents(entry_point):
    first_id = entry_point.create_note(0, 'First', '')['node_id']
    child_id = entry_point.create_note(first_id, 'Child', '')['node_id']

    result = entry_point.move_node_after(child_id, first_id)

    assert result['success'] is False
    assert 'share the same parent' in result['error']


def test_calc_create_and_update_results_are_returned_to_qml(entry_point):
    first_result = entry_point.create_note(0, 'First note', '')
    create_result = entry_point.create_calc(
        0,
        'Initial calculation',
        'Description',
        '+',
        '12.5',
        0,
    )

    update_result = entry_point.update_calc(
        create_result['node_id'],
        'Updated calculation',
        'Updated description',
        '*',
        '',
        1,
    )

    assert first_result == {'success': True, 'node_id': 1}
    assert create_result == {'success': True, 'node_id': 2}
    assert update_result == {'success': True}
    assert [
        (node['position'], node['type'], node['title'], node['mode'], node['payload'])
        for node in entry_point.children_of(0)
    ] == [
        (0, 'NOTE', 'First note', 0, {}),
        (
            1,
            'CALC',
            'Updated calculation',
            1,
            {
                'operator': '*',
                'value': '',
                'result_state': 'valid',
                'result': '0',
            },
        ),
    ]


def test_calc_entry_points_normalize_qml_mode(entry_point):
    create_result = entry_point.create_calc(0, 'Computed', '', '+', '', 1.0)

    assert create_result == {'success': True, 'node_id': 1}
    node = entry_point.node_by_id(create_result['node_id'])
    assert node['mode'] == 1
    assert node['payload']['result'] == '0'


def test_todo_update_result_is_returned_to_qml(entry_point):
    create_result = entry_point.create_todo(0, 'First TODO', 'Before', status=35, mode=0)

    update_result = entry_point.update_todo(
        create_result['node_id'],
        'Updated TODO',
        'After',
        status=100.0,
        mode=1.0,
    )

    assert update_result == {'success': True}
    todo = entry_point.children_of(0)[0]
    assert todo['title'] == 'Updated TODO'
    assert todo['description'] == 'After'
    assert todo['payload'] == {'status': 100, 'progress_mode': 1, 'progress': 0}


def test_automatic_todo_edit_preserves_numeric_status(entry_point):
    create_result = entry_point.create_todo(0, 'Automatic TODO', '', status=35, mode=1)

    update_result = entry_point.update_todo(
        create_result['node_id'],
        'Edited automatic TODO',
        '',
        status=35,
        mode=1,
    )

    todo = entry_point.node_by_id(create_result['node_id'])
    assert update_result == {'success': True}
    assert todo['payload'] == {'status': 35, 'progress_mode': 1, 'progress': 0}


@pytest.mark.parametrize(('status', 'mode', 'error_message'), [
    (35.5, 1.0, 'TODO status'),
    (35.0, 0.5, 'TODO mode'),
])
def test_todo_update_returns_validation_errors(entry_point, status, mode, error_message):
    create_result = entry_point.create_todo(0, 'First TODO', '')

    result = entry_point.update_todo(
        create_result['node_id'],
        'Invalid TODO',
        '',
        status=status,
        mode=mode,
    )

    assert result['success'] is False
    assert error_message in result['error']


def test_todo_create_result_is_returned_to_qml(entry_point):
    result = entry_point.create_todo(0, 'First TODO', 'Description', status=35, mode=1)

    assert result == {'success': True, 'node_id': 1}
    todo = entry_point.children_of(0)[0]
    assert todo['payload'] == {'status': 35, 'progress_mode': 1, 'progress': 0}
    assert todo['mode'] == 1


def test_check_create_and_update_results_are_returned_to_qml(entry_point):
    create_result = entry_point.create_check(
        0,
        'Buy milk',
        'Oat milk',
        completion_action='move_to_end',
    )

    update_result = entry_point.update_check(
        create_result['node_id'],
        'Buy oat milk',
        '',
        completion_action='delete',
    )

    assert create_result == {'success': True, 'node_id': 1}
    assert update_result == {'success': True}
    check = entry_point.node_by_id(create_result['node_id'])
    assert check['type'] == 'CHECK'
    assert check['title'] == 'Buy oat milk'
    assert check['description'] == ''
    assert check['payload'] == {
        'is_checked': False,
        'completion_action': 'delete',
    }


def test_check_checked_state_is_set_through_qml_entry_point(entry_point):
    create_result = entry_point.create_check(
        0,
        'Buy milk',
        '',
        completion_action='keep',
    )
    check_id = create_result['node_id']
    assert entry_point.node_by_id(check_id)['payload'] == {
        'is_checked': False,
        'completion_action': 'keep',
    }

    checked_result = entry_point.set_check_state(check_id, True)
    checked_node = entry_point.node_by_id(check_id)
    unchecked_result = entry_point.set_check_state(check_id, False)

    assert checked_result == {'success': True}
    assert checked_node['payload']['is_checked'] is True
    assert unchecked_result == {'success': True}
    check = entry_point.node_by_id(check_id)
    assert check['payload']['is_checked'] is False


def test_check_create_returns_validation_error_for_invalid_action(entry_point):
    result = entry_point.create_check(
        0,
        'Invalid CHECK',
        '',
        completion_action='unsupported',
    )

    assert result == {
        'success': False,
        'error': (
            'CHECK completion_action must be one of: keep, move_to_end, delete'
        ),
    }


def test_delete_action_rejects_checked_state_without_reordering(entry_point):
    first_id = entry_point.create_note(0, 'First', '')['node_id']
    create_result = entry_point.create_check(
        0,
        'Delete me',
        '',
        completion_action='delete',
    )
    check_id = create_result['node_id']
    last_id = entry_point.create_note(0, 'Last', '')['node_id']
    before = [node['id'] for node in entry_point.children_of(0)]
    assert entry_point.node_by_id(check_id)['payload']['completion_action'] == (
        'delete'
    )

    result = entry_point.set_check_state(check_id, True)

    assert result == {
        'success': False,
        'error': 'CHECK is configured to be deleted when checked',
    }
    assert before == [first_id, check_id, last_id]
    assert [node['id'] for node in entry_point.children_of(0)] == before
    assert entry_point.node_by_id(check_id)['payload'] == {
        'is_checked': False,
        'completion_action': 'delete',
    }


def test_delete_action_removes_check_subtree_without_reordering_siblings(entry_point):
    first_id = entry_point.create_note(0, 'First', '')['node_id']
    check_id = entry_point.create_check(
        0,
        'Delete subtree',
        '',
        completion_action='delete',
    )['node_id']
    child_id = entry_point.create_note(check_id, 'Child note', '')['node_id']
    grandchild_id = entry_point.create_todo(child_id, 'Nested TODO', '')['node_id']
    last_id = entry_point.create_note(0, 'Last', '')['node_id']

    assert [node['id'] for node in entry_point.children_of(0)] == [
        first_id,
        check_id,
        last_id,
    ]
    assert entry_point.node_by_id(check_id)['payload']['completion_action'] == (
        'delete'
    )

    result = entry_point.delete_nodes(check_id)

    assert result == {'success': True}
    assert entry_point.node_by_id(check_id) is None
    assert entry_point.node_by_id(child_id) is None
    assert entry_point.node_by_id(grandchild_id) is None
    assert [node['id'] for node in entry_point.children_of(0)] == [
        first_id,
        last_id,
    ]


def test_node_type_settings_use_persistent_check_defaults(entry_point):
    defaults = entry_point.read_node_type_settings('CHECK')
    write_result = entry_point.write_node_type_settings('CHECK', {
        'completion_action_default': 'move_to_end',
    })
    create_result = entry_point.create_check(0, 'Use saved defaults', '')

    assert defaults == {
        'success': True,
        'settings': {
            'completion_action_default': 'delete',
        },
        'warning': '',
    }
    assert write_result == {'success': True}
    assert entry_point.node_by_id(create_result['node_id'])['payload'] == {
        'is_checked': False,
        'completion_action': 'move_to_end',
    }


def test_unregistered_or_unconfigured_node_type_settings_fail(entry_point):
    assert entry_point.read_node_type_settings('FUTURE_TYPE')['success'] is False
    assert entry_point.read_node_type_settings('NOTE')['success'] is False
    assert entry_point.write_node_type_settings(
        'CHECK', {'completion_action_default': 'unsupported'}
    )['success'] is False


@pytest.mark.parametrize(('status', 'mode'), [(35.0, 1.0), (0.0, 0.0), (100.0, 1.0)])
def test_todo_create_normalizes_integral_qml_numbers(entry_point, status, mode):
    result = entry_point.create_todo(0, 'First TODO', '', status=status, mode=mode)
    expected_payload = {'status': int(status), 'progress_mode': int(mode)}
    if int(mode) == 1:
        expected_payload['progress'] = 0

    assert result == {'success': True, 'node_id': 1}
    todo = entry_point.children_of(0)[0]
    assert todo['payload'] == expected_payload
    assert todo['mode'] == int(mode)


@pytest.mark.parametrize(
    ('status', 'mode', 'error_message'),
    [(35.5, 1.0, 'TODO status'), (35.0, 0.5, 'TODO mode')],
)
def test_todo_create_rejects_fractional_qml_numbers(entry_point, status, mode, error_message):
    result = entry_point.create_todo(0, 'Invalid TODO', '', status=status, mode=mode)

    assert result['success'] is False
    assert error_message in result['error']


def test_todo_create_validation_errors_are_returned_to_qml(entry_point):
    result = entry_point.create_todo(0, 'Invalid TODO', '', status=101)

    assert result['success'] is False
    assert 'TODO status' in result['error']


def test_delete_nodes_result_is_returned_to_qml(entry_point):
    create_result = entry_point.create_note(0, 'Delete me', '')

    delete_result = entry_point.delete_nodes(create_result['node_id'])

    assert delete_result == {'success': True}
    assert entry_point.node_by_id(create_result['node_id']) is None


def test_delete_nodes_normalizes_qml_integer_lists(entry_point):
    node_ids = [
        entry_point.create_note(0, title, '')['node_id']
        for title in ['Delete first', 'Delete second']
    ]

    result = entry_point.delete_nodes([float(node_id) for node_id in node_ids])

    assert result == {'success': True}
    assert all(entry_point.node_by_id(node_id) is None for node_id in node_ids)


def test_application_settings_are_exposed_to_qml(entry_point):
    defaults = entry_point.read_application_settings()

    assert defaults['success'] is True
    assert defaults['settings']['default_search_scope'] == 'all_nodes'
    assert defaults['settings']['default_node_type'] == 'last_created'

    saved = entry_point.write_application_settings(
        {'default_search_scope': 'current_subtree'}
    )

    assert saved == {'success': True}
    assert entry_point.read_application_settings()['settings'] == {
        'default_search_scope': 'current_subtree',
        'default_node_type': 'last_created',
        'save_add_node_type': 'last_created',
    }


def test_save_add_node_type_is_exposed_to_qml(entry_point):
    """Expose the selected Save + Add type mode as a QML result."""
    entry_point.create_check(0, 'Remember this type', '')

    assert entry_point.get_save_add_node_type() == {
        'success': True,
        'node_type': 'CHECK',
    }

    entry_point.write_application_settings({
        'default_node_type': 'TODO',
        'save_add_node_type': 'general_default',
    })
    assert entry_point.get_save_add_node_type() == {
        'success': True,
        'node_type': 'TODO',
    }


def test_successful_creation_updates_last_created_node_type(entry_point):
    created = entry_point.create_check(0, 'Remember this type', '')

    assert created['success'] is True
    assert entry_point.get_default_node_type() == {
        'success': True,
        'node_type': 'CHECK',
    }

    entry_point.write_application_settings({'default_node_type': 'TODO'})
    assert entry_point.create_note(0, 'Create despite fixed default', '')['success']
    assert entry_point.get_default_node_type()['node_type'] == 'TODO'

    entry_point.write_application_settings({'default_node_type': 'last_created'})
    assert entry_point.get_default_node_type()['node_type'] == 'NOTE'


def test_new_node_default_falls_back_to_note_before_first_creation(entry_point):
    assert entry_point.get_default_node_type() == {
        'success': True,
        'node_type': 'NOTE',
    }


def test_failed_creation_does_not_change_last_created_node_type(
    entry_point,
    monkeypatch,
):
    entry_point.create_todo(0, 'Remember TODO', '')

    def fail_create(*_args, **_kwargs):
        raise ValueError('creation failed')

    monkeypatch.setattr(entry_point.check_store, 'create', fail_create)
    failed = entry_point.create_check(0, 'Do not remember', '')

    assert failed == {'success': False, 'error': 'creation failed'}
    entry_point.write_application_settings({'default_node_type': 'last_created'})
    assert entry_point.get_default_node_type()['node_type'] == 'TODO'


def test_application_settings_reject_invalid_scope(entry_point):
    result = entry_point.write_application_settings(
        {'default_search_scope': 'unsupported'}
    )

    assert result['success'] is False
    assert 'must be one of' in result['error']


def test_search_results_are_returned_in_the_qml_result_contract(entry_point):
    entry_point.create_note(0, 'Find this note', 'Search description', priority=2)

    result = entry_point.search_nodes(
        {'anchor_id': 0, 'scope': 'all_nodes', 'query': 'find'}
    )

    assert result['success'] is True
    assert result['search']['total'] == 1
    assert result['search']['results'][0]['node']['title'] == 'Find this note'
    assert result['search']['results'][0]['parent_path'] == []


def test_search_criteria_always_combine_with_and(entry_point):
    entry_point.create_note(0, 'Needle note', '')
    entry_point.create_todo(0, 'Other TODO', '')

    result = entry_point.search_nodes(
        {
            'anchor_id': 0,
            'scope': 'all_nodes',
            'query': 'needle',
            'node_types': ['TODO'],
            'match_mode': 'OR',
        }
    )

    assert result['success'] is True
    assert result['search']['results'] == []


def test_search_entry_point_normalizes_qml_numeric_criteria(entry_point):
    created = entry_point.create_note(0, 'Priority match', '', priority=2)

    result = entry_point.search_nodes(
        {
            'anchor_id': 0.0,
            'scope': 'all_nodes',
            'priorities': [2.0],
            'offset': 0.0,
            'query_batch_size': 1.0,
        }
    )

    assert result['success'] is True
    assert result['search']['results'][0]['node']['id'] == created['node_id']


def test_search_entry_point_returns_structured_validation_error(entry_point):
    result = entry_point.search_nodes({'anchor_id': 0, 'scope': 'invalid'})

    assert result['success'] is False
    assert 'invalid' in result['error']


def test_search_entry_point_requires_scope(entry_point):
    result = entry_point.search_nodes({'anchor_id': 0})

    assert result['success'] is False
    assert 'scope' in result['error']


def test_delete_nodes_failure_is_returned_and_preserves_node(entry_point, monkeypatch):
    create_result = entry_point.create_note(0, 'Keep me', '')

    def reject_delete(node_ids):
        raise RuntimeError('Delete rejected')

    monkeypatch.setattr(entry_point.node_store, 'delete_nodes', reject_delete)
    delete_result = entry_point.delete_nodes(create_result['node_id'])

    assert delete_result == {'success': False, 'error': 'Delete rejected'}
    assert entry_point.node_by_id(create_result['node_id']) is not None


def test_move_nodes_result_is_returned_to_qml(entry_point):
    node_ids = [
        entry_point.create_note(0, title, '')['node_id']
        for title in ['First', 'Second', 'Third']
    ]

    result = entry_point.move_nodes_in_direction([node_ids[0]], 'bottom')

    assert result == {'success': True, 'changed': True}
    assert [node['id'] for node in entry_point.children_of(0)] == [
        node_ids[1],
        node_ids[2],
        node_ids[0],
    ]


def test_move_nodes_normalizes_qml_integer_ids(entry_point):
    node_ids = [
        entry_point.create_note(0, title, '')['node_id']
        for title in ['First', 'Second']
    ]

    result = entry_point.move_nodes_in_direction([float(node_ids[0])], 'bottom')

    assert result == {'success': True, 'changed': True}
    assert [node['id'] for node in entry_point.children_of(0)] == node_ids[::-1]


def test_move_nodes_boundary_noop_is_returned_to_qml(entry_point):
    node_id = entry_point.create_note(0, 'Only node', '')['node_id']

    result = entry_point.move_nodes_in_direction([node_id], 'up')

    assert result == {'success': True, 'changed': False}


def test_move_nodes_failure_is_returned_to_qml(entry_point):
    result = entry_point.move_nodes_in_direction([999], 'up')

    assert result['success'] is False
    assert 'exist' in result['error']


def test_transfer_nodes_to_parent_result_is_returned_to_qml(entry_point):
    source_id = entry_point.create_note(0, 'Source', '')['node_id']
    destination_id = entry_point.create_note(0, 'Destination', '')['node_id']
    moved_id = entry_point.create_note(source_id, 'Moved node', '')['node_id']

    result = entry_point.transfer_nodes_to_parent([moved_id], destination_id)

    assert result == {'success': True}
    assert [node['id'] for node in entry_point.children_of(destination_id)] == [moved_id]


def test_transfer_nodes_to_parent_normalizes_qml_integer_ids(entry_point):
    source_id = entry_point.create_note(0, 'Source', '')['node_id']
    destination_id = entry_point.create_note(0, 'Destination', '')['node_id']
    moved_id = entry_point.create_note(source_id, 'Moved node', '')['node_id']

    result = entry_point.transfer_nodes_to_parent(
        [float(moved_id)],
        float(destination_id),
    )

    assert result == {'success': True}
    assert [node['id'] for node in entry_point.children_of(destination_id)] == [moved_id]


def test_transfer_nodes_to_parent_failure_is_returned_to_qml(entry_point):
    result = entry_point.transfer_nodes_to_parent([999], 0)

    assert result['success'] is False
    assert 'exist' in result['error']


def test_clone_nodes_to_parent_result_is_returned_to_qml(entry_point):
    source_id = entry_point.create_note(0, 'Source', '')['node_id']
    destination_id = entry_point.create_note(0, 'Destination', '')['node_id']
    original_id = entry_point.create_note(source_id, 'Original', 'payload')['node_id']

    result = entry_point.clone_nodes_to_parent([original_id], destination_id)

    assert result['success'] is True
    cloned_id = result['node_ids'][0]
    assert cloned_id != original_id
    assert entry_point.node_by_id(cloned_id)['title'] == 'Original'
    assert entry_point.node_by_id(cloned_id)['description'] == 'payload'
    assert entry_point.node_by_id(original_id)['parent_id'] == source_id


def test_clone_nodes_to_parent_normalizes_qml_integer_ids(entry_point):
    source_id = entry_point.create_note(0, 'Source', '')['node_id']
    destination_id = entry_point.create_note(0, 'Destination', '')['node_id']
    original_id = entry_point.create_note(source_id, 'Original', '')['node_id']

    result = entry_point.clone_nodes_to_parent(
        [float(original_id)],
        float(destination_id),
    )

    assert result['success'] is True
    assert entry_point.children_of(destination_id)[0]['id'] == result['node_ids'][0]


def test_clone_nodes_to_parent_failure_is_returned_to_qml(entry_point):
    result = entry_point.clone_nodes_to_parent([999], 0)

    assert result['success'] is False
    assert 'exist' in result['error']
