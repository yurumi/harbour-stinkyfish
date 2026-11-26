from pathlib import Path


def test_completed_manual_todo_uses_remorse_and_resets_progress_when_canceled():
    qml_root = Path(__file__).resolve().parents[2] / 'qml'
    todo_source = (qml_root / 'node-types/todo/TodoRowContent.qml').read_text(
        encoding='utf-8',
    )
    row_source = (qml_root / 'delegates/NodeRow.qml').read_text(
        encoding='utf-8',
    )

    assert 'if (progress >= 1)' in todo_source
    assert todo_source.index('if (progress >= 1)') < todo_source.index(
        'var next = nextManualProgress()'
    )
    assert 'deleteRemorse.execute(' in todo_source
    assert 'signal deleteRequested()' in todo_source
    assert 'onCanceled: content.resetProgressAfterCanceledDeletion()' in todo_source
    assert 'appWindow.updateTodo(' in todo_source
    assert 'manualProgress = 0' in todo_source
    assert 'onDeleteRequested: row.deleteRequested()' in row_source
