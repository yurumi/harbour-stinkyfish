import json
import re
import sqlite3
from pathlib import Path

import pytest

from harbour_stinkyfish.application_settings import (
    DEFAULT_SEARCH_SCOPE,
    SEARCH_SCOPES,
    default_node_type_for_new_node,
    read_application_settings,
    record_last_created_node_type,
    save_add_node_type_for_new_node,
    write_application_settings,
)
from harbour_stinkyfish.node_search import NodeSearchScope
from harbour_stinkyfish.node_types.registry import (
    NODE_TYPE_IDS,
    definition_for_type,
    node_types_with_settings,
    read_type_settings,
    write_type_settings,
)
from harbour_stinkyfish.node_types.check.schema import initialize_schema
from harbour_stinkyfish.node_types.check.settings import (
    COMPLETION_ACTIONS,
    DEFAULT_COMPLETION_ACTION,
    DEFAULT_SETTINGS,
)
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


def test_application_settings_stay_separate_and_preserve_unknown_values(tmp_path):
    settings_path = tmp_path / 'settings.json'
    settings_path.write_text(
        json.dumps({
            'application': {'future_application_option': True},
            'node_types': {'CHECK': {'completion_action_default': 'delete'}},
            'unrecognized_root': {'keep': True},
        }),
        encoding='utf-8',
    )
    store = SettingsStore(settings_path)

    store.update_application_settings({'default_search_scope': 'current_subtree'})

    assert store.read_application_settings() == (
        {
            'future_application_option': True,
            'default_search_scope': 'current_subtree',
        },
        '',
    )
    assert json.loads(settings_path.read_text(encoding='utf-8')) == {
        'application': {
            'future_application_option': True,
            'default_search_scope': 'current_subtree',
        },
        'node_types': {'CHECK': {'completion_action_default': 'delete'}},
        'unrecognized_root': {'keep': True},
    }


def test_application_search_scope_defaults_to_all_nodes_and_normalizes_invalid_value(
    tmp_path,
):
    store = SettingsStore(tmp_path / 'settings.json')

    assert read_application_settings(store) == {
        'success': True,
        'settings': {
            'default_search_scope': NodeSearchScope.ALL_NODES.value,
            'default_node_type': 'last_created',
            'save_add_node_type': 'last_created',
        },
        'warning': '',
    }

    store.update_application_settings({'default_search_scope': 'unsupported'})
    result = read_application_settings(store)

    assert result['settings']['default_search_scope'] == NodeSearchScope.ALL_NODES.value
    assert 'default_search_scope' in result['warning']


def test_application_default_node_type_defaults_to_last_created_and_normalizes_invalid(
    tmp_path,
):
    store = SettingsStore(tmp_path / 'settings.json')

    defaults = read_application_settings(store)
    assert defaults['settings']['default_node_type'] == 'last_created'

    store.update_application_settings({'default_node_type': 'unsupported'})
    result = read_application_settings(store)

    assert result['settings']['default_node_type'] == 'last_created'
    assert 'default_node_type' in result['warning']


def test_application_default_node_type_rejects_unregistered_writes(tmp_path):
    store = SettingsStore(tmp_path / 'settings.json')

    write_application_settings({'default_node_type': 'CHECK'}, store)

    assert store.read_application_settings()[0] == {
        'default_node_type': 'CHECK',
    }
    with pytest.raises(ValueError, match='must be one of'):
        write_application_settings({'default_node_type': 'unsupported'}, store)


def test_save_add_node_type_setting_defaults_normalizes_and_validates(
    tmp_path,
):
    """Check defaults, stored-value normalization, and write validation."""
    store = SettingsStore(tmp_path / 'settings.json')

    settings = read_application_settings(store)['settings']
    assert settings['save_add_node_type'] == 'last_created'

    store.update_application_settings({'save_add_node_type': 'unsupported'})
    result = read_application_settings(store)

    assert result['settings']['save_add_node_type'] == 'last_created'
    assert 'save_add_node_type' in result['warning']

    write_application_settings(
        {'save_add_node_type': 'general_default'}, store
    )
    saved_settings = store.read_application_settings()[0]
    assert saved_settings['save_add_node_type'] == 'general_default'
    with pytest.raises(ValueError, match='must be one of'):
        write_application_settings({'save_add_node_type': 'NOTE'}, store)


def test_save_add_node_type_resolves_last_created_or_general_default(tmp_path):
    """Resolve Last created directly and delegate general-default mode."""
    store = SettingsStore(tmp_path / 'settings.json')
    record_last_created_node_type('CHECK', store)

    assert save_add_node_type_for_new_node(store) == 'CHECK'

    write_application_settings({'default_node_type': 'TODO'}, store)
    assert save_add_node_type_for_new_node(store) == 'CHECK'

    write_application_settings({
        'default_node_type': 'TODO',
        'save_add_node_type': 'general_default',
    }, store)
    assert save_add_node_type_for_new_node(store) == 'TODO'

    write_application_settings({'default_node_type': 'last_created'}, store)
    assert save_add_node_type_for_new_node(store) == 'CHECK'


def test_last_created_node_type_persists_and_fixed_preference_takes_precedence(
    tmp_path,
):
    settings_path = tmp_path / 'settings.json'
    store = SettingsStore(settings_path)

    assert default_node_type_for_new_node(store) == 'NOTE'
    record_last_created_node_type('CHECK', store)
    reloaded_store = SettingsStore(settings_path)

    assert default_node_type_for_new_node(reloaded_store) == 'CHECK'

    write_application_settings({'default_node_type': 'TODO'}, reloaded_store)

    assert default_node_type_for_new_node(SettingsStore(settings_path)) == 'TODO'


def test_unregistered_last_created_node_type_falls_back_to_note(tmp_path):
    store = SettingsStore(tmp_path / 'settings.json')
    store.update_application_settings({'last_created_node_type': 'REMOVED_TYPE'})

    assert default_node_type_for_new_node(store) == 'NOTE'


def test_application_search_scope_rejects_invalid_writes(tmp_path):
    store = SettingsStore(tmp_path / 'settings.json')

    write_application_settings(
        {'default_search_scope': NodeSearchScope.CURRENT_SUBTREE.value}, store
    )

    assert store.read_application_settings()[0] == {
        'default_search_scope': NodeSearchScope.CURRENT_SUBTREE.value,
    }
    with pytest.raises(ValueError, match='must be one of'):
        write_application_settings({'default_search_scope': 'unsupported'}, store)


def test_search_scope_values_and_ui_order_match_python_contract():
    qml_root = Path(__file__).resolve().parents[2] / 'qml'
    scope_source = (qml_root / 'application-settings/SearchScope.js').read_text(
        encoding='utf-8',
    )
    values_match = re.search(r'var values = \[([^]]+)\]', scope_source)
    assert values_match is not None
    qml_constants = dict(re.findall(r'var ([A-Z_]+) = "([a-z_]+)"', scope_source))
    qml_value_names = re.findall(r'[A-Z_]+', values_match.group(1))
    qml_values = tuple(qml_constants[name] for name in qml_value_names)

    labels = ('All nodes', 'Current subtree', 'Current level')
    search_page_source = (qml_root / 'pages/NodeSearchPage.qml').read_text(
        encoding='utf-8',
    )
    settings_source = (
        qml_root / 'application-settings/ApplicationSettings.qml'
    ).read_text(encoding='utf-8')
    settings_page_source = (qml_root / 'pages/SettingsPage.qml').read_text(
        encoding='utf-8',
    )
    menu_pattern = r'MenuItem\s*\{\s*text:\s*qsTr\("([^"]+)"\)\s*\}'
    selector_pattern = r'id:\s*scopeCombo[\s\S]*?onCurrentIndexChanged'
    search_selector = re.search(selector_pattern, search_page_source)
    settings_selector = re.search(selector_pattern, settings_source)
    assert search_selector is not None
    assert settings_selector is not None
    search_labels = tuple(re.findall(menu_pattern, search_selector.group()))
    settings_labels = tuple(re.findall(menu_pattern, settings_selector.group()))

    assert qml_values == SEARCH_SCOPES
    assert DEFAULT_SEARCH_SCOPE == 'all_nodes'
    assert search_labels == labels
    assert settings_labels == labels
    assert 'SearchScope.values' in search_page_source
    assert 'Component.onCompleted: loadDefaultSearchScope()' in search_page_source
    assert 'appWindow.readApplicationSettings()' in search_page_source
    assert '"scope": searchScopes[selectedSearchScopeIndex]' in search_page_source
    assert 'appWindow.writeApplicationSettings(updatedSettings)' in settings_source
    assert 'lastSavedScope' not in settings_source
    assert re.search(r'^\s*Page\s*\{', settings_page_source, re.MULTILINE)
    assert 'PageHeader {' in settings_page_source
    assert 'DialogHeader {' not in settings_page_source
    assert 'IconButton {' not in settings_page_source
    assert 'doneButton' not in settings_page_source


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


def test_default_node_type_ui_uses_registered_types_and_resolved_default():
    qml_root = Path(__file__).resolve().parents[2] / 'qml'
    settings_source = (
        qml_root / 'application-settings/ApplicationSettings.qml'
    ).read_text(encoding='utf-8')
    add_node_source = (qml_root / 'pages/AddNodePage.qml').read_text(
        encoding='utf-8',
    )
    node_page_source = (qml_root / 'pages/NodePage.qml').read_text(
        encoding='utf-8',
    )
    application_source = (qml_root / 'harbour-stinkyfish.qml').read_text(
        encoding='utf-8',
    )

    assert 'MenuItem { text: qsTr("Last created") }' in settings_source
    assert 'model: NodeTypeRegistry.nodeTypeDefinitions' in settings_source
    assert 'modelData.label' in settings_source
    assert 'default_node_type' in settings_source
    assert 'writeApplicationSettings(updatedSettings)' in settings_source
    assert 'save_add_node_type' in settings_source
    assert 'selectedSaveAddNodeType()' in settings_source
    assert 'saveSaveAddNodeType()' in settings_source
    assert 'Use general default' in settings_source
    assert 'initialTypeIndex: -1' in add_node_source
    assert 'appWindow.getDefaultNodeType()' in add_node_source
    assert 'appWindow.getSaveAddNodeType()' in add_node_source
    assert 'result.warning' in add_node_source
    assert add_node_source.count(
        "'initialTypeIndex': nextNodeTypeIndex()"
    ) == 2
    assert node_page_source.count('AddNodePage.qml') == 2
    assert "'get_default_node_type'" in application_source
    assert "'get_save_add_node_type'" in application_source


def test_save_add_child_continues_under_the_created_node():
    project_root = Path(__file__).resolve().parents[2]
    add_node_source = (
        project_root / 'qml/pages/AddNodePage.qml'
    ).read_text(encoding='utf-8')
    child_flow = add_node_source.split('function createChild() {', 1)[1].split(
        'function loadInitialType()',
        1,
    )[0]

    assert 'var result = createNode()' in child_flow
    assert 'if (!result)' in child_flow
    assert "pageStack.replace(Qt.resolvedUrl('NodePage.qml')" in child_flow
    assert "'parentNodeId': result.node_id" in child_flow
    assert "pageStack.push(Qt.resolvedUrl('AddNodePage.qml')" in child_flow
    assert "'parentNodeTitle': titleField.text" in child_flow
    assert "'initialTypeIndex': nextNodeTypeIndex()" in child_flow
    assert "'showParentContext': true" in child_flow
    assert 'originNodePage.parentNodeId' not in child_flow


def test_add_node_actions_share_a_row_and_include_parent_in_child_title():
    project_root = Path(__file__).resolve().parents[2]
    add_node_source = (
        project_root / 'qml/pages/AddNodePage.qml'
    ).read_text(encoding='utf-8')
    translation_source = (
        project_root / 'translations/harbour-stinkyfish-de.ts'
    ).read_text(encoding='utf-8')

    assert 'Row {' in add_node_source
    assert "text: qsTr('Save + Add Sibling')" in add_node_source
    assert "text: qsTr('Save + Add Child')" in add_node_source
    assert add_node_source.count('enabled: addNodeDialog.canAccept') == 2
    assert "qsTr('New node (%1)').arg(addNodeDialog.parentNodeTitle)" in add_node_source
    assert "text: addNodeDialog.showParentContext" in add_node_source
    assert 'wrapMode: Text.NoWrap' in add_node_source
    assert 'elide: Text.ElideRight' in add_node_source
    assert "'Parent: %1'" not in add_node_source
    assert '<source>Save + Add Child</source>' in translation_source
    assert '<source>New node (%1)</source>' in translation_source


def test_check_completion_action_contract_matches_python_sql_and_qml():
    check_root = Path(__file__).resolve().parents[2] / 'qml/node-types/check'
    action_source = (check_root / 'CheckCompletionAction.js').read_text(
        encoding='utf-8',
    )
    qml_constants = dict(
        re.findall(r'var (\w+) = "([a-z_]+)"', action_source)
    )
    qml_actions = tuple(
        qml_constants[name]
        for name in ('KEEP_IN_PLACE', 'MOVE_TO_END', 'DELETE')
    )
    values_match = re.search(r'var values = \[([^\]]+)\]', action_source)
    assert values_match is not None
    qml_value_names = re.findall(r'[A-Z_]+', values_match.group(1))

    assert COMPLETION_ACTIONS == ('keep', 'move_to_end', 'delete')
    assert qml_actions == COMPLETION_ACTIONS
    assert tuple(
        qml_constants[name] for name in qml_value_names
    ) == COMPLETION_ACTIONS
    default_match = re.search(r'var DEFAULT = (\w+)', action_source)
    assert default_match is not None
    assert qml_constants[default_match.group(1)] == DEFAULT_COMPLETION_ACTION
    assert DEFAULT_SETTINGS['completion_action_default'] == 'delete'
    assert DEFAULT_COMPLETION_ACTION == 'delete'

    with sqlite3.connect(':memory:') as connection:
        initialize_schema(connection)
        check_schema = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' "
            "AND name = 'NodeDataCheck'"
        ).fetchone()[0]
    sql_actions_match = re.search(
        r'CHECK\s*\(completion_action IN \(([^)]*)\)\)', check_schema,
    )
    sql_default_match = re.search(
        r"completion_action TEXT NOT NULL DEFAULT '([^']+)'", check_schema,
    )
    assert sql_actions_match is not None
    assert sql_default_match is not None
    assert tuple(re.findall(r"'([^']+)'", sql_actions_match.group(1))) == (
        COMPLETION_ACTIONS
    )
    assert sql_default_match.group(1) == DEFAULT_COMPLETION_ACTION

    selector_sources = [
        (check_root / 'CheckForm.qml').read_text(encoding='utf-8'),
        (check_root / 'CheckSettings.qml').read_text(encoding='utf-8'),
    ]
    assert all(
        'CheckCompletionActionComboBox {' in source
        and 'MenuItem {' not in source
        and 'CheckCompletionAction.DEFAULT' in source
        for source in selector_sources
    )
    selector_source = (
        check_root / 'CheckCompletionActionComboBox.qml'
    ).read_text(encoding='utf-8')
    menu_labels = tuple(
        re.findall(r'MenuItem \{ text: qsTr\("([^"]+)"\) \}', selector_source)
    )
    assert menu_labels == ('Keep in place', 'Move to end', 'Delete')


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
