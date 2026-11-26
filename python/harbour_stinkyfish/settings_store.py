"""Generic namespaced JSON persistence for application preferences."""

import json
import os
from pathlib import Path
from typing import Any, Dict, Tuple


def default_settings_path() -> Path:
    config_home = Path(
        os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config'
    )
    return config_home / 'harbour-stinkyfish' / 'settings.json'


class SettingsStore:
    def __init__(self, settings_path: str | Path | None = None) -> None:
        self.settings_path = Path(settings_path or default_settings_path())

    def read_namespace(self, namespace: str) -> Tuple[Dict[str, Any], str]:
        try:
            document = self._read_document()
        except (OSError, ValueError, json.JSONDecodeError) as error:
            return {}, f'Could not read settings; defaults were used: {error}'

        node_types = document.get('node_types', {})
        if not isinstance(node_types, dict):
            return {}, 'Could not read settings; node-type preferences were invalid.'
        values = node_types.get(namespace, {})
        if not isinstance(values, dict):
            return {}, f'Could not read {namespace} settings; defaults were used.'
        return dict(values), ''

    def update_namespace(
        self,
        namespace: str,
        updates: Dict[str, Any],
    ) -> None:
        try:
            document = self._read_document()
        except (OSError, ValueError, json.JSONDecodeError):
            # A user-initiated save repairs a malformed document using this namespace.
            document = {}

        node_types = document.get('node_types')
        if not isinstance(node_types, dict):
            node_types = {}
            document['node_types'] = node_types
        current_values = node_types.get(namespace)
        if not isinstance(current_values, dict):
            current_values = {}
        current_values.update(updates)
        node_types[namespace] = current_values

        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        with self.settings_path.open('w', encoding='utf-8') as settings_file:
            json.dump(document, settings_file, ensure_ascii=False, indent=2)
            settings_file.write('\n')

    def read_application_settings(self) -> Tuple[Dict[str, Any], str]:
        try:
            document = self._read_document()
        except (OSError, ValueError, json.JSONDecodeError) as error:
            return {}, f'Could not read settings; defaults were used: {error}'

        values = document.get('application', {})
        if not isinstance(values, dict):
            return {}, 'Could not read application preferences; defaults were used.'
        return dict(values), ''

    def update_application_settings(self, updates: Dict[str, Any]) -> None:
        try:
            document = self._read_document()
        except (OSError, ValueError, json.JSONDecodeError):
            document = {}

        current_values = document.get('application')
        if not isinstance(current_values, dict):
            current_values = {}
        current_values.update(updates)
        document['application'] = current_values

        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        with self.settings_path.open('w', encoding='utf-8') as settings_file:
            json.dump(document, settings_file, ensure_ascii=False, indent=2)
            settings_file.write('\n')

    def _read_document(self) -> Dict[str, Any]:
        if not self.settings_path.exists():
            return {}
        with self.settings_path.open('r', encoding='utf-8') as settings_file:
            document = json.load(settings_file)
        if not isinstance(document, dict):
            raise ValueError('settings document must be a JSON object')
        return document
