import importlib


def test_note_write_results_are_returned_to_qml(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_DATA_HOME', str(tmp_path))
    entry_point = importlib.import_module('harbour_stinkyfish.entry_point')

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
