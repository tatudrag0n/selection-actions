"""Configuration loading for Selection Actions (pure logic, no GUI imports).

Settings live in a JSON file (conventionally ``config.json`` next to the
entry script / exe). Anything missing or invalid falls back to the
defaults below, so a broken config file never prevents the app from
starting.

Keys:
    drag_threshold_px    int    drag distance (px) treated as a selection
    capture_timeout_sec  float  max wait for Ctrl+C to land in the clipboard
    popup_ttl_sec        number seconds before the popup auto-dismisses
    max_url_text         int    max characters placed into a URL
    inline_translate     bool   fetch the translation inline in the popup
    translate_timeout_sec float network timeout for the inline translation
    excluded_processes   list[str]  process names (e.g. "WindowsTerminal.exe")
                         in which the Ctrl+C capture must NOT fire
    custom_actions       list of {"name": str, "url": str-template}
                         extra popup buttons; see core.expand_template
                         for the supported placeholders
"""

import copy
import json
import os

DEFAULT_CONFIG = {
    "drag_threshold_px": 25,
    "capture_timeout_sec": 0.35,
    "popup_ttl_sec": 20,
    "max_url_text": 1800,
    "inline_translate": True,
    "translate_timeout_sec": 5.0,
    "excluded_processes": [],
    "custom_actions": [],
}

_INT_KEYS = ("drag_threshold_px", "max_url_text")
_FLOAT_KEYS = ("capture_timeout_sec", "translate_timeout_sec")
_NUMBER_KEYS = ("popup_ttl_sec",)


def default_config() -> dict:
    """Return a fresh deep copy of the default configuration."""
    return copy.deepcopy(DEFAULT_CONFIG)


def default_config_path(base_dir: str) -> str:
    """Conventional config file location: config.json inside base_dir."""
    return os.path.join(base_dir, "config.json")


def _coerce_number(value, cast, default):
    # bool is a subclass of int; never accept it as a number here.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    try:
        result = cast(value)
    except (TypeError, ValueError):
        return default
    if result <= 0:
        return default
    return result


def _normalize_str_list(value) -> list:
    if not isinstance(value, list):
        return []
    return [v.strip() for v in value if isinstance(v, str) and v.strip()]


def _normalize_actions(value) -> list:
    if not isinstance(value, list):
        return []
    actions = []
    for item in value:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        url = item.get("url")
        if (
            isinstance(name, str)
            and name.strip()
            and isinstance(url, str)
            and url.strip()
        ):
            actions.append({"name": name.strip(), "url": url.strip()})
    return actions


def merge_config(raw) -> dict:
    """Merge a raw (parsed JSON) mapping over the defaults.

    Unknown keys are ignored; invalid values fall back to defaults.
    """
    cfg = default_config()
    if not isinstance(raw, dict):
        return cfg
    for key in _INT_KEYS:
        if key in raw:
            cfg[key] = _coerce_number(raw[key], int, cfg[key])
    for key in _FLOAT_KEYS:
        if key in raw:
            cfg[key] = _coerce_number(raw[key], float, cfg[key])
    for key in _NUMBER_KEYS:
        if key in raw:
            cfg[key] = _coerce_number(raw[key], float, cfg[key])
    if isinstance(raw.get("inline_translate"), bool):
        cfg["inline_translate"] = raw["inline_translate"]
    if "excluded_processes" in raw:
        cfg["excluded_processes"] = _normalize_str_list(raw["excluded_processes"])
    if "custom_actions" in raw:
        cfg["custom_actions"] = _normalize_actions(raw["custom_actions"])
    return cfg


def load_config(path=None) -> dict:
    """Load and merge the JSON config at path; defaults on any problem."""
    if path is None:
        return default_config()
    try:
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError):
        return default_config()
    return merge_config(raw)


# ---------------------------------------------------------------------------
# Excluded processes
#
# The name matching itself is pure and testable. Obtaining the foreground
# process name is platform-specific and lives in platform_windows.py /
# platform_linux.py (dispatched from app.py as foreground_process_name);
# when the name cannot be determined it returns None and the exclusion
# simply does not apply.
# ---------------------------------------------------------------------------


def _normalize_process_name(name: str) -> str:
    normalized = name.strip().lower()
    if normalized.endswith(".exe"):
        normalized = normalized[: -len(".exe")]
    return normalized


def is_excluded(process_name, excluded_processes) -> bool:
    """Case-insensitive process-name match; a trailing ".exe" is ignored."""
    if not process_name or not excluded_processes:
        return False
    target = _normalize_process_name(process_name)
    return any(
        isinstance(entry, str) and _normalize_process_name(entry) == target
        for entry in excluded_processes
    )
