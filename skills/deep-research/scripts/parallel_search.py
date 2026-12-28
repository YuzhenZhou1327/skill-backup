#!/usr/bin/env python3
"""Parallel multi-engine search with health check and auto failure redistribution.

DSH / Windows port:
  * Uses the bundled my-websearch runtime in scripts/vendor/my-websearch.
    Its bootstrap fixes the Windows NO_PROXY "[::1]" crash, GBK stdout and
    Baidu's "正在思考 / 大家还在搜" noise before websearch.py is imported.
  * Tracks the engines the bundled backend actually supports (Brave is gone).
  * Supports --news (DDGS only) and an explicit engine health probe.

Strategies:
  adaptive:   Runs all engines in parallel. On engine failure, redistributes
              that engine's queries to surviving engines.
  sequential: Tries engines in order per query, stops at first success.

Usage:
  python parallel_search.py "query1" "query2"
  python parallel_search.py --max-results 10 --mode adaptive "AI trends" "chip supply"
  python parallel_search.py --news --max-results 10 "AI regulation"
  python parallel_search.py --health-check-only
"""

import argparse, json, os, sys, time, subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse

_MIN_INTERVAL = 1.5
_last_call = 0.0
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
WEBSEARCH_SCRIPT = os.path.join(_SCRIPT_DIR, "vendor", "my-websearch", "run_websearch.py")
WEBSEARCH_ENGINES = ["ddgs", "baidu", "bing_cn", "bing_int", "so360", "yahoo"]
LOCAL_ENGINES = ["arxiv"]
ENGINES = ["ddgs", "baidu", "bing_cn", "so360", "arxiv"]
HEALTH_CHECK_QUERIES = {
    "ddgs": "technology",
    "baidu": "人工智能",
    "bing_cn": "人工智能",
    "bing_int": "technology",
    "so360": "人工智能",
    "yahoo": "technology",
}
NEWS_HEALTH_QUERY = "technology"
HEALTH_TIMEOUT_SECONDS = 30
SEARCH_TIMEOUT_SECONDS = 60


def _rate_limit():
    global _last_call
    now = time.time()
    elapsed = now - _last_call
    if elapsed < _MIN_INTERVAL:
        time.sleep(_MIN_INTERVAL - elapsed)
    _last_call = time.time()


def _backend_env():
    """Environment for the bundled launcher (it sanitizes NO_PROXY itself)."""
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["MY_WEBSEARCH_RAW"] = "0"
    return env


def _run_websearch(query, engine, max_results, news=False, timeout=SEARCH_TIMEOUT_SECONDS):
    """Run one engine through the bundled my-websearch bootstrap."""
    cmd = [sys.executable, WEBSEARCH_SCRIPT, query,
           "--max-results", str(max_results), "--engine", engine]
    if news:
        cmd.append("--news")
    return subprocess.run(
        cmd, capture_output=True, encoding="utf-8", errors="replace",
        timeout=timeout, env=_backend_env(),
    )


def _error_detail(stderr, fallback):
    """Prefer the backend's JSON error message over the launcher's traceback."""
    text = (stderr or "").strip()
    if not text:
        return fallback
    try:
        data = json.loads(text)
        if isinstance(data, dict) and data.get("error"):
            return str(data["error"])
    except (json.JSONDecodeError, TypeError):
        pass
    return text


def _check_engine(engine, news=False):
    """Quick health probe. Returns (engine, alive_bool)."""
    if engine == "arxiv":
        if news:
            return (engine, False)
        return _check_arxiv()
    if engine not in WEBSEARCH_ENGINES:
        return (engine, False)
    _rate_limit()
    try:
        probe = NEWS_HEALTH_QUERY if news else HEALTH_CHECK_QUERIES[engine]
        proc = _run_websearch(probe, engine, 1, news=news,
                              timeout=HEALTH_TIMEOUT_SECONDS)
        # Check both exit code and that results are actually returned
        if proc.returncode != 0:
            return (engine, False)
        try:
            data = json.loads(proc.stdout)
            if isinstance(data, dict) and "error" in data:
                return (engine, False)
            if isinstance(data, list) and len(data) > 0:
                return (engine, True)
        except json.JSONDecodeError:
            pass
        return (engine, False)
    except Exception:
        return (engine, False)


# ── arXiv engine ──────────────────────────────────────────
_ARXIV_INTERVAL = 10.0
_arxiv_last_call = 0.0


def _arxiv_rate_limit():
    """Rate limiter for arXiv API (~1 req/3s)."""
    global _arxiv_last_call
    now = time.time()
    elapsed = now - _arxiv_last_call
    if elapsed < _ARXIV_INTERVAL:
        time.sleep(_ARXIV_INTERVAL - elapsed)
    _arxiv_last_call = time.time()


def _check_arxiv():
    """Lightweight health check — just verify host is reachable, don't hit API.
    Avoids triggering arXiv's strict rate limit (429) before actual search."""
    import urllib.request
    try:
        req = urllib.request.Request("https://export.arxiv.org",
                                     headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return ("arxiv", resp.status == 200)
    except Exception:
        return ("arxiv", False)


def _search_arxiv(query, max_results):
    """Search arXiv API via Atom XML. Returns list of {title,url,snippet} or {\"error\":...}."""
    import urllib.request
    import xml.etree.ElementTree as ET
    import urllib.parse
    import time as _time
    ns = {"a": "http://www.w3.org/2005/Atom"}

    encoded = urllib.parse.quote(query)
    url = (f"https://export.arxiv.org/api/query?search_query=all:{encoded}"
           f"&max_results={max_results}&sortBy=relevance&sortOrder=descending")
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    })

    for attempt in range(2):
        try:
            _arxiv_rate_limit()
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            root = ET.fromstring(data)
            items = []
            for entry in root.findall("a:entry", ns):
                title = entry.find("a:title", ns).text.strip().replace("\n", " ")
                raw_id = entry.find("a:id", ns).text.strip()
                arxiv_id = raw_id.split("/abs/")[-1].split("v")[0]
                summary = entry.find("a:summary", ns).text.strip().replace("\n", " ")
                authors = ", ".join(
                    a.find("a:name", ns).text for a in entry.findall("a:author", ns)
                )
                published = entry.find("a:published", ns).text[:10]
                items.append({
                    "title": title,
                    "url": f"https://arxiv.org/abs/{arxiv_id}",
                    "snippet": f"[arXiv:{arxiv_id}] {authors} ({published}) — {summary[:500]}",
                })
            return items
        except Exception as e:
            if attempt == 0:
                is_429 = isinstance(e, urllib.request.HTTPError) and e.code == 429
                _time.sleep(10 if is_429 else 5)
                continue
            return {"error": f"arxiv failed: {e}"}


def health_check(engines=None, news=False):
    """Parallel health check on all engines. Returns {engine: alive_bool}."""
    if engines is None:
        engines = list(ENGINES)
    with ThreadPoolExecutor(max_workers=len(engines)) as ex:
        futures = {ex.submit(_check_engine, e, news): e for e in engines}
        status = {}
        for f in as_completed(futures):
            eng, alive = f.result()
            status[eng] = alive
    return status


def _search_one(query, engine, max_results, news=False):
    """Run single search. Returns (engine, query, items_list_or_error_dict)."""
    if engine == "arxiv":
        if news:
            return (engine, query, {"error": "arxiv does not support --news"})
        return (engine, query, _search_arxiv(query, max_results))
    if engine not in WEBSEARCH_ENGINES:
        return (engine, query, {"error": f"unsupported engine: {engine}"})
    _rate_limit()
    try:
        proc = _run_websearch(query, engine, max_results, news=news)
        if proc.returncode != 0:
            return (engine, query, {"error": _error_detail(proc.stderr, f"non-zero exit {proc.returncode}")})
        data = json.loads(proc.stdout)
        if isinstance(data, dict) and "error" in data:
            return (engine, query, {"error": data["error"]})
        items = []
        for item in (data if isinstance(data, list) else []):
            items.append({
                "title": item.get("title", ""),
                "url": item.get("href", item.get("url", "")),
                "snippet": item.get("body", item.get("snippet", "")),
            })
        if not items:
            return (engine, query, {"error": f"{engine} returned no results"})
        return (engine, query, items)
    except Exception as e:
        return (engine, query, {"error": str(e)})


def _normalize_url(url):
    """Normalize URL for dedup."""
    try:
        p = urlparse(url)
        return f"{p.scheme}://{p.netloc}{p.path}".rstrip("/").lower()
    except Exception:
        return url.lower()


def _has_chinese(text):
    """Return True when the query contains CJK characters."""
    return any("\u4e00" <= ch <= "\u9fff" or "\u3400" <= ch <= "\u4dbf" for ch in text)


def _engine_order_for(query, engines):
    """Prefer Chinese engines for CJK queries and English engines otherwise."""
    if _has_chinese(query):
        preferred = ["baidu", "bing_cn", "so360", "ddgs", "bing_int", "yahoo", "arxiv"]
    else:
        preferred = ["ddgs", "bing_int", "bing_cn", "yahoo", "so360", "baidu", "arxiv"]
    return [e for e in preferred if e in engines]


def _dedup(results_by_query):
    """Remove duplicate URLs across all results. Returns (cleaned, dedup_count)."""
    seen = set()
    dedup_count = 0
    cleaned = []
    for entry in results_by_query:
        new_items = []
        for item in entry.get("items", []):
            norm = _normalize_url(item.get("url", ""))
            if norm and norm not in seen:
                seen.add(norm)
                new_items.append(item)
            elif norm:
                dedup_count += 1
        cleaned.append({
            "query": entry["query"],
            "engine": entry["engine"],
            "items": new_items,
        })
    return cleaned, dedup_count


def search_adaptive(queries, max_results=8, engines=None, news=False):
    """Parallel multi-engine search with failure redistribution."""
    if engines is None:
        engines = list(ENGINES)

    started = time.time()
    engine_status = health_check(engines, news=news)
    alive = [e for e in engines if engine_status.get(e, False)]

    if not alive:
        return {
            "error": "No search engines available",
            "engine_status": engine_status,
            "queries": list(queries),
            "results": [],
            "dedup_removed": 0,
            "total_results": 0,
            "took_seconds": round(time.time() - started, 1),
        }

    # Round-robin distribution across alive engines
    assignments = {e: [] for e in alive}
    for i, q in enumerate(queries):
        eng = alive[i % len(alive)]
        assignments[eng].append(q)

    # Parallel execution
    redistributions = []
    raw_results = []

    with ThreadPoolExecutor(max_workers=len(alive) * len(queries)) as ex:
        futures = {}
        for eng, qlist in assignments.items():
            for q in qlist:
                futures[ex.submit(_search_one, q, eng, max_results, news)] = (eng, q)

        for f in as_completed(futures):
            eng, query, result = f.result()
            if isinstance(result, dict) and "error" in result:
                # Engine failed — redistribute to another alive engine
                others = [e for e in alive if e != eng]
                if others:
                    new_eng = others[0]
                    redistributions.append({
                        "failed_engine": eng,
                        "query": query,
                        "reassigned_to": new_eng,
                        "reason": result["error"],
                    })
                    _, _, retry = _search_one(query, new_eng, max_results, news=news)
                    if isinstance(retry, list):
                        raw_results.append({"query": query, "engine": new_eng, "items": retry})
                    else:
                        raw_results.append({
                            "query": query, "engine": new_eng,
                            "items": [],
                            "error": retry.get("error", "retry failed"),
                        })
                else:
                    raw_results.append({
                        "query": query, "engine": eng,
                        "items": [],
                        "error": result["error"],
                    })
            else:
                raw_results.append({"query": query, "engine": eng, "items": result})

    raw_results, dedup_count = _dedup(raw_results)
    total = sum(len(r.get("items", [])) for r in raw_results)

    return {
        "queries": list(queries),
        "engine_status": engine_status,
        "alive_engines": alive,
        "redistributions": redistributions,
        "results": raw_results,
        "dedup_removed": dedup_count,
        "total_results": total,
        "took_seconds": round(time.time() - started, 1),
    }


def search_sequential(queries, max_results=8, engines=None, news=False):
    """Per-query: try engines in order, stop at first success."""
    if engines is None:
        engines = list(ENGINES)

    started = time.time()
    engine_status = health_check(engines, news=news)
    raw_results = []

    for q in queries:
        found = False
        for eng in _engine_order_for(q, engines):
            if not engine_status.get(eng, False):
                continue
            _, _, result = _search_one(q, eng, max_results, news=news)
            if isinstance(result, list) and result:
                raw_results.append({"query": q, "engine": eng, "items": result})
                found = True
                break
        if not found:
            raw_results.append({"query": q, "engine": "none", "items": [], "error": "all engines failed"})

    raw_results, dedup_count = _dedup(raw_results)
    total = sum(len(r.get("items", [])) for r in raw_results)

    return {
        "queries": list(queries),
        "engine_status": engine_status,
        "results": raw_results,
        "dedup_removed": dedup_count,
        "total_results": total,
        "took_seconds": round(time.time() - started, 1),
    }


def main():
    parser = argparse.ArgumentParser(description="Parallel multi-engine search")
    parser.add_argument("queries", nargs="*", help="Search queries")
    parser.add_argument("-n", "--max-results", type=int, default=8)
    parser.add_argument("-m", "--mode", default="adaptive",
                        choices=["adaptive", "sequential"])
    parser.add_argument("--engines", default=",".join(ENGINES),
                        help="Comma-separated engines: " + ", ".join(WEBSEARCH_ENGINES + LOCAL_ENGINES))
    parser.add_argument("--news", action="store_true",
                        help="News search (DDGS only; other engines are ignored)")
    parser.add_argument("--health-check-only", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    def log(msg):
        if args.verbose:
            print(f"[deep-research] {msg}", file=sys.stderr)

    engines = [e.strip() for e in args.engines.split(",") if e.strip()]
    known = set(WEBSEARCH_ENGINES + LOCAL_ENGINES)
    unknown = [e for e in engines if e not in known]
    if unknown:
        parser.error("unsupported engine(s): " + ", ".join(unknown)
                     + "; available: " + ", ".join(WEBSEARCH_ENGINES + LOCAL_ENGINES))
    if args.news and engines != ["ddgs"]:
        print("[deep-research] --news only supports ddgs; ignoring: "
              + ", ".join(e for e in engines if e != "ddgs"), file=sys.stderr)
        engines = ["ddgs"]
    if args.max_results < 1:
        parser.error("--max-results must be >= 1")

    if args.health_check_only:
        status = health_check(engines, news=args.news)
        print(json.dumps({"engine_status": status}, ensure_ascii=False, indent=2))
        return

    if not args.queries:
        print(json.dumps({"error": "At least one query required"}, ensure_ascii=False))
        sys.exit(1)

    log(f"Queries: {args.queries}")
    log(f"Mode: {args.mode}, Engines: {engines}, News: {args.news}")

    if args.mode == "adaptive":
        result = search_adaptive(args.queries, args.max_results, engines, news=args.news)
    else:
        result = search_sequential(args.queries, args.max_results, engines, news=args.news)

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
