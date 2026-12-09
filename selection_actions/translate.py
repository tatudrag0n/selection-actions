"""Inline translation via the unofficial Google Translate gtx endpoint.

See core.py for the details, but in short: the gtx endpoint is
UNOFFICIAL and undocumented. Any failure (network error, timeout,
rate limit, changed response shape) returns None here, and the caller
falls back to opening Google Translate in the browser.

No tkinter/pynput imports: the network call itself is plain urllib.
"""

import json
import urllib.request

from .core import build_gtx_url, parse_gtx_response, target_language

_USER_AGENT = "Mozilla/5.0 (SelectionActions; inline translate)"


def fetch_translation(text, tl=None, timeout=5.0, opener=None):
    """Best-effort inline translation. Returns the translated str or None.

    ``opener`` is injectable for testing; it must accept (request, timeout=...)
    and return a context manager whose read() yields the response body,
    like urllib.request.urlopen.
    """
    if not text or not text.strip():
        return None
    if tl is None:
        tl = target_language(text)
    url = build_gtx_url(text, tl)
    request = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    open_fn = opener if opener is not None else urllib.request.urlopen
    try:
        with open_fn(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
        data = json.loads(raw)
    except Exception:
        return None
    return parse_gtx_response(data)
