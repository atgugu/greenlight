"""Number extraction and comparison.

Replaces the grammar in assay's verify_claim.py, which truncated bare numbers of four or more
digits (2021 parsed as 202, €5000 as €500). Rules here:

* A number is a run of digits, optionally with thousands separators (comma, dot, NBSP, narrow
  NBSP) in groups of exactly three, and an optional decimal part. Plain spaces are NOT thousands
  separators (too ambiguous: "in 2021 300 people").
* Ambiguous single-separator forms ("13.400", "13,400") yield BOTH readings as candidates.
* A magnitude suffix (k, M, B, million, Mio, Mrd ...) multiplies every candidate.
* Currency may be a prefix or suffix symbol, or a code (EUR, USD, GBP) or the words euro/dollar(s).
* Percent: %, per cent, percent, permille.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

MAG = {
    "k": 1e3, "thousand": 1e3, "thousands": 1e3, "tsd": 1e3, "tausend": 1e3,
    "m": 1e6, "mn": 1e6, "mio": 1e6, "mln": 1e6, "million": 1e6, "millions": 1e6, "millionen": 1e6,
    "b": 1e9, "bn": 1e9, "bln": 1e9, "mrd": 1e9, "billion": 1e9, "billions": 1e9, "milliarden": 1e9,
    "t": 1e12, "tn": 1e12, "trillion": 1e12, "trillions": 1e12,
}
CURRENCY_SYMBOLS = {"€": "EUR", "$": "USD", "£": "GBP", "¥": "JPY"}
CURRENCY_WORDS = {"eur": "EUR", "euro": "EUR", "euros": "EUR", "usd": "USD", "dollar": "USD",
                  "dollars": "USD", "gbp": "GBP", "pounds": "GBP", "chf": "CHF"}

_CUR_AFTER = r"(?:€|EUR|eur|euro|euros|USD|\$|£|GBP|CHF|PLN|zł|CZK|Kč)"
# Plain-space grouping ("210 000,00 EUR", "1 250 000 EUR") is only a thousands separator when a decimal comma or a
# currency follows; otherwise "in 2021 300 people" would fuse two numbers.
_NUM = (r"(?:\d{1,3}(?:[   ]\d{3})+(?=,\d{1,2}(?!\d)|[  ]?" + _CUR_AFTER + r"(?![A-Za-z]))(?:[.,]\d+)?"
        r"|\d{1,3}(?:[,.  ]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)")
_MAG_WORDS = "|".join(sorted(MAG, key=len, reverse=True))
_CUR_WORDS = "|".join(sorted(CURRENCY_WORDS, key=len, reverse=True))

NUMBER_RE = re.compile(
    rf"""
    (?<![\w.,])                                   # not glued to a previous word/number
    (?P<cur1>[€$£¥]|(?:{_CUR_WORDS})(?![a-z]))?   # currency prefix
    [\s ]?
    (?P<num>{_NUM})
    (?![\d])
    (?:[\s ]?(?P<mag>(?:{_MAG_WORDS}))(?![a-z]))?
    (?:[\s ]?(?P<cur2>[€$£¥]|(?:{_CUR_WORDS})(?![a-z])))?
    (?:[\s ]?(?P<pct>%|‰|per[\s-]?cent|percent))?
    """,
    re.VERBOSE | re.IGNORECASE,
)


@dataclass
class Num:
    values: tuple  # candidate readings (floats)
    currency: Optional[str]
    percent: bool
    magnitude: bool
    raw: str
    start: int
    end: int
    decimal: bool = False  # has an explicit decimal fraction
    cur_after_digits: bool = field(default=False, repr=False)

    @property
    def value(self) -> float:
        return self.values[0]

    @property
    def decorated(self) -> bool:
        return bool(self.currency or self.percent or self.magnitude)


def _candidates(s: str) -> tuple:
    """All plausible float readings of a numeric string."""
    s = re.sub(r"[ \u00a0\u202f]", "", s)
    has_dot, has_comma = "." in s, "," in s
    out: list[float] = []

    def add(txt: str):
        try:
            v = float(txt)
        except ValueError:
            return
        if v not in out:
            out.append(v)

    if has_dot and has_comma:
        if s.rfind(".") > s.rfind(","):          # 13,400.50
            add(s.replace(",", ""))
        else:                                     # 13.400,50
            add(s.replace(".", "").replace(",", "."))
    elif has_comma:
        parts = s.split(",")
        if len(parts) > 2:                        # 13,400,000
            add(s.replace(",", ""))
        elif len(parts[1]) == 3:                  # 13,400 -> thousands (primary) or decimal
            add(s.replace(",", ""))
            add(s.replace(",", "."))
        else:                                     # 13,4 -> decimal
            add(s.replace(",", "."))
    elif has_dot:
        parts = s.split(".")
        if len(parts) > 2:                        # 13.400.000
            add(s.replace(".", ""))
        elif len(parts[1]) == 3 and len(parts[0]) <= 3 and parts[0] != "0":
            add(s)                                # 13.400 -> decimal (primary) or thousands
            add(s.replace(".", ""))
        else:
            add(s)
    else:
        add(s)
    return tuple(out)


def extract_numbers(text: str) -> list[Num]:
    out: list[Num] = []
    for m in NUMBER_RE.finditer(text):
        cands = _candidates(m.group("num"))
        if not cands:
            continue
        mag_raw = (m.group("mag") or "").lower()
        mult = MAG.get(mag_raw, 1.0)
        # a lone "m"/"b"/"t"/"k" glued after a number is a magnitude; handled by regex word boundary
        cur_raw = (m.group("cur1") or m.group("cur2") or "").lower()
        currency = CURRENCY_SYMBOLS.get(cur_raw) or CURRENCY_WORDS.get(cur_raw)
        out.append(Num(
            values=tuple(c * mult for c in cands),
            currency=currency,
            percent=bool(m.group("pct")),
            magnitude=bool(mag_raw),
            raw=m.group(0).strip(),
            start=m.start("num"),
            end=m.end(),
            decimal=bool(re.search(r"[.,]\d{1,2}$", m.group("num"))),
        ))
    return out


def claim_number(text: str) -> Optional[Num]:
    """The load-bearing number in a claim: prefer decorated (currency/percent/magnitude) over bare
    years and counts; among equals take the first."""
    # a claim value is just a number expression, so space grouping is unambiguous here ("210 000")
    if re.fullmatch(r"\s*\D{0,12}\d{1,3}(?: \d{3})+(?:[.,]\d+)?\D{0,12}\s*", text):
        text = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", text)
    nums = extract_numbers(text)
    if not nums:
        return None
    for n in nums:
        if n.decorated:
            return n
    return nums[0]


def rel_delta(a: float, b: float) -> float:
    if a == b:
        return 0.0
    if a == 0 or b == 0:
        return 1.0
    return abs(a - b) / max(abs(a), abs(b))


def units_compatible(claim: Num, page: Num) -> bool:
    """Percent must match percent. A currency claim needs the page figure to carry the same
    currency, or at least a magnitude suffix (tables often drop the symbol); a bare page integer
    next to a currency claim is NOT a match ("25 employees" vs "€25/yr")."""
    if claim.percent != page.percent:
        return False
    if claim.currency:
        if page.currency:
            return page.currency == claim.currency
        return page.magnitude
    if page.currency and not claim.currency:
        return True  # claim omitted the symbol; page has it
    return True


def matches(claim: Num, page: Num, exact_tol: float = 0.005, fuzzy_tol: float = 0.05) -> Optional[str]:
    """Return 'exact', 'fuzzy' or None. Fuzzy only applies to claims that carry a magnitude or a
    decimal fraction; a plain integer count ("65 cities") must match exactly."""
    if not units_compatible(claim, page):
        return None
    best = None
    for cv in claim.values:
        for pv in page.values:
            d = rel_delta(cv, pv)
            if d <= exact_tol:
                return "exact"
            if d <= fuzzy_tol and (claim.magnitude or claim.decimal or claim.percent):
                best = "fuzzy"
    return best
