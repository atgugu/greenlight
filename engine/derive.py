"""Rows the engine computes itself from other rows and the founder profile."""
from __future__ import annotations

from typing import Optional

from .score import GRADE_RANK

TARGET_YEAR = {"L1": 60_000, "L2": 500_000, "L3": 5_000_000}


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
            "value": round(float(runway) / months, 2), "grade": "computed",
            "math": [{"expr": f"{runway} / (({v('weeks_to_first_customer')} + {v('mvp_weeks')}) * 12 / 52)",
                      "result": round(float(runway) / months, 4)}],
            "note": f"runway {runway} months (profile) vs {months:.1f} months to first revenue"}
    # weekly hours
    hrs = profile.get("hours_per_week")
    if hrs and v("ops_hours_per_week") is not None:
        out["hours_fit"] = {"value": round(float(v("ops_hours_per_week")) / float(hrs), 2), "grade": "computed",
                            "note": f"{v('ops_hours_per_week')} h/week needed vs {hrs} available"}
    # what must be true: customers needed vs reachable buyers
    price = idea.get("price_eur_per_year")
    buyers = v("qualified_buyers")
    if price and buyers:
        target = idea.get("target_revenue_eur") or TARGET_YEAR[scale]
        need = target / float(price)
        ratio = need / float(buyers)
        out["customers_vs_buyers"] = {
            "value": round(ratio, 6), "grade": _weakest(grades.get("qualified_buyers", "estimate")),
            "claims": (entries.get("qualified_buyers") or {}).get("claims", []),
            "math": [{"expr": f"({target} / {price}) / {buyers}", "result": round(ratio, 6)}],
            "note": f"{need:,.0f} customers at €{price:,.0f}/yr to reach €{target:,.0f}/yr, of {buyers:,.0f} reachable buyers"}
    return out
