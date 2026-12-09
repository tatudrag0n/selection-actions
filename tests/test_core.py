import pytest

from selection_actions.core import (
    build_gtx_url,
    build_search_url,
    build_translate_url,
    contains_japanese,
    expand_template,
    parse_gtx_response,
    parse_gtx_response_text,
    target_language,
    truncate,
)


class TestContainsJapanese:
    def test_hiragana(self):
        assert contains_japanese("こんにちは") is True

    def test_katakana(self):
        assert contains_japanese("カタカナ") is True

    def test_kanji(self):
        assert contains_japanese("漢字") is True

    def test_mixed(self):
        assert contains_japanese("Hello 世界") is True

    def test_english_only(self):
        assert contains_japanese("hello world") is False

    def test_empty(self):
        assert contains_japanese("") is False

    def test_numbers_and_symbols(self):
        assert contains_japanese("12345 !?") is False


class TestTargetLanguage:
    def test_japanese_to_english(self):
        assert target_language("日本語の文章") == "en"

    def test_english_to_japanese(self):
        assert target_language("an English sentence") == "ja"


class TestTruncate:
    def test_short_text_unchanged(self):
        assert truncate("abc", 10) == "abc"

    def test_long_text_cut(self):
        assert truncate("abcdef", 3) == "abc"

    def test_default_limit(self):
        assert len(truncate("x" * 5000)) == 1800


class TestBuildTranslateUrl:
    def test_japanese_text_targets_english(self):
        url = build_translate_url("こんにちは")
        assert url.startswith("https://translate.google.com/?sl=auto&tl=en&op=translate&text=")
        assert "%E3%81%93" in url  # こ percent-encoded

    def test_english_text_targets_japanese(self):
        url = build_translate_url("hello")
        assert "tl=ja" in url
        assert url.endswith("text=hello")

    def test_special_chars_encoded(self):
        url = build_translate_url("a&b=c")
        assert "text=a%26b%3Dc" in url

    def test_truncation(self):
        url = build_translate_url("a" * 3000, max_len=100)
        assert url.endswith("text=" + "a" * 100)


class TestBuildSearchUrl:
    def test_basic(self):
        assert build_search_url("hello") == "https://www.google.com/search?q=hello"

    def test_space_and_ampersand_encoded(self):
        url = build_search_url("a b&c")
        assert url == "https://www.google.com/search?q=a%20b%26c"

    def test_japanese_encoded(self):
        url = build_search_url("検索")
        assert "%E6%A4%9C%E7%B4%A2" in url

    def test_truncation(self):
        url = build_search_url("b" * 5000, max_len=10)
        assert url.endswith("q=" + "b" * 10)


class TestExpandTemplate:
    def test_text_placeholder_is_quoted(self):
        out = expand_template("https://example.com/?q={text}", "a b&c")
        assert out == "https://example.com/?q=a%20b%26c"

    def test_query_placeholder_uses_plus_for_space(self):
        out = expand_template("https://example.com/?q={text:query}", "a b")
        assert out == "https://example.com/?q=a+b"

    def test_raw_placeholder_unencoded(self):
        out = expand_template("https://example.com/{text:raw}", "a b")
        assert out == "https://example.com/a b"

    def test_tl_placeholder_japanese(self):
        out = expand_template("https://example.com/{tl}", "日本語")
        assert out == "https://example.com/en"

    def test_lang_placeholder_english(self):
        out = expand_template("https://example.com/{lang}", "english")
        assert out == "https://example.com/ja"

    def test_explicit_tl_wins(self):
        out = expand_template("https://example.com/{tl}", "日本語", tl="fr")
        assert out == "https://example.com/fr"

    def test_template_without_placeholders(self):
        assert expand_template("https://example.com/", "text") == "https://example.com/"

    def test_truncation_applies(self):
        out = expand_template("{text:raw}", "x" * 100, max_len=5)
        assert out == "xxxxx"

    def test_unknown_placeholder_raises(self):
        with pytest.raises(ValueError):
            expand_template("https://example.com/{bogus}", "text")


class TestGtx:
    def test_build_url(self):
        url = build_gtx_url("hello", "ja")
        assert url.startswith(
            "https://translate.googleapis.com/translate_a/single?"
        )
        assert "client=gtx" in url
        assert "tl=ja" in url
        assert "q=hello" in url

    def test_parse_joins_segments(self):
        data = [[["こんにちは", "hello", None, None, 10], ["世界", " world"]], None, "en"]
        assert parse_gtx_response(data) == "こんにちは世界"

    def test_parse_skips_null_segments(self):
        data = [[[None, "x"], ["訳文", "y"]]]
        assert parse_gtx_response(data) == "訳文"

    def test_parse_malformed_returns_none(self):
        assert parse_gtx_response(None) is None
        assert parse_gtx_response([]) is None
        assert parse_gtx_response([[]]) is None
        assert parse_gtx_response("not a list") is None

    def test_parse_text_roundtrip(self):
        raw = '[[["訳", "orig"]], null, "en"]'
        assert parse_gtx_response_text(raw) == "訳"

    def test_parse_text_invalid_json(self):
        assert parse_gtx_response_text("{not json") is None
