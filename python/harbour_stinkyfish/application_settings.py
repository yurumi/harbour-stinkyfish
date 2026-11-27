"""Application-wide preference defaults and validation."""

from typing import Any, Dict, List, Tuple

from harbour_stinkyfish.node_search import NodeSearchScope
from harbour_stinkyfish.node_types.registry import NODE_TYPE_IDS


DEFAULT_SEARCH_SCOPE = NodeSearchScope.ALL_NODES.value
LAST_CREATED_NODE_TYPE = 'last_created'
LAST_CREATED_NODE_TYPE_KEY = 'last_created_node_type'
LAST_CREATED_NODE_TYPE_FALLBACK = 'NOTE'
DEFAULT_NODE_TYPE = LAST_CREATED_NODE_TYPE
GENERAL_DEFAULT_NODE_TYPE = 'general_default'
SAVE_ADD_NODE_TYPE_CHOICES = (
    LAST_CREATED_NODE_TYPE,
    GENERAL_DEFAULT_NODE_TYPE,
)
DEFAULT_SAVE_ADD_NODE_TYPE = LAST_CREATED_NODE_TYPE
SEARCH_SCOPES: Tuple[str, ...] = (
    NodeSearchScope.ALL_NODES.value,
    NodeSearchScope.CURRENT_SUBTREE.value,
    NodeSearchScope.CURRENT_LEVEL.value,
)
NODE_TYPE_CHOICES: Tuple[str, ...] = (LAST_CREATED_NODE_TYPE, *NODE_TYPE_IDS)
DEFAULT_SETTINGS: Dict[str, str] = {
    'default_search_scope': DEFAULT_SEARCH_SCOPE,
    'default_node_type': DEFAULT_NODE_TYPE,
    'save_add_node_type': DEFAULT_SAVE_ADD_NODE_TYPE,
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

    key = 'default_node_type'
    value = normalized.get(key, DEFAULT_SETTINGS[key])
    if not isinstance(value, str) or value not in NODE_TYPE_CHOICES:
        warnings.append(
            f'Invalid application preference "{key}"; its default was used.'
        )
        value = DEFAULT_SETTINGS[key]
    normalized[key] = value

    key = 'save_add_node_type'
    value = normalized.get(key, DEFAULT_SETTINGS[key])
    if not isinstance(value, str) or value not in SAVE_ADD_NODE_TYPE_CHOICES:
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

    key = 'default_node_type'
    if key in values and (
        not isinstance(values[key], str) or values[key] not in NODE_TYPE_CHOICES
    ):
        choices = ', '.join(NODE_TYPE_CHOICES)
        raise ValueError(f'Application preference "{key}" must be one of: {choices}')

    key = 'save_add_node_type'
    if key in values and (
        not isinstance(values[key], str)
        or values[key] not in SAVE_ADD_NODE_TYPE_CHOICES
    ):
        choices = ', '.join(SAVE_ADD_NODE_TYPE_CHOICES)
        raise ValueError(f'Application preference "{key}" must be one of: {choices}')
    return dict(values)


def default_node_type_for_new_node(settings_store: Any) -> str:
    """Resolve the configured default, using NOTE until a type was created."""
    stored, _ = settings_store.read_application_settings()
    normalized, _ = normalize_settings(stored)
    selected = normalized['default_node_type']
    if selected != LAST_CREATED_NODE_TYPE:
        return selected

    last_created = stored.get(LAST_CREATED_NODE_TYPE_KEY)
    return (
        last_created
        if last_created in NODE_TYPE_IDS
        else LAST_CREATED_NODE_TYPE_FALLBACK
    )


def save_add_node_type_for_new_node(settings_store: Any) -> str:
    """Resolve the type for a Save + Add form."""
    stored, _ = settings_store.read_application_settings()
    normalized, _ = normalize_settings(stored)
    if normalized['save_add_node_type'] == GENERAL_DEFAULT_NODE_TYPE:
        return default_node_type_for_new_node(settings_store)

    last_created = stored.get(LAST_CREATED_NODE_TYPE_KEY)
    return (
        last_created
        if last_created in NODE_TYPE_IDS
        else LAST_CREATED_NODE_TYPE_FALLBACK
    )


def record_last_created_node_type(node_type: str, settings_store: Any) -> None:
    """Remember the type of a successfully created node."""
    if node_type not in NODE_TYPE_IDS:
        raise ValueError(f'Unregistered node type: {node_type}')
    settings_store.update_application_settings({LAST_CREATED_NODE_TYPE_KEY: node_type})


def read_application_settings(settings_store: Any) -> Dict[str, Any]:
    stored, warning = settings_store.read_application_settings()
    normalized, warnings = normalize_settings(stored)
    normalized.pop(LAST_CREATED_NODE_TYPE_KEY, None)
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
