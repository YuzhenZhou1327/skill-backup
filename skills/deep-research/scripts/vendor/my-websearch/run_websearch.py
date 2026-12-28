"""Bootstrap for running my-websearch's websearch.py on this machine.

Three environment/data traps break the upstream script when it runs under DSH
here, and all three are handled in this file:

1. NO_PROXY contains the token "[::1]", which httpx (used by ddgs) cannot parse
   into a URL pattern, so every DDGS call dies with:
       httpx.InvalidURL: Invalid port: ':1]'
   The enclosing env block also holds duplicate NO_PROXY/no_proxy keys, so
   setting $env:NO_PROXY from PowerShell does not win; popping it from
   os.environ inside this process does.

2. stdout is GBK (codepage 936), so emitting JSON with CJK / private-use chars
   raises:
       UnicodeEncodeError: 'gbk' codec can't encode character '\ue610'
   The PowerShell launcher sets PYTHONIOENCODING=utf-8; this file re-asserts it.

3. Baidu (the first engine of the Chinese auto chain) injects non-results into
   the list: a "正在思考" block with an empty href, and a "大家还在搜" related-
   search block whose href starts with "/s?wd=". Both are dropped here so the
   caller gets only real hits. Set MY_WEBSEARCH_RAW=1 to keep them.

Usage: python run_websearch.py "<query>" [-n 5] [-e ddgs] [--news] [--verbose]
"""

import contextlib
import io
import json
import os
import runpy
import sys

TARGET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "websearch.py")

os.environ["PYTHONIOENCODING"] = "utf-8"

# --- trap 1: sanitize NO_PROXY (must happen before ddgs/httpx import) --------
_kept = []
for _name in ("NO_PROXY", "no_proxy"):
    _raw = os.environ.pop(_name, None)
    if _raw:
        _kept.append(_raw)

os.environ.pop("NO_PROXY", None)
os.environ.pop("no_proxy", None)

_clean = [tok for raw in _kept for tok in raw.split(",") if tok.strip() and tok.strip() != "[::1]"]
if _clean:
    _value = ",".join(_clean)
    os.environ["NO_PROXY"] = _value
    os.environ["no_proxy"] = _value

if not os.path.isfile(TARGET):
    sys.stderr.write("websearch.py not found at %s\n" % TARGET)
    raise SystemExit(2)

# --- trap 3: run, then strip engine noise from the JSON on stdout ------------
_NOISE_TITLES = ("大家还在搜", "正在思考")


def _is_noise(item):
    if not isinstance(item, dict):
        return False
    href = item.get("href") or ""
    title = item.get("title") or ""
    if not href.strip():
        return True
    if href.startswith("/s?wd="):
        return True
    return any(marker in title for marker in _NOISE_TITLES)


def _clean_json(text):
    """Return (cleaned_text, dropped) or (text, 0) when it is not a JSON list."""
    try:
        payload = json.loads(text)
    except (ValueError, TypeError):
        return text, 0
    if not isinstance(payload, list):
        return text, 0
    kept = [item for item in payload if not _is_noise(item)]
    dropped = len(payload) - len(kept)
    if dropped == 0:
        return text, 0
    return json.dumps(kept, ensure_ascii=False, indent=2), dropped


sys.argv = [os.path.basename(TARGET)] + sys.argv[1:]
_buffer = io.StringIO()
exit_code = 0
with contextlib.redirect_stdout(_buffer):
    try:
        runpy.run_path(TARGET, run_name="__main__")
    except SystemExit as exc:
        exit_code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)

output = _buffer.getvalue()
if os.environ.get("MY_WEBSEARCH_RAW") == "1":
    sys.stdout.write(output)
else:
    output, dropped = _clean_json(output)
    if dropped:
        sys.stderr.write("[websearch] cleaned: dropped %d noise entries\n" % dropped)
    sys.stdout.write(output)

sys.stdout.flush()
raise SystemExit(exit_code)
