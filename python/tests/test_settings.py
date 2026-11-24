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
from harbour_stinkyfish.settings_store import SettingsStore


def test_settings_store_reads_and_writes_namespaced_json(tmp_path):
    settings_path = tmp_path / 'settings.json'
    store = SettingsStore(settings_path)

    assert store.read_namespace('CHECK') == ({}, '')
    store.update_namespace('CHECK', {'auto_delete_default': False})

    assert store.read_namespace('CHECK') == (
        {'auto_delete_default': False},
        '',
    )
    assert json.loads(settings_path.read_text(encoding='utf-8')) == {
        'node_types': {
            'CHECK': {'auto_delete_default': False},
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
        'CHECK', {'auto_delete_default': False}
    )

    assert json.loads(settings_path.read_text(encoding='utf-8')) == {
        'unrecognized_root': {'keep': True},
        'node_types': {
            'CHECK': {
                'future_check_option': 'keep',
                'auto_delete_default': False,
            },
            'FUTURE_TYPE': {'preference': 7},
        },
    }


def test_type_settings_use_defaults_and_report_invalid_values(tmp_path):
    store = SettingsStore(tmp_path / 'settings.json')
    store.update_namespace('CHECK', {
        'auto_delete_default': 'yes',
        'move_to_end_default': False,
    })

    result = read_type_settings('CHECK', store)

    assert result['success'] is True
    assert result['settings'] == {
        'auto_delete_default': True,
        'move_to_end_default': False,
    }
    assert 'auto_delete_default' in result['warning']


def test_malformed_settings_use_defaults_and_explicit_save_repairs_file(tmp_path):
    settings_path = tmp_path / 'settings.json'
    settings_path.write_text('{not-json', encoding='utf-8')
    store = SettingsStore(settings_path)

    result = read_type_settings('CHECK', store)

    assert result['success'] is True
    assert result['settings'] == {
        'auto_delete_default': True,
        'move_to_end_default': True,
    }
    assert 'Could not read settings' in result['warning']

    write_type_settings('CHECK', {'auto_delete_default': False}, store)

    assert json.loads(settings_path.read_text(encoding='utf-8')) == {
        'node_types': {'CHECK': {'auto_delete_default': False}},
    }


def test_check_settings_validate_known_keys_but_allow_future_keys(tmp_path):
    store = SettingsStore(tmp_path / 'settings.json')

    write_type_settings('CHECK', {
        'auto_delete_default': False,
        'future_check_option': {'enabled': True},
    }, store)

    assert store.read_namespace('CHECK')[0] == {
        'auto_delete_default': False,
        'future_check_option': {'enabled': True},
    }
    with pytest.raises(ValueError, match='must be a boolean'):
        write_type_settings(
            'CHECK', {'move_to_end_default': 1}, store
        )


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
