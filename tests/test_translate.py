import json

from selection_actions.translate import fetch_translation


class _FakeResponse:
    def __init__(self, body: bytes):
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _opener_returning(payload):
    def opener(request, timeout=None):
        body = json.dumps(payload).encode("utf-8")
        return _FakeResponse(body)

    return opener


def _opener_raising(request, timeout=None):
    raise OSError("network down")


class TestFetchTranslation:
    def test_success(self):
        opener = _opener_returning([[["こんにちは", "hello"]], None, "en"])
        assert fetch_translation("hello", opener=opener) == "こんにちは"

    def test_network_failure_returns_none(self):
        assert fetch_translation("hello", opener=_opener_raising) is None

    def test_empty_text_returns_none_without_calling(self):
        called = []

        def opener(request, timeout=None):
            called.append(True)
            return _FakeResponse(b"[]")

        assert fetch_translation("", opener=opener) is None
        assert fetch_translation("   ", opener=opener) is None
        assert called == []

    def test_malformed_body_returns_none(self):
        def opener(request, timeout=None):
            return _FakeResponse(b"not json at all")

        assert fetch_translation("hello", opener=opener) is None

    def test_request_url_uses_gtx_and_target_language(self):
        seen = {}

        def opener(request, timeout=None):
            seen["url"] = request.full_url
            return _FakeResponse(
                json.dumps([[["ok", "x"]]]).encode("utf-8")
            )

        fetch_translation("日本語", opener=opener)
        assert "translate.googleapis.com/translate_a/single" in seen["url"]
        assert "client=gtx" in seen["url"]
        assert "tl=en" in seen["url"]  # Japanese input -> English target
