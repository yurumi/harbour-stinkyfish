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
    assert 'function activateProgressControl()' in todo_source
    assert 'signal deleteRequested()' in todo_source
    assert 'signal deletionCanceled()' in todo_source
    assert 'onDeletionCanceled: resetProgressAfterCanceledDeletion()' in todo_source
    assert 'appWindow.updateTodo(' in todo_source
    assert 'manualProgress = 0' in todo_source
    assert 'row.remorseDelete(deleteAction, timeout)' in row_source
    assert 'remorseItem.canceled.connect(onCanceled)' in row_source
    assert 'requestedContent.deleteRemorseTimeout' in row_source


def test_automatic_todo_shows_marker_and_only_deletes_when_complete():
    qml_root = Path(__file__).resolve().parents[2] / 'qml'
    todo_source = (qml_root / 'node-types/todo/TodoRowContent.qml').read_text(
        encoding='utf-8',
    )

    assert 'visible: content.isAutomatic && content.progress < 1' in todo_source
    assert 'text: "A"' in todo_source
    assert '(!content.isAutomatic || content.progress >= 1)' in todo_source


def test_canceled_automatic_todo_deletion_refreshes_calculated_progress():
    qml_root = Path(__file__).resolve().parents[2] / 'qml'
    todo_source = (qml_root / 'node-types/todo/TodoRowContent.qml').read_text(
        encoding='utf-8',
    )
    canceled_deletion = todo_source.split(
        'function resetProgressAfterCanceledDeletion()',
        maxsplit=1,
    )[1].split('function showProgressUpdateError', maxsplit=1)[0]
    automatic_reset = canceled_deletion.split(
        'if (isAutomatic)',
        maxsplit=1,
    )[1].split('var result = appWindow.updateTodo(', maxsplit=1)[0]

    assert 'manualProgress = null' in automatic_reset
    assert 'refreshRequested()' in automatic_reset
