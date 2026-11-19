"""Receipts: fetch a page, snapshot it, and check that a claimed quote is really there and really
contains the claimed number.

Statuses for a claim check
  VERIFIED               quote found on the page, number found inside the quote (entity nearby if given)
  ENTITY_NOT_NEAR        quote and number fine, but the named entity is not in or near the quote
  NUMBER_NOT_IN_QUOTE    quote found, but the claimed number is not in it
  QUOTE_NOT_FOUND        page fetched, quote absent
  QUOTE_TOO_LONG         quote over MAX_QUOTE_WORDS (a pasted page proves nothing)
  UNFETCHABLE            page could not be read by code (blocked, JS-only, dead, paywalled)
  NO_NUMBER              the claim carries no number to check
"""
from __future__ import annotations

import concurrent.futures as cf
import difflib
import hashlib
import json
import re
import subprocess
import tempfile
import time
import unicodedata
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urlparse

from .numbers import claim_number, extract_numbers, matches

CACHE_DIR = Path.home() / ".cache" / "greenlight" / "pages"
CACHE_TTL = 24 * 3600
TIMEOUT = 20
MAX_QUOTE_WORDS = 60
ENTITY_WINDOW = 400
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0 Safari/537.36 greenlight-verifier/0.1")

PAYWALL_MARKERS = ("subscribe to read", "subscribers only", "subscriber-only", "premium content",
                   "create a free account to continue", "log in to access", "register to read")


@dataclass
class Page:
    url: str
    status: str            # OK | BLOCKED | JS_REQUIRED | PAYWALLED | FETCH_FAILED
    text: str = ""
    http_code: int = 0
    final_url: str = ""
    fetched_at: str = ""
    via: str = "direct"    # direct | cache | wayback
    note: str = ""


# ---------- text normalisation ----------

_QUOTES = {"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-",
           "−": "-", " ": " ", " ": " ", " ": " "}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    for a, b in _QUOTES.items():
        s = s.replace(a, b)
    s = re.sub(r"\s+", " ", s)
    return s.strip().casefold()


def domain_of(url: str) -> str:
    host = urlparse(url).netloc.lower()
    host = host.split("@")[-1].split(":")[0]
    return host[4:] if host.startswith("www.") else host


def registrable(url: str) -> str:
    """Crude registrable domain (last two labels; three for co.uk style)."""
    parts = domain_of(url).split(".")
    if len(parts) >= 3 and parts[-2] in {"co", "com", "org", "ac", "gov"} and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else ".".join(parts)


# ---------- fetching ----------

def _html_to_text(html: str) -> str:
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    return soup.get_text(separator=" ", strip=True)


def json_to_text(raw: str) -> str:
    """Flatten a JSON API response to quotable text: strings (HTML-unescaped, tags stripped) and numbers in order."""
    import html as _html
    try:
        obj = json.loads(raw)
    except ValueError:
        return raw
    parts: list[str] = []

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                parts.append(str(k))
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str):
            parts.append(re.sub(r"<[^>]+>", " ", _html.unescape(o)))
        elif o is not None and not isinstance(o, bool):
            parts.append(str(o))
    walk(obj)
    return " ".join(parts)


def _pdf_to_text(data: bytes) -> str:
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data)
        f.flush()
        try:
            out = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, timeout=60)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return ""
        return out.stdout.decode("utf-8", errors="replace")


def _cache_paths(url: str):
    h = hashlib.sha256(url.encode()).hexdigest()
    return CACHE_DIR / f"{h}.txt", CACHE_DIR / f"{h}.json"


def _wayback(url: str, requests) -> Optional[Page]:
    try:
        r = requests.get("http://archive.org/wayback/available", params={"url": url}, timeout=TIMEOUT,
                         headers={"User-Agent": UA})
        snap = r.json().get("archived_snapshots", {}).get("closest")
        if not snap or not snap.get("available"):
            return None
        # id_ flag returns the original bytes without the Wayback toolbar
        raw = re.sub(r"(/web/\d+)/", r"\1id_/", snap["url"], count=1)
        r2 = requests.get(raw, timeout=TIMEOUT, headers={"User-Agent": UA})
        if r2.status_code != 200:
            return None
        ctype = r2.headers.get("content-type", "")
        text = _pdf_to_text(r2.content) if "pdf" in ctype else (
            json_to_text(r2.text) if "json" in ctype else r2.text if "text/plain" in ctype else _html_to_text(r2.text))
        if len(text.strip()) < 200:
            return None
        return Page(url=url, status="OK", text=text, http_code=200, final_url=snap["url"],
                    fetched_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), via="wayback",
                    note=f"archived {snap.get('timestamp', '')}")
    except Exception:
        return None


def fetch(url: str, use_cache: bool = True, use_wayback: bool = True) -> Page:
    cache, meta = _cache_paths(url)
    if use_cache and cache.exists() and meta.exists() and time.time() - cache.stat().st_mtime < CACHE_TTL:
        try:
            m = json.loads(meta.read_text())
            return Page(url=url, status="OK", text=cache.read_text(encoding="utf-8"), http_code=m.get("http_code", 200),
                        final_url=m.get("final_url", url), fetched_at=m.get("fetched_at", ""), via=m.get("via", "cache"),
                        note=m.get("note", ""))
        except Exception:
            pass
    try:
        import requests
    except ImportError:
        return Page(url=url, status="FETCH_FAILED", note="requests not installed")
    try:
        r = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": UA, "Accept": "text/html,application/json,application/pdf,*/*"},
                         allow_redirects=True)
    except Exception as e:
        wb = _wayback(url, requests) if use_wayback else None
        return wb or Page(url=url, status="FETCH_FAILED", note=type(e).__name__)
    iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    if r.status_code in (401, 402, 403, 429):
        wb = _wayback(url, requests) if use_wayback else None
        return wb or Page(url=url, status="BLOCKED", http_code=r.status_code, final_url=r.url, fetched_at=iso,
                          note=f"HTTP {r.status_code}")
    if r.status_code >= 400:
        wb = _wayback(url, requests) if use_wayback else None
        return wb or Page(url=url, status="FETCH_FAILED", http_code=r.status_code, final_url=r.url, fetched_at=iso,
                          note=f"HTTP {r.status_code}")
    ctype = r.headers.get("content-type", "").lower()
    if "pdf" in ctype or url.lower().split("?")[0].endswith(".pdf"):
        text = _pdf_to_text(r.content)
    elif "json" in ctype:
        text = json_to_text(r.text)
    elif "text/plain" in ctype:
        text = r.text
    else:
        text = _html_to_text(r.text)
    if len(text.strip()) < 300 and "json" not in ctype:
        return Page(url=url, status="JS_REQUIRED", http_code=r.status_code, final_url=r.url, fetched_at=iso,
                    text=text, note="under 300 characters of text; probably rendered by JavaScript")
    low = text.lower()
    if len(text) < 5000 and any(m in low for m in PAYWALL_MARKERS):
        return Page(url=url, status="PAYWALLED", http_code=r.status_code, final_url=r.url, fetched_at=iso, text=text)
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache.write_text(text, encoding="utf-8")
        meta.write_text(json.dumps({"http_code": r.status_code, "final_url": r.url, "fetched_at": iso, "via": "direct"}))
    except OSError:
        pass
    return Page(url=url, status="OK", text=text, http_code=r.status_code, final_url=r.url, fetched_at=iso)


def save_snapshot(page: Page, snap_dir: Path) -> Optional[str]:
    """Write the page text under the workspace so the receipt can be re-checked later offline."""
    if page.status != "OK" or not snap_dir:
        return None
    snap_dir.mkdir(parents=True, exist_ok=True)
    name = hashlib.sha256(page.url.encode()).hexdigest()[:16] + ".txt"
    (snap_dir / name).write_text(page.text, encoding="utf-8")
    (snap_dir / (name + ".json")).write_text(json.dumps(
        {"url": page.url, "fetched_at": page.fetched_at, "via": page.via, "note": page.note}))
    return name


# ---------- quote check ----------

def _find_quote(nquote: str, npage: str) -> str:
    """'exact', 'fuzzy' or ''. Fuzzy tolerates small whitespace/markup differences (ratio >= 0.93)."""
    if nquote in npage:
        return "exact"
    n = len(nquote)
    if n < 25 or n > 600:
        return ""
    step = max(10, n // 4)
    win = int(n * 1.15)
    sm = difflib.SequenceMatcher(None, autojunk=False)
    sm.set_seq2(nquote)
    for i in range(0, max(1, len(npage) - win + step), step):
        chunk = npage[i:i + win]
        sm.set_seq1(chunk)
        if sm.real_quick_ratio() < 0.9 or sm.quick_ratio() < 0.9:
            continue
        if sm.ratio() >= 0.93:
            return "fuzzy"
    return ""


def check_claim(claim: dict, page: Page) -> dict:
    """claim: {id, url, quote, value, about?: {entity, period, unit, geo}}"""
    res = {"id": claim.get("id"), "url": claim.get("url"), "via": page.via, "fetch": page.status}
    quote = (claim.get("quote") or "").strip()
    if page.status != "OK":
        res.update(status="UNFETCHABLE", note=page.note or page.status)
        return res
    if len(quote.split()) > MAX_QUOTE_WORDS:
        res["status"] = "QUOTE_TOO_LONG"
        return res
    claimed = claim_number(str(claim.get("value", "")))
    if claimed is None:
        res["status"] = "NO_NUMBER"
        return res
    npage, nquote = norm(page.text), norm(quote)
    how = _find_quote(nquote, npage)
    if not how:
        res["status"] = "QUOTE_NOT_FOUND"
        return res
    res["quote_match"] = how
    in_quote = [n for n in extract_numbers(re.sub(r"\s+", " ", quote)) if matches(claimed, n)]
    if not in_quote:
        res["status"] = "NUMBER_NOT_IN_QUOTE"
        return res
    entity = ((claim.get("about") or {}).get("entity") or "").strip()
    if entity:
        pos = npage.find(nquote) if how == "exact" else 0
        lo, hi = max(0, pos - ENTITY_WINDOW), pos + len(nquote) + ENTITY_WINDOW
        window = npage[lo:hi] if how == "exact" else npage
        if norm(entity) not in window and norm(entity) not in nquote:
            res["status"] = "ENTITY_NOT_NEAR"
            return res
    res["status"] = "VERIFIED"
    res["fetched_at"] = page.fetched_at
    return res


def check_claims(claims: list[dict], snap_dir: Optional[Path] = None,
                 fetcher: Optional[Callable[[str], Page]] = None, workers: int = 8) -> list[dict]:
    """One fetch per distinct URL; results in claim order."""
    fetcher = fetcher or fetch
    urls = sorted({c["url"] for c in claims if c.get("url")})
    pages: dict[str, Page] = {}
    with cf.ThreadPoolExecutor(workers) as ex:
        for u, p in zip(urls, ex.map(fetcher, urls)):
            pages[u] = p
            if snap_dir:
                save_snapshot(p, snap_dir)
    out = []
    for c in claims:
        p = pages.get(c.get("url"), Page(url=c.get("url", ""), status="FETCH_FAILED", note="no url"))
        r = check_claim(c, p)
        r["domain"] = registrable(c.get("url", ""))
        out.append(r)
    return out


# ---------- legacy claim+context mode (kept for quick manual checks) ----------

def verify_in_text(claim_text: str, page_text: str, context_terms: list[str], window: int = 120) -> dict:
    """Search a page for a number matching the claim, with at least one context term within `window`
    characters. An empty context list is refused: a bare number match proves nothing."""
    claimed = claim_number(claim_text)
    if claimed is None:
        return {"status": "NO_CLAIM_NUMBER"}
    terms = [t.strip().casefold() for t in context_terms if t.strip()]
    if not terms:
        return {"status": "NO_CONTEXT", "note": "pass at least one context term"}
    low = page_text.casefold()
    best = None
    for pn in extract_numbers(page_text):
        kind = matches(claimed, pn)
        if not kind:
            continue
        lo, hi = max(0, pn.start - window), min(len(low), pn.end + window)
        near = [t for t in terms if t in low[lo:hi]]
        if near:
            r = {"status": "VERIFIED" if kind == "exact" else "VERIFIED_FUZZY", "matched_value": pn.value,
                 "context_terms_found": near,
                 "matched_span": re.sub(r"\s+", " ", page_text[max(0, pn.start - 100): pn.end + 100]).strip()}
            if kind == "exact":
                return r
            best = best or r
    return best or {"status": "NUMBER_MISSING"}


def to_json(results: list[dict]) -> str:
    return json.dumps(results, ensure_ascii=False, indent=1)


def page_to_dict(p: Page) -> dict:
    d = asdict(p)
    d.pop("text", None)
    return d
