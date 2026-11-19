"""Every indicator must earn its place. These invariants keep vague, unverifiable or duplicate indicators out."""
import re

import pytest

from engine import factors as F

REG = F.load()
ALL = list(REG.factors.values())


@pytest.mark.parametrize("f", ALL, ids=lambda f: f["id"])
def test_every_indicator_has_a_plain_label_and_a_reason(f):
    assert len(f["label"]) <= 36, f"{f['id']}: label too long to read at a glance"
    assert len(f.get("why", "")) >= 25 and len(f["why"]) <= 130, f"{f['id']}: needs a one-line reason it exists"


@pytest.mark.parametrize("f", [f for f in ALL if f["kind"] == "gate"], ids=lambda f: f["id"])
def test_every_gate_has_a_unit_bands_and_a_generated_bar(f):
    assert f.get("unit"), "a gate must say what it measures"
    assert "bar" not in f, "bars are generated from the bands so they cannot drift"
    for scale in f.get("scales", REG.raw["scales"]):
        assert F.bands_for(f, scale), f"{f['id']} has no thresholds at {scale}"
        assert F.bar_text(f, scale)


def test_no_self_rated_vibe_scales():
    """1-5 'how good is it' ratings cannot be verified and moved no decision; they were removed."""
    assert not [f["id"] for f in ALL if f.get("type") == "scale5"]


def test_every_profile_factor_feeds_a_threshold_the_model_or_the_founder():
    feeds_model = {"new_customers_per_month", "churn_monthly_pct", "fixed_monthly_eur"}
    for f in ALL:
        if f["kind"] == "profile":
            assert f.get("bands") or f["id"] in feeds_model or f["id"] in {"ops_hours_per_week"}, f"{f['id']} decides nothing"


def test_agent_factors_belong_to_a_role_and_computed_ones_are_actually_computed():
    from engine import derive
    src = open(derive.__file__).read() + open(F.__file__.replace("factors.py", "score.py")).read()
    for f in ALL:
        if f["assessor"] == "agent" and not f.get("scales"):
            assert F.role_of(REG, f["id"]), f"{f['id']} is agent-assessed but no role owns it"
        if f["assessor"] == "computed":
            assert f["id"] in src or f.get("count_claims"), f"{f['id']} is 'computed' but nothing computes it"


def test_founder_questions_are_concrete():
    for f in ALL:
        if f["assessor"] == "founder":
            assert f.get("question") and f.get("unit"), f"{f['id']}: a founder question needs wording and a unit"


def test_bars_match_the_thresholds_that_decide_the_result():
    """Probe the bands around every threshold the bar mentions: the bar's 'no-go' side must really produce NO-GO."""
    f = REG.factors["qualified_buyers"]
    assert F.match_band(F.bands_for(f, "L1"), 29)["res"] == "NOGO" and "no-go <30" in F.bar_text(f, "L1")
    assert F.match_band(F.bands_for(f, "L1"), 150)["res"] == "GO"
