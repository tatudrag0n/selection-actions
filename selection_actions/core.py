"""Pure logic for Selection Actions.

This module intentionally has NO dependency on tkinter or pynput so it can
be imported and unit-tested anywhere (including headless Linux CI).

Contents:
- Japanese text detection and translation direction
- Browser URL building (Google Translate / Google Search)
- Custom action URL template expansion
- URL building / response parsing for the unofficial Google Translate
  "gtx" endpoint used for inline translation
"""

import json
import re
import urllib.parse

# Default upper bound for text placed into a URL (same as the original tool).
DEFAULT_MAX_URL_TEXT = 1800

# Hiragana/Katakana block (U+3040-U+30FF) and CJK block (U+3400-U+9FFF).
# Same ranges as the original selection_actions.py regex
# "[぀-ヿ㐀-鿿]".
_JAPANESE_RE = re.compile(r"[぀-ヿ㐀-鿿]")


def contains_japanese(text: str) -> bool:
    """Return True if the text contains hiragana, katakana or kanji."""
    if not text:
        return False
    return _JAPANESE_RE.search(text) is not None


def target_language(text: str) -> str:
    """Translation direction: Japanese text -> English, anything else -> Japanese."""
    return "en" if contains_japanese(text) else "ja"


def truncate(text: str, max_len: int = DEFAULT_MAX_URL_TEXT) -> str:
    """Truncate text to at most max_len characters."""
    if max_len is None or max_len < 0:
        return text
    return text[:max_len]


def build_translate_url(text: str, max_len: int = DEFAULT_MAX_URL_TEXT) -> str:
    """Google Translate URL (source auto-detected, direction auto-switched)."""
    text = truncate(text, max_len)
    tl = target_language(text)
    return (
        "https://translate.google.com/?sl=auto&tl="
        + tl
        + "&op=translate&text="
        + urllib.parse.quote(text)
    )


def build_search_url(text: str, max_len: int = DEFAULT_MAX_URL_TEXT) -> str:
    """Google Search URL for the given text."""
    text = truncate(text, max_len)
    return "https://www.google.com/search?q=" + urllib.parse.quote(text)


# ---------------------------------------------------------------------------
# Custom action URL templates
#
# Placeholders:
#   {text}        selected text, percent-encoded (urllib.parse.quote),
#                 truncated to max_len characters
#   {text:query}  selected text, form-query encoded (quote_plus: space -> '+')
#   {text:raw}    selected text, unencoded (use only if you know the target
#                 URL tolerates raw text)
#   {tl} / {lang} target language code ("en" for Japanese text, else "ja")
#
# Unknown placeholders raise ValueError so config mistakes surface loudly
# instead of silently producing a broken URL.
# ---------------------------------------------------------------------------

_PLACEHOLDER_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*(?::[A-Za-z]+)?)\}")


def expand_template(
    template: str,
    text: str,
    max_len: int = DEFAULT_MAX_URL_TEXT,
    tl: str = None,
) -> str:
    """Expand a custom action URL template with the selected text."""
    truncated = truncate(text, max_len)
    if tl is None:
        tl = target_language(truncated)

    def _replace(match):
        key = match.group(1)
        if key == "text":
            return urllib.parse.quote(truncated)
        if key == "text:query":
            return urllib.parse.quote_plus(truncated)
        if key == "text:raw":
            return truncated
        if key in ("tl", "lang"):
            return tl
        raise ValueError("unknown placeholder: {%s}" % key)

    return _PLACEHOLDER_RE.sub(_replace, template)


# ---------------------------------------------------------------------------
# Unofficial Google Translate "gtx" endpoint (inline translation)
#
# NOTE: https://translate.googleapis.com/translate_a/single?client=gtx is
# an UNOFFICIAL, undocumented endpoint (the one the old Google Translate
# web widget used). It is not a supported Google Cloud API: it may change,
# rate-limit or disappear without notice. It is used here only as a
# best-effort inline preview; the app always keeps the "open Google
# Translate in the browser" fallback.
# ---------------------------------------------------------------------------

GTX_ENDPOINT = "https://translate.googleapis.com/translate_a/single"


def build_gtx_url(text: str, tl: str, sl: str = "auto") -> str:
    """Build the gtx endpoint URL for translating text into language tl."""
    query = urllib.parse.urlencode(
        {"client": "gtx", "sl": sl, "tl": tl, "dt": "t", "q": text}
    )
    return GTX_ENDPOINT + "?" + query


def parse_gtx_response(data):
    """Extract the translated string from a decoded gtx JSON response.

    The gtx response is a JSON array; element [0] is a list of segments,
    each segment's element [0] is a translated chunk. Returns the joined
    translation, or None if the shape is not what we expect.
    """
    if not isinstance(data, (list, tuple)) or not data:
        return None
    segments = data[0]
    if not isinstance(segments, (list, tuple)):
        return None
    parts = [
        seg[0]
        for seg in segments
        if isinstance(seg, (list, tuple)) and seg and isinstance(seg[0], str)
    ]
    if not parts:
        return None
    return "".join(parts)


def parse_gtx_response_text(raw: str):
    """Parse a raw gtx response body (JSON text) into the translated string."""
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return None
    return parse_gtx_response(data)
