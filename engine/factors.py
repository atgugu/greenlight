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
