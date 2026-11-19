"""Rows the engine computes itself from other rows and the founder profile."""
from __future__ import annotations

from typing import Optional

from .score import GRADE_RANK

def _target_year(scale: str) -> float:
    from . import factors as F
    return float(F.load().raw.get("target_revenue_eur", {}).get(scale, 60_000))


def _weakest(*grades: str) -> str:
    gs = [g for g in grades if g]
    return min(gs, key=lambda g: GRADE_RANK.get(g, 0)) if gs else "estimate"


def derive(idea: dict, profile: dict, entries: dict, grades: dict) -> dict:
    """Return extra factor entries. `grades` maps factor id -> grade of the already-evaluated entry."""
    out: dict = {}
    scale = idea.get("scale", "L1")
    v = lambda k: (entries.get(k) or {}).get("value")
    # runway vs time to first revenue
    runway = profile.get("runway_months")
    if runway and v("weeks_to_first_customer") is not None and v("mvp_weeks") is not None:
        months = (float(v("weeks_to_first_customer")) + float(v("mvp_weeks"))) * 12 / 52
        out["runway_vs_first_revenue"] = {
            "value": round(float(runway) / months, 2),
            "grade": _weakest(grades.get("weeks_to_first_customer", "estimate"), grades.get("mvp_weeks", "estimate")),
            "math": [{"expr": f"{runway} / (({v('weeks_to_first_customer')} + {v('mvp_weeks')}) * 12 / 52)",
                      "result": round(float(runway) / months, 4)}],
            "note": f"runway {runway} months (profile) vs {months:.1f} months to first revenue"}
    # weekly hours
    hrs = profile.get("hours_per_week")
    if hrs and v("ops_hours_per_week") is not None:
        out["hours_fit"] = {"value": round(float(v("ops_hours_per_week")) / float(hrs), 2), "grade": _weakest(grades.get("ops_hours_per_week", "estimate")),
                            "note": f"{v('ops_hours_per_week')} h/week needed vs {hrs} available"}
    # what must be true: customers needed vs reachable buyers
    price = idea.get("price_eur_per_year")
    buyers = v("qualified_buyers")
    if price and buyers:
        target = idea.get("target_revenue_eur") or _target_year(scale)
        need = target / float(price)
        ratio = need / float(buyers)
        out["customers_vs_buyers"] = {
            "value": round(ratio, 6), "grade": _weakest(grades.get("qualified_buyers", "estimate")),
            "claims": (entries.get("qualified_buyers") or {}).get("claims", []),
            "math": [{"expr": f"({target} / {price}) / {buyers}", "result": round(ratio, 6)}],
            "note": f"{need:,.0f} customers at €{price:,.0f}/yr to reach €{target:,.0f}/yr, of {buyers:,.0f} reachable buyers"}
    return out


def model_inputs(idea: dict, entries: dict, grades: dict):
    """Build money-model inputs from factor rows. Returns (inputs, buyers, price, target, missing, notes)."""
    from .model import Rng
    get = lambda k: (entries.get(k) or {})
    need = ["new_customers_per_month", "churn_monthly_pct", "weeks_to_first_customer", "mvp_weeks", "fixed_monthly_eur", "mvp_cash_eur", "qualified_buyers"]
    missing = [k for k in need if get(k).get("value") is None]
    price = idea.get("price_eur_per_year")
    if not price:
        missing.append("price_eur_per_year")
    if missing:
        return None, None, None, None, missing, []
    notes = []

    def rng(k, scale=1.0, down=False, default=(0.5, 2.0)):
        e = get(k); v = float(e["value"]) * scale
        if e.get("range"):
            lo, hi = float(e["range"][0]) * scale, float(e["range"][1]) * scale
        else:
            lo, hi = v * default[0], v * default[1]
            notes.append(f"{k}: no range given, default {default[0]}x-{default[1]}x applied")
        return Rng(lo, v, hi, grades.get(k, "estimate"), down)
    wk, mv = get("weeks_to_first_customer"), get("mvp_weeks")
    lw = Rng((float(wk["range"][0]) if wk.get("range") else float(wk["value"]) * 0.7) + (float(mv["range"][0]) if mv.get("range") else float(mv["value"]) * 0.7),
             float(wk["value"]) + float(mv["value"]),
             (float(wk["range"][1]) if wk.get("range") else float(wk["value"]) * 1.8) + (float(mv["range"][1]) if mv.get("range") else float(mv["value"]) * 1.8),
             _weakest(grades.get("weeks_to_first_customer", "estimate"), grades.get("mvp_weeks", "estimate")), True)
    inp = {"adds_per_month": rng("new_customers_per_month"), "churn_monthly": rng("churn_monthly_pct", 0.01, True),
           "launch_weeks": lw, "fixed_monthly": rng("fixed_monthly_eur", 1.0, True), "mvp_cash": rng("mvp_cash_eur", 1.0, True)}
    target = idea.get("target_revenue_eur") or _target_year(idea.get("scale", "L1"))
    return inp, float(get("qualified_buyers")["value"]), float(price), float(target), [], notes
