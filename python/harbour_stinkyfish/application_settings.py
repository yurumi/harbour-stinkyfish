"""Application-wide preference defaults and validation."""

from typing import Any, Dict, List, Tuple

from harbour_stinkyfish.node_search import NodeSearchScope


DEFAULT_SEARCH_SCOPE = NodeSearchScope.ALL_NODES.value
SEARCH_SCOPES: Tuple[str, ...] = (
    NodeSearchScope.ALL_NODES.value,
    NodeSearchScope.CURRENT_SUBTREE.value,
    NodeSearchScope.CURRENT_LEVEL.value,
)
DEFAULT_SETTINGS: Dict[str, str] = {
    'default_search_scope': DEFAULT_SEARCH_SCOPE,
}


def normalize_settings(values: Any) -> Tuple[Dict[str, Any], List[str]]:
    """Merge stored application preferences with defaults and report issues."""
    normalized: Dict[str, Any] = dict(values) if isinstance(values, dict) else {}
    warnings: List[str] = []
    if not isinstance(values, dict):
        warnings.append(
            'Stored application preferences were not an object; defaults were used.'
        )

    key = 'default_search_scope'
    value = normalized.get(key, DEFAULT_SETTINGS[key])
    if not isinstance(value, str) or value not in SEARCH_SCOPES:
        warnings.append(
            f'Invalid application preference "{key}"; its default was used.'
        )
        value = DEFAULT_SETTINGS[key]
    normalized[key] = value
    return normalized, warnings


def validate_settings_update(values: Any) -> Dict[str, Any]:
    """Validate known application preferences while allowing future keys."""
    if not isinstance(values, dict):
        raise ValueError('Application settings must be an object')

    key = 'default_search_scope'
    if key in values and (
        not isinstance(values[key], str) or values[key] not in SEARCH_SCOPES
    ):
        choices = ', '.join(SEARCH_SCOPES)
        raise ValueError(f'Application preference "{key}" must be one of: {choices}')
    return dict(values)


def read_application_settings(settings_store: Any) -> Dict[str, Any]:
    stored, warning = settings_store.read_application_settings()
    normalized, warnings = normalize_settings(stored)
    if warning:
        warnings.insert(0, warning)
    return {
        'success': True,
        'settings': normalized,
        'warning': ' '.join(warnings),
    }


def write_application_settings(values: Any, settings_store: Any) -> Dict[str, Any]:
    validated = validate_settings_update(values)
    settings_store.update_application_settings(validated)
    return {'success': True}
