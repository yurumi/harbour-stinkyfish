import importlib
import sys

import pytest


@pytest.fixture
def entry_point(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_DATA_HOME', str(tmp_path))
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
    assert [
        (node['id'], node['title'], node['description'], node['priority'])
        for node in entry_point.children_of(0)
    ] == [(1, 'Updated note', 'Updated description', 3)]


def test_node_delete_result_is_returned_to_qml(entry_point):
    create_result = entry_point.create_note(0, 'Delete me', '')

    delete_result = entry_point.delete_node(create_result['node_id'])

    assert delete_result == {'success': True}
    assert entry_point.children_of(0) == []
