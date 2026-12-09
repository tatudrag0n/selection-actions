import json

from selection_actions.config import (
    DEFAULT_CONFIG,
    default_config,
    is_excluded,
    load_config,
    merge_config,
)


class TestDefaults:
    def test_default_values(self):
        cfg = default_config()
        assert cfg["drag_threshold_px"] == 25
        assert cfg["capture_timeout_sec"] == 0.35
        assert cfg["popup_ttl_sec"] == 20
        assert cfg["max_url_text"] == 1800
        assert cfg["inline_translate"] is True
        assert cfg["excluded_processes"] == []
        assert cfg["custom_actions"] == []

    def test_default_config_returns_a_copy(self):
        cfg = default_config()
        cfg["custom_actions"].append({"name": "x", "url": "y"})
        assert default_config()["custom_actions"] == []
        assert DEFAULT_CONFIG["custom_actions"] == []

    def test_load_without_path(self):
        assert load_config(None) == default_config()

    def test_load_missing_file(self, tmp_path):
        assert load_config(str(tmp_path / "nope.json")) == default_config()


class TestMerging:
    def test_partial_override(self):
        cfg = merge_config({"drag_threshold_px": 40, "popup_ttl_sec": 5})
        assert cfg["drag_threshold_px"] == 40
        assert cfg["popup_ttl_sec"] == 5
        # untouched keys keep defaults
        assert cfg["max_url_text"] == 1800

    def test_unknown_keys_ignored(self):
        cfg = merge_config({"no_such_key": 123})
        assert "no_such_key" not in cfg
        assert cfg == default_config()

    def test_non_dict_raw(self):
        assert merge_config([1, 2, 3]) == default_config()
        assert merge_config("junk") == default_config()
        assert merge_config(None) == default_config()

    def test_invalid_numbers_fall_back(self):
        cfg = merge_config(
            {
                "drag_threshold_px": "wide",
                "capture_timeout_sec": -1,
                "popup_ttl_sec": 0,
                "max_url_text": True,  # bool must not pass as int
            }
        )
        assert cfg["drag_threshold_px"] == 25
        assert cfg["capture_timeout_sec"] == 0.35
        assert cfg["popup_ttl_sec"] == 20
        assert cfg["max_url_text"] == 1800

    def test_inline_translate_must_be_bool(self):
        assert merge_config({"inline_translate": False})["inline_translate"] is False
        assert merge_config({"inline_translate": "no"})["inline_translate"] is True

    def test_load_from_file(self, tmp_path):
        path = tmp_path / "config.json"
        path.write_text(json.dumps({"drag_threshold_px": 99}), encoding="utf-8")
        assert load_config(str(path))["drag_threshold_px"] == 99

    def test_load_broken_json(self, tmp_path):
        path = tmp_path / "config.json"
        path.write_text("{broken json", encoding="utf-8")
        assert load_config(str(path)) == default_config()


class TestCustomActions:
    def test_valid_actions_kept(self):
        cfg = merge_config(
            {
                "custom_actions": [
                    {"name": "DeepL", "url": "https://www.deepl.com/translator#auto/{tl}/{text}"},
                ]
            }
        )
        assert cfg["custom_actions"] == [
            {"name": "DeepL", "url": "https://www.deepl.com/translator#auto/{tl}/{text}"}
        ]

    def test_invalid_actions_dropped(self):
        cfg = merge_config(
            {
                "custom_actions": [
                    {"name": "", "url": "https://example.com/"},
                    {"name": "NoURL"},
                    {"url": "https://example.com/"},
                    "not-a-dict",
                    {"name": "OK", "url": "https://example.com/{text}"},
                ]
            }
        )
        assert cfg["custom_actions"] == [
            {"name": "OK", "url": "https://example.com/{text}"}
        ]

    def test_non_list_actions(self):
        assert merge_config({"custom_actions": "nope"})["custom_actions"] == []


class TestExcludedProcesses:
    def test_exact_match(self):
        assert is_excluded("WindowsTerminal.exe", ["WindowsTerminal.exe"]) is True

    def test_case_insensitive(self):
        assert is_excluded("windowsterminal.exe", ["WindowsTerminal.exe"]) is True

    def test_exe_suffix_optional_on_either_side(self):
        assert is_excluded("notepad.exe", ["notepad"]) is True
        assert is_excluded("notepad", ["notepad.exe"]) is True

    def test_no_match(self):
        assert is_excluded("chrome.exe", ["WindowsTerminal.exe"]) is False

    def test_empty_inputs(self):
        assert is_excluded(None, ["x.exe"]) is False
        assert is_excluded("", ["x.exe"]) is False
        assert is_excluded("x.exe", []) is False
        assert is_excluded("x.exe", None) is False

    def test_config_normalizes_list(self):
        cfg = merge_config({"excluded_processes": [" a.exe ", "", 42, "b.exe"]})
        assert cfg["excluded_processes"] == ["a.exe", "b.exe"]
