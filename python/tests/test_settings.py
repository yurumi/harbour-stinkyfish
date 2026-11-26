import json
from pathlib import Path
import re

import pytest

from harbour_stinkyfish.node_types.registry import (
    NODE_TYPE_IDS,
    definition_for_type,
    node_types_with_settings,
    read_type_settings,
    write_type_settings,
)
from harbour_stinkyfish.node_types.check.settings import COMPLETION_ACTIONS
from harbour_stinkyfish.settings_store import SettingsStore


def test_settings_store_reads_and_writes_namespaced_json(tmp_path):
    settings_path = tmp_path / 'settings.json'
    store = SettingsStore(settings_path)

    assert store.read_namespace('CHECK') == ({}, '')
    store.update_namespace('CHECK', {'completion_action_default': 'delete'})

    assert store.read_namespace('CHECK') == (
        {'completion_action_default': 'delete'},
        '',
    )
    assert json.loads(settings_path.read_text(encoding='utf-8')) == {
        'node_types': {
            'CHECK': {'completion_action_default': 'delete'},
        },
    }


def test_settings_store_preserves_other_and_unknown_values(tmp_path):
    settings_path = tmp_path / 'settings.json'
    settings_path.write_text(
        json.dumps({
            'unrecognized_root': {'keep': True},
            'node_types': {
                'CHECK': {'future_check_option': 'keep'},
                'FUTURE_TYPE': {'preference': 7},
            },
        }),
        encoding='utf-8',
    )

    SettingsStore(settings_path).update_namespace(
        'CHECK', {'completion_action_default': 'keep'},
    )

    assert json.loads(settings_path.read_text(encoding='utf-8')) == {
        'unrecognized_root': {'keep': True},
        'node_types': {
            'CHECK': {
                'future_check_option': 'keep',
                'completion_action_default': 'keep',
            },
            'FUTURE_TYPE': {'preference': 7},
        },
    }


def test_type_settings_use_defaults_and_report_invalid_values(tmp_path):
    store = SettingsStore(tmp_path / 'settings.json')
    store.update_namespace('CHECK', {
        'completion_action_default': 'unsupported',
    })

    result = read_type_settings('CHECK', store)

    assert result['success'] is True
    assert result['settings'] == {
        'completion_action_default': 'delete',
    }
    assert 'completion_action_default' in result['warning']


def test_malformed_settings_use_defaults_and_explicit_save_repairs_file(tmp_path):
    settings_path = tmp_path / 'settings.json'
    settings_path.write_text('{not-json', encoding='utf-8')
    store = SettingsStore(settings_path)

    result = read_type_settings('CHECK', store)

    assert result['success'] is True
    assert result['settings'] == {
        'completion_action_default': 'delete',
    }
    assert 'Could not read settings' in result['warning']

    write_type_settings('CHECK', {'completion_action_default': 'keep'}, store)

    assert json.loads(settings_path.read_text(encoding='utf-8')) == {
        'node_types': {'CHECK': {'completion_action_default': 'keep'}},
    }


def test_check_settings_validate_known_keys_but_allow_future_keys(tmp_path):
    store = SettingsStore(tmp_path / 'settings.json')
    store.update_namespace('CHECK', {
        'auto_delete_default': False,
        'move_to_end_default': True,
    })

    write_type_settings('CHECK', {
        'completion_action_default': 'move_to_end',
        'future_check_option': {'enabled': True},
    }, store)

    assert store.read_namespace('CHECK')[0] == {
        'auto_delete_default': False,
        'move_to_end_default': True,
        'completion_action_default': 'move_to_end',
        'future_check_option': {'enabled': True},
    }
    with pytest.raises(ValueError, match='must be one of'):
        write_type_settings(
            'CHECK', {'completion_action_default': 'unsupported'}, store
        )


def test_old_check_preferences_are_ignored_not_mapped(tmp_path):
    store = SettingsStore(tmp_path / 'settings.json')
    store.update_namespace('CHECK', {
        'auto_delete_default': False,
        'move_to_end_default': True,
    })

    result = read_type_settings('CHECK', store)

    assert result['settings'] == {
        'auto_delete_default': False,
        'move_to_end_default': True,
        'completion_action_default': 'delete',
    }

    write_type_settings('CHECK', {'completion_action_default': 'keep'}, store)

    assert store.read_namespace('CHECK')[0] == {
        'auto_delete_default': False,
        'move_to_end_default': True,
        'completion_action_default': 'keep',
    }


def test_settings_are_only_exposed_for_registered_types_with_settings(tmp_path):
    store = SettingsStore(tmp_path / 'settings.json')

    assert [definition.type_id for definition in node_types_with_settings()] == ['CHECK']
    with pytest.raises(ValueError, match='Unregistered node type'):
        definition_for_type('FUTURE_TYPE')
    with pytest.raises(ValueError, match='has no settings'):
        read_type_settings('NOTE', store)


def test_python_and_qml_node_type_catalogs_match():
    qml_root = Path(__file__).resolve().parents[2] / 'qml'
    registry_path = qml_root / 'js/NodeTypeRegistry.js'
    source = registry_path.read_text(encoding='utf-8')
    qml_type_ids = tuple(re.findall(r'"type"\s*:\s*"([A-Z]+)"', source))
    component_paths = re.findall(
        r'"(?:formComponent|rowContentComponent|settingsComponent)"\s*:\s*"([^"]+)"',
        source,
    )

    assert qml_type_ids == NODE_TYPE_IDS
    assert all(
        (qml_root / component_path).is_file()
        for component_path in component_paths
    )


def test_python_and_qml_check_completion_actions_match():
    qml_path = (
        Path(__file__).resolve().parents[2]
        / 'qml/node-types/check/CheckCompletionAction.js'
    )
    source = qml_path.read_text(encoding='utf-8')
    qml_actions = tuple(re.findall(r'var \w+ = "([a-z_]+)"', source))

    assert qml_actions == COMPLETION_ACTIONS


def test_check_settings_label_matches_check_form():
    qml_root = Path(__file__).resolve().parents[2] / 'qml'
    label_pattern = r'label:\s*qsTr\("([^"]+)"\)'
    form_label = re.search(
        label_pattern,
        (qml_root / 'node-types/check/CheckForm.qml').read_text(encoding='utf-8'),
    )
    settings_label = re.search(
        label_pattern,
        (qml_root / 'node-types/check/CheckSettings.qml').read_text(encoding='utf-8'),
    )

    assert form_label is not None
    assert settings_label is not None
    assert settings_label.group(1) == form_label.group(1)
