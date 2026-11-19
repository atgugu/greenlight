import pytest
from engine.model import Rng, what_must_be_true, trajectory, simulate, sensitivity, pick_experiment_input


def test_what_must_be_true_hand_computed():
    w = what_must_be_true(60000, 2000, 1000, 0.0, 36)
    assert w["customers_needed"] == 30 and w["share_of_reachable_buyers"] == pytest.approx(0.03)
    assert w["new_customers_per_month_needed"] == pytest.approx(30 / 36)
    w2 = what_must_be_true(60000, 2000, 1000, 0.05, 36)
    assert w2["new_customers_per_month_needed"] > w["new_customers_per_month_needed"]


def test_trajectory_no_churn_hand_computed():
    # launch at month 0, ramp 1 => 10 adds/month from month 1; price 1200/yr = 100/month per customer
    tr = trajectory(10, 0.0, 1200, 0, 10_000, 0, 0, months=12, ramp=1)
    assert tr["customers"] == pytest.approx(120) and tr["mrr"][11] == pytest.approx(12000)
    assert tr["first_revenue_month"] == 1


def test_trajectory_churn_steady_state():
    tr = trajectory(10, 0.1, 1200, 0, 1e9, 0, 0, months=200, ramp=1)
    assert tr["customers"] == pytest.approx(100, rel=0.01)       # adds / churn


def test_market_cap_binds():
    tr = trajectory(1000, 0.0, 1200, 0, 100, 0, 0, months=24, ramp=1, max_share=0.3)
    assert tr["customers"] == pytest.approx(30)


def test_cash_out_includes_mvp_and_fixed_costs():
    tr = trajectory(0, 0.0, 1200, 0, 1000, 100, 5000, months=10)
    assert tr["peak_cash_out"] == pytest.approx(5000 + 10 * 100)


INP = {"adds_per_month": Rng(1, 3, 8), "churn_monthly": Rng(0.03, 0.06, 0.12, down_is_good=True),
       "launch_weeks": Rng(8, 14, 30, down_is_good=True), "fixed_monthly": Rng(100, 200, 400, down_is_good=True),
       "mvp_cash": Rng(500, 1500, 5000, down_is_good=True)}


def test_simulation_is_seeded_and_ordered():
    a = simulate(INP, 2400, 2000, 60000, n=600, seed=3)
    b = simulate(INP, 2400, 2000, 60000, n=600, seed=3)
    assert a == b
    assert a["mrr_month24"]["p10"] <= a["mrr_month24"]["p50"] <= a["mrr_month24"]["p90"]
    assert 0 <= a["p_reach_target_year3"] <= 1


def test_correlation_widens_outcomes():
    wide = simulate(INP, 2400, 2000, 60000, n=1500, seed=5, rho=0.8)["mrr_month36"]
    narrow = simulate(INP, 2400, 2000, 60000, n=1500, seed=5, rho=0.0)["mrr_month36"]
    assert (wide["p90"] - wide["p10"]) > (narrow["p90"] - narrow["p10"])


def test_narrow_estimate_flagged():
    inp = dict(INP, adds_per_month=Rng(2.9, 3, 3.1))
    assert simulate(inp, 2400, 2000, 60000, n=50)["flags"]


def test_sensitivity_ranks_and_picks_flip_input():
    s = sensitivity(INP, 2400, 2000, 40000)
    assert s[0]["swing"] >= s[-1]["swing"]
    assert s[0]["input"] in ("adds_per_month", "churn_monthly")
    pick = pick_experiment_input(s)
    assert pick is None or any(r["input"] == pick and r["flips"] for r in s)
