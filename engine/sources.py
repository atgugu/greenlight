"""Keyless public sources whose responses code can re-fetch and quote-check.

Each function returns rows {url, text, meta}; `url` is a stable address that `verify.fetch` can read back
(JSON is flattened to text by verify.json_to_text), so a claim built from a row passes the same receipt check
as any web page. Nothing here scrapes sites whose terms forbid it.
"""
from __future__ import annotations

import html
import re
from urllib.parse import quote_plus

UA = {"User-Agent": "greenlight/0.1 (research tool)", "Accept": "application/json"}
TIMEOUT = 25


def _get(url, **kw):
    import requests
    return requests.get(url, headers=UA, timeout=TIMEOUT, **kw)


def hn_search(query: str, kind: str = "comment", n: int = 10) -> list[dict]:
    """Hacker News search (Algolia). `url` is the item JSON endpoint, which is fetchable by code."""
    r = _get("https://hn.algolia.com/api/v1/search", params={"query": query, "tags": kind, "hitsPerPage": n})
    rows = []
    for h in r.json().get("hits", []):
        text = h.get("comment_text") or h.get("story_text") or h.get("title") or ""
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(text))).strip()
        rows.append({"url": f"https://hn.algolia.com/api/v1/items/{h['objectID']}", "text": text,
                     "meta": {"author": h.get("author"), "date": (h.get("created_at") or "")[:10], "points": h.get("points"),
                              "thread": f"https://news.ycombinator.com/item?id={h['objectID']}"}})
    return rows


def eurostat(table: str, **filters) -> dict:
    """Eurostat dissemination API (JSON-stat). Returns {url, labels, values} with one row per populated cell."""
    from urllib.parse import urlencode
    url = f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{table}?" + urlencode({"format": "JSON", "lang": "EN", **filters})
    j = _get(url).json()
    dims = j.get("id", [])
    sizes = j.get("size", [])
    cats = {d: j["dimension"][d]["category"] for d in dims}
    idx_of = {d: {v: k for k, v in c["index"].items()} if isinstance(c["index"], dict) else {i: k for i, k in enumerate(c["index"])} for d, c in cats.items()}
    rows = []
    for pos, val in sorted(j.get("value", {}).items(), key=lambda kv: int(kv[0])):
        n, labels = int(pos), []
        for d, size in reversed(list(zip(dims, sizes))):
            labels.append(cats[d].get("label", {}).get(idx_of[d][n % size], idx_of[d][n % size]))
            n //= size
        rows.append({"labels": list(reversed(labels)), "value": val})
    return {"url": url, "label": j.get("label"), "updated": j.get("updated"), "rows": rows}


def ted_search(query: str, fields=None, limit: int = 10) -> list[dict]:
    """EU public procurement notices (TED), keyless POST. Awarded contracts show who already pays and how much."""
    import requests
    body = {"query": query, "fields": fields or ["publication-number", "notice-title", "buyer-name", "total-value", "publication-date"], "limit": limit}
    r = requests.post("https://api.ted.europa.eu/v3/notices/search", json=body, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    return [{"url": f"https://ted.europa.eu/en/notice/{n['publication-number']}/html", "text": re.sub(r"\s+", " ", str(n)), "meta": n}
            for n in r.json().get("notices", [])]


def wayback(url: str) -> str:
    """Closest archived copy of a page, for dead links and for price history."""
    r = _get("http://archive.org/wayback/available", params={"url": url})
    snap = r.json().get("archived_snapshots", {}).get("closest")
    return snap["url"] if snap else ""
