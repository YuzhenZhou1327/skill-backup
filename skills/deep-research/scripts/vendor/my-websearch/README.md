# Vendored my-websearch runtime

This directory contains the user-installed `my-websearch` backend copied into
`deep-research` so the project skill is self-contained and does not depend on
the machine-wide `~/.agents/skills/my-websearch` launcher.

- `websearch.py`: multi-engine backend (DDGS, Baidu, Bing CN/INT, So360, Yahoo).
- `run_websearch.py`: DSH/Windows bootstrap that sanitizes the invalid
  `NO_PROXY=[::1]` token, forces UTF-8 output, and drops Baidu noise entries.

`parallel_search.py` invokes `run_websearch.py` with `sys.executable`, so the
interpreter that runs the project skill must have `ddgs`, `baidusearch` and
`beautifulsoup4` installed (see `requirements.txt` at the skill root).
Local additions are limited to `parallel_search.py`'s vendored path,
engine list and CLI (`--news`, `--health-check-only`); the two backend files
are unchanged copies from `C:\Users\23653\.agents\skills\my-websearch\scripts`.
