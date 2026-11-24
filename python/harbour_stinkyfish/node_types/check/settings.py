"""CHECK-wide preference defaults and value validation."""

from typing import Any, Dict, List, Tuple


DEFAULT_SETTINGS: Dict[str, bool] = {
    'auto_delete_default': True,
    'move_to_end_default': True,
}


def normalize_settings(values: Any) -> Tuple[Dict[str, Any], List[str]]:
    """Merge stored CHECK values with defaults and report invalid known values."""
    normalized: Dict[str, Any] = dict(values) if isinstance(values, dict) else {}
    warnings: List[str] = []
    if not isinstance(values, dict):
        warnings.append('Stored CHECK settings were not an object; defaults were used.')

    for key, default in DEFAULT_SETTINGS.items():
        value = normalized.get(key, default)
        if type(value) is not bool:
            warnings.append(f'Invalid CHECK preference "{key}"; its default was used.')
            value = default
        normalized[key] = value
    return normalized, warnings


def validate_settings_update(values: Any) -> Dict[str, Any]:
    """Validate known CHECK preferences while allowing future type-owned keys."""
    if not isinstance(values, dict):
        raise ValueError('CHECK settings must be an object')

    for key in DEFAULT_SETTINGS:
        if key in values and type(values[key]) is not bool:
            raise ValueError(f'CHECK preference "{key}" must be a boolean')
    return dict(values)
