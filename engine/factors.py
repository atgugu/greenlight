"""Factor registry: load factors.yaml, evaluate a value against its bands."""
from __future__ import annotations

import ast
import operator
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import yaml

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "factors.yaml"
TAG_ORDER = {"ADVANTAGE": 0, "RISK": 1, "BLOCKER": 2, "FATAL": 3}
SCALE5_BANDS = [{"when": "<=2", "res": "WATCH", "tag": "RISK"}, {"when": "else", "res": "GO"}]


@dataclass
class Registry:
    raw: dict
    factors: dict

    def applicable(self, scale: str) -> list[dict]:
        return [f for f in self.factors.values() if scale in f.get("scales", self.raw["scales"])]

    def gates(self, scale: str) -> list[dict]:
        return [f for f in self.applicable(scale) if f["kind"] == "gate"]

    @property
    def required(self) -> list[str]:
        return list(self.raw.get("required_gates", []))

    @property
    def groups(self) -> dict:
        return self.raw["groups"]

    @property
    def dimensions(self) -> list[str]:
        return list(self.raw["dimensions"])


def load(path: Optional[Path] = None) -> Registry:
    raw = yaml.safe_load(Path(path or DEFAULT_PATH).read_text(encoding="utf-8"))
    factors: dict = {}
    for f in raw["factors"]:
        if f["id"] in factors:
            raise ValueError(f"duplicate factor id {f['id']}")
        if f["kind"] not in ("gate", "profile"):
            raise ValueError(f"{f['id']}: bad kind")
        if f["assessor"] not in ("computed", "agent", "founder", "experiment"):
            raise ValueError(f"{f['id']}: bad assessor")
        if f["dimension"] not in raw["dimensions"]:
            raise ValueError(f"{f['id']}: unknown dimension {f['dimension']}")
        if f["kind"] == "gate" and f.get("group") not in raw["groups"]:
            raise ValueError(f"{f['id']}: gate needs a known group")
        factors[f["id"]] = f
    return Registry(raw, factors)


def bands_for(f: dict, scale: str) -> list[dict]:
    b = f.get("bands")
    if isinstance(b, dict):
        return b.get(scale) or b.get("all") or []
    if b:
        return b
    if f.get("type") == "scale5":
        return SCALE5_BANDS
    return []


_OPS = {"<=": operator.le, ">=": operator.ge, "==": operator.eq, "<": operator.lt, ">": operator.gt}


def _holds(when: str, value: Any) -> bool:
    when = when.strip()
    if when == "else":
        return True
    for sym in ("<=", ">=", "==", "<", ">"):
        if when.startswith(sym):
            rhs = when[len(sym):].strip()
            if sym == "==":
                return str(value).strip().lower() == rhs.lower() or (_num(value) is not None and _num(rhs) == _num(value))
            a, b = _num(value), _num(rhs)
            return a is not None and b is not None and _OPS[sym](a, b)
    raise ValueError(f"bad band condition {when!r}")


def _num(x) -> Optional[float]:
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def match_band(bands: list[dict], value: Any) -> Optional[dict]:
    for b in bands:
        if _holds(b["when"], value):
            return b
    return None


# ---------- safe arithmetic (for MATH lines and factor math) ----------

_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv}
_UN = {ast.USub: operator.neg, ast.UAdd: operator.pos}


def safe_eval(expr: str) -> float:
    """Evaluate + - * / ** with numbers only. Commas and €/$ symbols are stripped; k/M suffixes
    after digits are expanded; % is divided by 100."""
    e = expr.replace(",", "").replace("€", "").replace("$", "").replace("×", "*").replace("÷", "/").replace("−", "-")
    e = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", e)
    e = re.sub(r"(\d+(?:\.\d+)?)\s*[kK]\b", r"(\1*1000)", e)
    e = re.sub(r"(\d+(?:\.\d+)?)\s*[mM]\b", r"(\1*1000000)", e)

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            return _BIN[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _UN:
            return _UN[type(n.op)](ev(n.operand))
        raise ValueError(f"unsupported expression: {expr!r}")

    return ev(ast.parse(e.strip(), mode="eval"))


def math_ok(expr: str, result: float, tol: float = 0.01) -> bool:
    try:
        got = safe_eval(expr)
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
        return False
    if got == result:
        return True
    return abs(got - result) <= tol * max(abs(got), abs(result), 1e-12)


def role_factors(reg: Registry, role: str) -> list[str]:
    return list(reg.raw.get("roles", {}).get(role, []))


def role_of(reg: Registry, factor_id: str) -> Optional[str]:
    for r, ids in reg.raw.get("roles", {}).items():
        if factor_id in ids:
            return r
    return None


def _fmt_thr(v: str, unit: str) -> str:
    """Format a band threshold for display: '20000' -> '€20,000', '40' -> '40%', '12' -> '12 wk' ..."""
    try:
        x = float(v)
    except ValueError:
        return v
    n = f"{x:,.0f}" if abs(x) >= 100 or x == int(x) else f"{x:g}"
    u = unit or ""
    if u.startswith("eur"):
        return f"€{n}"
    if u == "percent":
        return f"{n}%"
    if u == "weeks":
        return f"{n} wk"
    if u == "months":
        return f"{n} mo"
    if u == "share":
        return f"{x * 100:g}%"
    if u in ("ratio", "ratio_to_price", "multiple"):
        return f"{n}×"
    return n


def bar_text(f: dict, scale: str) -> str:
    """The bar shown beside a row, GENERATED from the bands so it can never drift from the thresholds that decide the result.
    Advantage sub-bands are omitted (they do not change the call); consecutive bands with the same result merge to the widest."""
    bands = [b for b in bands_for(f, scale) if b.get("tag") != "ADVANTAGE"]
    segs: list[list] = []   # [res, op, value]
    for b in bands:
        w = b["when"].strip()
        if w == "else":
            segs.append([b["res"], "else", ""])
            continue
        m = re.match(r"(<=|>=|==|<|>)\s*(.+)", w)
        op, val = m.group(1), m.group(2)
        if segs and segs[-1][0] == b["res"] and segs[-1][1] == op and op in ("<", "<=", ">", ">="):
            try:
                keep_new = (float(val) > float(segs[-1][2])) if op in ("<", "<=") else (float(val) < float(segs[-1][2]))
            except ValueError:
                keep_new = False
            if keep_new:
                segs[-1][2] = val
            continue
        segs.append([b["res"], op, val])
    word = {"GO": "go", "WATCH": "watch", "NOGO": "no-go"}
    sym = {"<": "<", "<=": "≤", ">": ">", ">=": "≥", "==": "="}
    if len(segs) > 1 and segs[-1][1] == "else" and segs[-1][0] in ("GO", "WATCH"):
        segs = segs[:-1]          # the unnamed remainder is the default reading ("go", or "watch" in between); omitting it keeps the bar short
    out = []
    for res, op, val in segs:
        out.append(f"else {word[res]}" if op == "else" else f"{word[res]} {sym[op]}{_fmt_thr(val, f.get('unit', ''))}")
    return " · ".join(out)
