"""Static checks on a role's output (analysis markdown, claims, factor rows). Violations are
returned as data so an agent can be sent back once with the exact list."""
from __future__ import annotations

import re
from typing import Any

from .factors import Registry, math_ok, role_factors
from .numbers import extract_numbers

BANNED = [
    r"\bhuge market\b", r"\bmassive opportunity\b", r"\bsignificant tam\b",
    r"\bai-powered\b", r"\bml-driven\b", r"\bdifferentiated by ai\b",
    r"\bstudies show\b", r"\bresearch indicates\b", r"\bindustry experts agree\b",
    r"\bpromising opportunity in an attractive market\b",
    r"\b(substantial|considerable|meaningful) (market )?opportunity\b",
    r"\bcould partner with\b",
]
SCRATCH = re.compile(r"^\s*(wait\b|hmm\b|let me (re-?do|re-?check|redo)|actually,? (let me|re-?check|that's))", re.I | re.M)
REQUIRED_HEADINGS = ["base rate", "findings", "could not find", "would change"]
MATH_LINE = re.compile(r"^\s*MATH:\s*(.+?)\s*=\s*([-\d.,]+\s*[kKmM%]?)\s*$", re.M)
CITE = re.compile(r"\[(?:c:[^\]]+|E:[^\]]+|E\d+)\]")
STRENGTHS = {"talk", "intent", "money"}


def _sentences(text: str):
    for line in text.splitlines():
        if line.lstrip().startswith(("#", "|", "MATH:", "```")):
            continue
        for s in re.split(r"(?<=[.!?])\s+", line):
            if s.strip():
                yield s


def lint_analysis(md: str) -> list[dict]:
    v = []
    low = md.lower()
    for h in REQUIRED_HEADINGS:
        if not re.search(rf"^#+\s.*{re.escape(h)}", low, re.M):
            v.append({"kind": "missing_section", "detail": h})
    for pat in BANNED:
        m = re.search(pat, low)
        if m:
            v.append({"kind": "banned_phrase", "detail": m.group(0)})
    for m in SCRATCH.finditer(md):
        v.append({"kind": "scratch_reasoning", "detail": m.group(0).strip()[:60]})
    for m in MATH_LINE.finditer(md):
        expr, res = m.group(1), m.group(2)
        try:
            rv = float(re.sub(r"[kKmM%,]", "", res)) * (1e3 if res.strip().lower().endswith("k") else 1e6 if res.strip().lower().endswith("m") else 1)
        except ValueError:
            v.append({"kind": "math_unparsable", "detail": m.group(0).strip()})
            continue
        if not math_ok(expr, rv):
            v.append({"kind": "math_mismatch", "detail": m.group(0).strip()})
    uncited = 0
    for s in _sentences(md):
        if CITE.search(s):
            continue
        nums = [n for n in extract_numbers(s) if n.currency or n.percent or n.magnitude]
        if nums:
            uncited += 1
            if uncited <= 5:
                v.append({"kind": "number_without_receipt", "detail": s.strip()[:140]})
    if uncited > 5:
        v.append({"kind": "number_without_receipt", "detail": f"... and {uncited - 5} more sentences"})
    return v


def lint_result(role: str, result: dict, reg: Registry) -> list[dict]:
    v: list[dict] = []
    allowed = set(role_factors(reg, role))
    claims = result.get("claims") or []
    ids = [c.get("id") for c in claims]
    if len(ids) != len(set(ids)):
        v.append({"kind": "duplicate_claim_id", "detail": "claim ids must be unique"})
    for c in claims:
        cid = c.get("id", "?")
        if not str(c.get("url", "")).startswith(("http://", "https://")):
            v.append({"kind": "claim_bad_url", "detail": cid})
        if not c.get("quote") or not str(c.get("value", "")).strip():
            v.append({"kind": "claim_missing_field", "detail": f"{cid}: quote and value are required"})
        if c.get("strength", "talk") not in STRENGTHS:
            v.append({"kind": "claim_bad_strength", "detail": f"{cid}: {c.get('strength')}"})
        if not ((c.get("about") or {}).get("entity") and ((c.get("about") or {}).get("unit") or (c.get("about") or {}).get("period"))):
            v.append({"kind": "claim_about_thin", "detail": f"{cid}: about needs entity and (unit or period); say what slice the number covers"})
        if c.get("factor") and c["factor"] not in reg.factors:
            v.append({"kind": "claim_unknown_factor", "detail": f"{cid}: {c['factor']}"})
        elif c.get("factor") and c["factor"] not in allowed:
            v.append({"kind": "claim_wrong_role", "detail": f"{cid}: {c['factor']} is not a {role} factor"})
    for fid, e in (result.get("factors") or {}).items():
        if fid not in reg.factors:
            v.append({"kind": "unknown_factor", "detail": fid})
        elif fid not in allowed:
            v.append({"kind": "wrong_role_factor", "detail": f"{fid} is not a {role} factor"})
        for cid in (e.get("claims") or []):
            if cid not in ids:
                v.append({"kind": "dangling_claim", "detail": f"{fid} cites {cid}, which is not in claims"})
        if e.get("value") is not None and not (e.get("claims") or e.get("assumptions") or e.get("math")):
            v.append({"kind": "factor_no_basis", "detail": f"{fid}: give claims, math or assumptions"})
        rg = e.get("range")
        if rg is not None:
            try:
                lo, hi = float(rg[0]), float(rg[1])
                bad = not (lo <= float(e["value"]) <= hi) or lo <= 0 or hi < lo
            except Exception:
                bad = True
            if bad:
                v.append({"kind": "bad_range", "detail": f"{fid}: range must be [low, high] with 0 < low <= value <= high"})
        for m in e.get("math") or []:
            try:
                ok = math_ok(m["expr"], float(m["result"]))
            except Exception:
                ok = False
            if not ok:
                v.append({"kind": "math_mismatch", "detail": f"{fid}: {m}"})
    missing = [f for f in allowed if f not in (result.get("factors") or {})]
    if missing:
        v.append({"kind": "missing_rows", "detail": "no row for: " + ", ".join(sorted(missing))
                  + " (give a value, or value null with a note saying what was searched)"})
    return v


VERDICT_HEADINGS = ["killer finding", "base rate", "strongest case for", "strongest case against", "next four weeks", "cheapest experiment"]


def _num_set(texts: list[str]) -> set:
    out = set()
    for t in texts:
        for n in extract_numbers(t):
            for v in n.values:
                out.add(round(v, 6))
    return out


def _flatten_numbers(o, out: list):
    if isinstance(o, dict):
        for v in o.values():
            _flatten_numbers(v, out)
    elif isinstance(o, list):
        for v in o:
            _flatten_numbers(v, out)
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        out.append(float(o))


def _traced(x: float, known: set, model_nums: list, tol: float = 0.006) -> bool:
    """A prose number is traced if it equals a known number, is a rounding of one (within 0.6%), or is a ratio shown as a percent."""
    cands = list(known) + model_nums
    for k in cands:
        for kk in (k, k * 100):
            if kk and abs(x - kk) <= tol * abs(kk):
                return True
            if kk == x:
                return True
    return False


def lint_verdict(md: str, card: dict, claims: list[dict], analyses: list[str]) -> list[dict]:
    """The prose verdict may state only numbers that appear in the scorecard, a claim, or an analysis,
    plus numbers it derives on a MATH line. Every [c:ID] must exist."""
    v = []
    low = md.lower()
    for h in VERDICT_HEADINGS:
        if not re.search(rf"^#+\s.*{re.escape(h)}", low, re.M):
            v.append({"kind": "missing_section", "detail": h})
    for pat in BANNED:
        m = re.search(pat, low)
        if m:
            v.append({"kind": "banned_phrase", "detail": m.group(0)})
    for m in SCRATCH.finditer(md):
        v.append({"kind": "scratch_reasoning", "detail": m.group(0).strip()[:60]})
    ids = {c["id"] for c in claims}
    for cid in re.findall(r"\[c:([^\]]+)\]", md):
        if cid not in ids:
            v.append({"kind": "dangling_claim", "detail": cid})
    known = _num_set([str(r.get("value", "")) for r in card.get("rows", [])]
                     + [f"{c.get('value', '')} {c.get('quote', '')}" for c in claims] + analyses)
    for m in MATH_LINE.finditer(md):
        if not math_ok(m.group(1), float(re.sub(r"[kKmM%,\s]", "", m.group(2)) or "nan") * (1e3 if m.group(2).strip().lower().endswith("k") else 1e6 if m.group(2).strip().lower().endswith("m") else 1)):
            v.append({"kind": "math_mismatch", "detail": m.group(0).strip()})
        known |= _num_set([m.group(2)])
    model_nums: list = []
    m = card.get("model") or {}
    for key in ("must_be_true", "simulation", "inputs"):   # headline outputs only; the sensitivity table is too dense to trace against
        _flatten_numbers(m.get(key) or {}, model_nums)
    for key in ("target_year", "price_year", "buyers"):
        if isinstance(m.get(key), (int, float)):
            model_nums.append(float(m[key]))
    for r in card.get("rows", []):
        if isinstance(r.get("value"), (int, float)):
            model_nums.append(float(r["value"]))
    seen = 0
    for s in _sentences(md):
        for n in extract_numbers(s):
            if not (n.currency or n.percent or n.magnitude):
                continue
            if not any(_traced(x, known, model_nums) for x in n.values):
                seen += 1
                if seen <= 6:
                    v.append({"kind": "untraced_number", "detail": f"{n.raw!r} in: {s.strip()[:110]}"})
    return v
