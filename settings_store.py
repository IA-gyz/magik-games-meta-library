"""JSON values in the existing QSettings store; no format or key migration."""

import json
from pathlib import Path


def read_json_setting(settings, key, fallback):
    try:
        return json.loads(settings.value(key, json.dumps(fallback)))
    except (ValueError, TypeError):
        return fallback


def write_json_setting(settings, key, value):
    settings.setValue(key, json.dumps(value))


def secure_settings_file(settings):
    """Keep the settings file owner-only; it can contain API keys and tokens.

    QSettings creates its file with the process umask (typically 0644). This
    changes permissions only — keys, formats and the storage location are unchanged.
    """
    try:
        name = settings.fileName()
        if name:
            Path(name).chmod(0o600)
    except (OSError, TypeError, ValueError):
        pass
