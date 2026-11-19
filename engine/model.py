"""Money model. Pure functions, stdlib only, seeded.

Inputs are ranges (low, base, high) meaning an honest ~80% interval (p10..p90), each with a grade.
Wide ranges are the default: a range narrower than ratio 1.5 on an estimated input is flagged.
Inputs share a latent "optimism" factor so errors do not cancel: good demand and low churn
tend to be wrong together. The model INFORMS (display + experiment choice); it never sets the verdict.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from statistics import NormalDist
from typing import Optional

Z90 = NormalDist().inv_cdf(0.9)  # 1.2816


@dataclass
class Rng:
    low: float
    base: float
    high: float
    grade: str = "estimate"
    down_is_good: bool = False   # churn, costs: a high draw is bad

    def narrow(self) -> bool:
        return self.grade == "estimate" and self.low > 0 and self.high / self.low < 1.5


def what_must_be_true(target_year: float, price_year: float, buyers: float, churn_monthly: float,
                      horizon_months: int = 36) -> dict:
    """From the revenue target back to what has to be true."""
    need = target_year / price_year
    share = need / buyers if buyers else float("inf")
    c = churn_monthly
    # steady adds needed per month to reach `need` customers after `horizon` months, given churn
    geo = sum((1 - c) ** k for k in range(horizon_months)) if c > 0 else horizon_months
    adds = need / geo
    ceiling_customers = lambda n: n / c if c > 0 else float("inf")
    return {"customers_needed": need, "share_of_reachable_buyers": share, "new_customers_per_month_needed": adds,
            "monthly_revenue_ceiling_per_1_new_customer_per_month": (price_year / 12) * (1 / c if c > 0 else float("inf"))}


def _draw(r: Rng, z: float) -> float:
    if r.low <= 0 or r.high <= 0:
        return r.base
    mu = (math.log(r.low) + math.log(r.high)) / 2
    sd = (math.log(r.high) - math.log(r.low)) / (2 * Z90)
    return math.exp(mu + sd * z)


def trajectory(adds_per_month: float, churn: float, price_year: float, launch_month: float, buyers: float,
               fixed_monthly: float, mvp_cash: float, months: int = 36, ramp: int = 6, max_share: float = 0.3) -> dict:
    cust, cash, min_cash, rev = 0.0, -mvp_cash, -mvp_cash, []
    first_rev = None
    for t in range(1, months + 1):
        live = t - launch_month
        add = adds_per_month * min(1.0, max(0.0, live) / ramp) if live > 0 else 0.0
        cust = min(cust * (1 - churn) + add, buyers * max_share)
        mrr = cust * price_year / 12
        if first_rev is None and cust >= 1:
            first_rev = t
        cash += mrr - fixed_monthly
        min_cash = min(min_cash, cash)
        rev.append(mrr)
    return {"mrr": rev, "first_revenue_month": first_rev, "peak_cash_out": -min_cash, "customers": cust}


def simulate(inp: dict[str, Rng], price_year: float, buyers: float, target_year: float,
             n: int = 4000, seed: int = 7, rho: float = 0.4, months: int = 36) -> dict:
    """inp keys: adds_per_month, churn_monthly (fraction), launch_weeks, fixed_monthly, mvp_cash."""
    rnd = random.Random(seed)
    out = {"m12": [], "m24": [], "m36": [], "first": [], "cash": []}
    hit = 0
    for _ in range(n):
        z0 = rnd.gauss(0, 1)
        def z(r: Rng) -> float:
            e = rnd.gauss(0, 1)
            zz = math.sqrt(rho) * z0 + math.sqrt(1 - rho) * e
            return -zz if r.down_is_good else zz     # optimism helps demand, lowers churn and costs
        v = {k: _draw(r, z(r)) for k, r in inp.items()}
        tr = trajectory(v["adds_per_month"], v["churn_monthly"], price_year, v["launch_weeks"] / 4.33, buyers,
                        v["fixed_monthly"], v["mvp_cash"], months)
        out["m12"].append(tr["mrr"][11]); out["m24"].append(tr["mrr"][23]); out["m36"].append(tr["mrr"][months - 1])
        out["first"].append(tr["first_revenue_month"] if tr["first_revenue_month"] is not None else months + 1)
        out["cash"].append(tr["peak_cash_out"])
        if tr["mrr"][months - 1] * 12 >= target_year:
            hit += 1
    q = lambda xs, p: sorted(xs)[min(len(xs) - 1, int(p * len(xs)))]
    pct = lambda xs: {"p10": q(xs, .1), "p50": q(xs, .5), "p90": q(xs, .9)}
    return {"mrr_month12": pct(out["m12"]), "mrr_month24": pct(out["m24"]), "mrr_month36": pct(out["m36"]),
            "first_revenue_month": pct(out["first"]), "peak_cash_out": pct(out["cash"]),
            "p_reach_target_year3": hit / n, "n": n, "seed": seed, "rho": rho,
            "flags": [f"{k}: range narrower than 1.5x on an estimate" for k, r in inp.items() if r.narrow()]}


def sensitivity(inp: dict[str, Rng], price_year: float, buyers: float, target_year: float, months: int = 36) -> list[dict]:
    """One-at-a-time swing of year-3 annualised revenue, others at base. `flips` = the target is crossed
    inside the input's own range, i.e. learning this input could change the answer."""
    def run(over: dict) -> float:
        v = {k: r.base for k, r in inp.items()}
        v.update(over)
        tr = trajectory(v["adds_per_month"], v["churn_monthly"], price_year, v["launch_weeks"] / 4.33, buyers,
                        v["fixed_monthly"], v["mvp_cash"], months)
        return tr["mrr"][months - 1] * 12
    rows = []
    for k, r in inp.items():
        lo, hi = run({k: r.low}), run({k: r.high})
        a, b = min(lo, hi), max(lo, hi)
        rows.append({"input": k, "year3_at_low": lo, "year3_at_high": hi, "swing": b - a,
                     "flips": a < target_year <= b, "grade": r.grade})
    rows.sort(key=lambda x: -x["swing"])
    return rows


def pick_experiment_input(sens: list[dict]) -> Optional[str]:
    """The input worth testing first: it can flip the decision and rests on an estimate; biggest swing wins."""
    for row in sens:
        if row["flips"] and row["grade"] == "estimate":
            return row["input"]
    for row in sens:
        if row["flips"]:
            return row["input"]
    return None
