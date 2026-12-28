#!/usr/bin/env python3
"""Free web search with multi-engine fallback and auto-failure chaining.
6 engines: DDGS → Baidu → Bing CN → So360 → Yahoo
No credits consumed. Requires: ddgs, baidusearch, beautifulsoup4."""

import argparse, json, sys, time, urllib.request, urllib.parse, re

_MIN_INTERVAL = 1.5
_last_call = 0.0

_HEADERS_POOL = [
    {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
     "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
     "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"},
    {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
     "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
     "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"},
]
_header_idx = 0

def _pick_headers():
    global _header_idx
    h = _HEADERS_POOL[_header_idx % len(_HEADERS_POOL)]
    _header_idx += 1
    return dict(h)


def rate_limit():
    global _last_call
    now = time.time()
    elapsed = now - _last_call
    if elapsed < _MIN_INTERVAL:
        time.sleep(_MIN_INTERVAL - elapsed)
    _last_call = time.time()


def with_retry(fn, *args, retries=2, delay=3.0, **kwargs):
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            rate_limit()
            return fn(*args, **kwargs)
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(delay * attempt)
    raise last_err


# ── HTML-based engine: generic scraper ────────────────────────────


def _yahoo_real_url(href):
    """Extract real destination from Yahoo redirect URL."""
    if "r.search.yahoo.com" not in href:
        return href
    m = re.search(r'RU=([^&/]+)', href)
    if m:
        return urllib.parse.unquote(m.group(1))
    return href


def _html_search(engine_name, url, result_selectors, max_results):
    """
    Generic HTML-based search. Each result_selectors entry is:
      (container_css, title_css, snippet_css)
    where title_css supports "h3 a" (link inside heading) or "h3" (heading text).
    URL is extracted from the first valid <a> href inside the container.
    """
    from bs4 import BeautifulSoup

    req = urllib.request.Request(url, headers=_pick_headers())
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode("utf-8", errors="replace")

    soup = BeautifulSoup(html, "html.parser")
    results = []
    seen_urls = set()

    for container_css, title_css, snippet_css in result_selectors:
        containers = soup.select(container_css)
        if not containers:
            continue

        for c in containers:
            if len(results) >= max_results:
                break

            # ── Title ──
            title = ""
            title_el = c.select_one(title_css) if title_css else None
            if title_el:
                title = title_el.get_text(strip=True)

            # ── URL: first <a> with real href ──
            href = ""
            for a in c.find_all("a", href=True):
                u = a.get("href", "")
                if not u or u.startswith("javascript:") or u.startswith("#"):
                    continue
                if "r.search.yahoo.com" in u:
                    u = _yahoo_real_url(u)
                href = u
                break

            # If no title from selector, use the first link's text
            if not title:
                # Find the first meaningful link text
                for a in c.find_all("a", href=True):
                    u = a.get("href", "")
                    if u and not u.startswith("javascript:") and not u.startswith("#"):
                        t = a.get_text(strip=True)
                        if t and len(t) > 3:
                            title = t
                            if not href:
                                href = u
                            break

            if not title or not href:
                continue

            # Filter out non-result links (like "下一页", site navigation)
            skip_words = ["下一页", "上一页", "更多", "反馈", "下一页»", "«上一页", 
                         "Next", "Previous", "More", "Feedback", "下一页>"]
            if any(w in title for w in skip_words) and len(title) < 10:
                continue

            # Dedup by URL
            if href in seen_urls:
                continue
            seen_urls.add(href)

            # ── Snippet ──
            snippet = ""
            if snippet_css:
                snip_el = c.select_one(snippet_css)
                if snip_el:
                    snippet = snip_el.get_text(" ", strip=True)[:300]

            results.append({"title": title, "href": href, "body": snippet})

        if results:
            break  # First matching selector set worked

    return results


# ── Original engines (unchanged) ──────────────────────────────────

def search_ddgs(query, max_results=8, region="wt-wt", safe=True):
    from ddgs import DDGS
    results = []
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=max_results, region=region,
                           safesearch="moderate" if safe else "off"):
            results.append({"title": r.get("title", ""),
                            "href": r.get("href", ""),
                            "body": r.get("body", "")})
    return results


def news_ddgs(query, max_results=8, region="wt-wt"):
    from ddgs import DDGS
    results = []
    with DDGS() as ddgs:
        for r in ddgs.news(query, max_results=max_results, region=region):
            results.append({"title": r.get("title", ""),
                            "href": r.get("url", ""),
                            "body": r.get("body", ""),
                            "date": r.get("date", ""),
                            "source": r.get("source", "")})
    return results


def search_baidu(query, max_results=8):
    from baidusearch.baidusearch import search as baidu_search
    raw = baidu_search(query, num_results=max_results)
    results = []
    for r in raw:
        if isinstance(r, dict) and r.get("title"):
            results.append({"title": r.get("title", ""),
                            "href": r.get("url", ""),
                            "body": r.get("abstract", "")})
    return results


# ── New engines: Chinese ──────────────────────────────────────────

def _bing_search(query, max_results, ensearch):
    """Bing 搜索（国内版ensearch=0，国际版=1）。注意：Bing 有时返回 JS 渲染页。"""
    q = urllib.parse.quote(query)
    lang = "zh-cn" if ensearch == 0 else "en"
    url = f"https://www.bing.com/search?q={q}&ensearch={ensearch}&setlang={lang}&setmkt=zh-cn"
    return _html_search("bing", url, [(
        "li.b_algo",
        "h2 a",
        ".b_caption p, .b_lineclamp2",
    ), (
        "ol#b_results > li",
        "h2 a, h2",
        "p",
    )], max_results)


def search_bing_cn(query, max_results=8):
    return _bing_search(query, max_results, 0)

def search_bing_int(query, max_results=8):
    return _bing_search(query, max_results, 1)


def search_so360(query, max_results=8):
    q = urllib.parse.quote(query)
    url = f"https://www.so.com/s?q={q}"
    return _html_search("so360", url, [(
        "li.res-list",
        "h3 a",
        "p.res-desc, .res-comm-con",
    )], max_results)


# ── New engines: International ────────────────────────────────────

def search_yahoo(query, max_results=8):
    q = urllib.parse.quote(query)
    url = f"https://search.yahoo.com/search?p={q}"
    return _html_search("yahoo", url, [(
        "div.dd.algo, div.algo",
        "h3.title, h3",
        "p.fc-dustygray, p.fz-14.lh-22, div.compText p",
    )], max_results)


# ── Engine registry ───────────────────────────────────────────────

ENGINE_REGISTRY = {
    "ddgs":        ("web", search_ddgs),
    "baidu":       ("web", search_baidu),
    "bing_cn":     ("html", search_bing_cn),
    "bing_int":    ("html", search_bing_int),
    "so360":       ("html", search_so360),
    "yahoo":       ("html", search_yahoo),
}

ENGINE_NAMES = sorted(ENGINE_REGISTRY.keys())


# ── Search chains (language-aware) ──
CN_CHAIN    = ["baidu", "so360", "bing_cn"]
INT_CHAIN   = ["ddgs", "yahoo"]
PRIVACY_CHAIN = []
FULL_CHAIN  = CN_CHAIN + [e for e in INT_CHAIN if e not in CN_CHAIN] + [e for e in PRIVACY_CHAIN if e not in CN_CHAIN + INT_CHAIN]

def _has_chinese(text):
    """Detect if text contains CJK characters."""
    import re
    return bool(re.search(r'[一-鿿㐀-䶿]', text))


AUTO_CHAIN = [
    "ddgs", "baidu",
    "so360", "bing_cn",
    "yahoo",
]


# ── Main ──────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description=f"Free web search with {len(ENGINE_NAMES)}-engine fallback")
    parser.add_argument("query", help="Search query")
    parser.add_argument("-n", "--max-results", type=int, default=8,
                        help="Max results (default: 8)")
    parser.add_argument("-r", "--region", default="cn-zh",
                        help="Region code (default: cn-zh)")
    parser.add_argument("--news", action="store_true",
                        help="Search news (DDGS only)")
    parser.add_argument("--unsafe", action="store_true",
                        help="Disable safe search (DDGS only)")
    parser.add_argument("-e", "--engine", default="auto",
                        choices=["auto", "cn", "global", "full"] + ENGINE_NAMES,
                        help="auto=language-aware | cn=Chinese-first | global=English-first | full=all engines (default: auto)")
    parser.add_argument("--verbose", action="store_true",
                        help="Print debug info to stderr")
    args = parser.parse_args()

    def log(msg):
        if args.verbose:
            print(f"[websearch] {msg}", file=sys.stderr)

    # Build engine chain
    if args.engine == "auto":
        if _has_chinese(args.query):
            engines = CN_CHAIN + [e for e in INT_CHAIN if e not in CN_CHAIN] + PRIVACY_CHAIN
        else:
            engines = INT_CHAIN + [e for e in CN_CHAIN if e not in INT_CHAIN] + PRIVACY_CHAIN
    elif args.engine == "cn":
        engines = CN_CHAIN + PRIVACY_CHAIN
    elif args.engine == "global":
        engines = INT_CHAIN + PRIVACY_CHAIN
    elif args.engine == "full":
        engines = FULL_CHAIN
    else:
        engines = [args.engine]

    results = None
    err_msg = None

    for eng in engines:
        if eng not in ENGINE_REGISTRY:
            continue

        etype, efn = ENGINE_REGISTRY[eng]

        if args.news:
            if eng == "ddgs":
                efn = lambda q, max_results=8, **kw: news_ddgs(q, max_results, region=kw.get("region", args.region))
            else:
                continue

        try:
            log(f"Trying engine: {eng}")
            if eng == "ddgs":
                results = with_retry(efn, args.query,
                                     max_results=args.max_results,
                                     region=args.region,
                                     safe=not args.unsafe)
            elif eng == "baidu":
                results = with_retry(efn, args.query,
                                     max_results=args.max_results)
            else:
                results = with_retry(efn, args.query,
                                     max_results=args.max_results)

            if results:
                break

        except Exception as e:
            err_msg = str(e)
            log(f"Engine {eng} failed: {err_msg}")
            time.sleep(1.0)

    if results is not None:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({"error": err_msg or "All engines failed"},
                         ensure_ascii=False), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
