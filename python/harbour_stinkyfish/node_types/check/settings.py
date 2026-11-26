"""CHECK-wide preference defaults and value validation."""

from typing import Any, Dict, List, Tuple


KEEP_IN_PLACE = 'keep'
MOVE_TO_END = 'move_to_end'
DELETE = 'delete'
COMPLETION_ACTIONS: Tuple[str, ...] = (
    KEEP_IN_PLACE,
    MOVE_TO_END,
    DELETE,
)
OBSOLETE_SETTINGS_KEYS: Tuple[str, ...] = (
    'auto_delete_default',
    'move_to_end_default',
)
DEFAULT_SETTINGS: Dict[str, str] = {
    'completion_action_default': DELETE,
}


def normalize_settings(values: Any) -> Tuple[Dict[str, Any], List[str]]:
    """Merge stored CHECK values with defaults and report invalid known values."""
    normalized: Dict[str, Any] = dict(values) if isinstance(values, dict) else {}
    warnings: List[str] = []
    if not isinstance(values, dict):
        warnings.append('Stored CHECK settings were not an object; defaults were used.')

    key = 'completion_action_default'
    default = DEFAULT_SETTINGS[key]
    value = normalized.get(key, default)
    if not isinstance(value, str) or value not in COMPLETION_ACTIONS:
        warnings.append(f'Invalid CHECK preference "{key}"; its default was used.')
        value = default
    normalized[key] = value
    return normalized, warnings


def validate_settings_update(values: Any) -> Dict[str, Any]:
    """Validate known CHECK preferences while allowing future type-owned keys."""
    if not isinstance(values, dict):
        raise ValueError('CHECK settings must be an object')

    key = 'completion_action_default'
    if key in values and (
        not isinstance(values[key], str)
        or values[key] not in COMPLETION_ACTIONS
    ):
        choices = ', '.join(COMPLETION_ACTIONS)
        raise ValueError(f'CHECK preference "{key}" must be one of: {choices}')
    return dict(values)
