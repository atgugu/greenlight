import copy
from engine import score, render
from engine.factors import math_ok, match_band
from tests.helpers import REG, IDEA, GOOD_CLAIMS, good_entries, claim, _src


def card(entries=None, claims=None, scale="L1"):
    return score.evaluate({**IDEA, "scale": scale}, REG, entries if entries is not None else good_entries(),
                          claims if claims is not None else GOOD_CLAIMS)


def test_registry_loads_and_is_consistent():
    assert len(REG.gates("L1")) >= 15
    assert all(g in REG.factors for g in REG.required)


def test_strong_verified_evidence_goes():
    c = card()
    assert c["verdict"] == "GO", c["reasons"]
    assert c["gates"]["UNKNOWN"] == 0


def test_missing_evidence_defers():
    c = card(entries={})
    assert c["verdict"] == "DEFER"
    assert any("required gates unknown" in r for r in c["reasons"])


def test_verified_fatal_is_no_go():
    e = good_entries(); e["ltv_cac"] = {"value": 0.6, "claims": ["bad"], "math": []}
    c = card(e, claims=GOOD_CLAIMS + [_src("bad", None, "0.6")])
    assert c["verdict"] == "NO-GO" and c["tags"]["FATAL"] == 1


def test_value_not_in_claim_is_not_verified():
    """Regression: attaching any verified claim to an unrelated value used to make the row 'verified' (and able to kill)."""
    e = good_entries(); e["ltv_cac"] = {"value": 0.6, "claims": ["v3"]}            # v3 is a buyer-voice claim about something else
    c = card(e)
    row = next(r for r in c["rows"] if r["id"] == "ltv_cac")
    assert row["grade"] == "estimate" and row["tag"] != "FATAL" and c["verdict"] != "NO-GO"


def test_math_must_trace_to_claims():
    e = good_entries(); e["ltv_cac"] = {"value": 6.0, "claims": ["l1"], "math": [{"expr": "1200/200", "result": 6}]}   # 200 has no claim
    assert next(r for r in card(e)["rows"] if r["id"] == "ltv_cac")["grade"] == "estimate"
    e["ltv_cac"] = {"value": 6.0, "claims": ["l1", "l2"], "math": [{"expr": "1200/200", "result": 6}]}
    assert next(r for r in card(e)["rows"] if r["id"] == "ltv_cac")["grade"] == "verified"


def test_counted_rows_ignore_agent_numbers():
    e = good_entries(); e["incumbent_bundles"] = {"value": 9, "note": "agent says nine"}
    row = next(r for r in card(e)["rows"] if r["id"] == "incumbent_bundles")
    assert row["value"] == 0                                                        # engine counted zero tagged claims


def test_redteam_fatal_needs_flagged_verified_claim():
    claims = GOOD_CLAIMS + [claim("rf1", "https://x.example.com/a", "redteam_open_fatals", fatal=True)]
    row = next(r for r in card(good_entries(), claims=claims)["rows"] if r["id"] == "redteam_open_fatals")
    assert row["value"] == 1 and row["tag"] == "FATAL"
    claims = GOOD_CLAIMS + [claim("rf2", "https://x.example.com/b", "redteam_open_fatals", fatal=False)]
    assert next(r for r in card(good_entries(), claims=claims)["rows"] if r["id"] == "redteam_open_fatals")["value"] == 0


def test_estimate_cannot_kill_or_approve():
    e = good_entries(); e["ltv_cac"] = {"value": 0.6, "assumptions": ["CAC guess"]}
    c = card(e)
    row = next(r for r in c["rows"] if r["id"] == "ltv_cac")
    assert row["grade"] == "estimate" and row["tag"] == "BLOCKER" and c["verdict"] != "NO-GO"
    e = good_entries(); e["ltv_cac"] = {"value": 9, "assumptions": ["CAC guess"]}
    row = next(r for r in card(e)["rows"] if r["id"] == "ltv_cac")
    assert row["result"] == "WATCH" and row["capped"]


def test_talk_alone_cannot_reach_go_on_paying_today():
    claims = [dict(c) for c in GOOD_CLAIMS]
    for c in claims:
        if c["id"] == "pay1":
            c["strength"] = "talk"
    c = card(claims=claims)
    row = next(r for r in c["rows"] if r["id"] == "paying_today")
    assert row["result"] == "WATCH"


def test_no_money_claim_caps_go_to_defer():
    claims = [dict(c, strength="talk") for c in GOOD_CLAIMS]
    c = card(claims=claims)
    assert c["verdict"] == "DEFER"


def test_single_origin_caps_go():
    claims = [dict(c, url=f"https://same.example.com/{i}") for i, c in enumerate(GOOD_CLAIMS)]
    assert card(claims=claims)["verdict"] == "DEFER"


def test_rejected_quote_is_not_evidence():
    claims = [dict(c) for c in GOOD_CLAIMS]
    for c in claims:
        if c["id"] in ("v0", "v1", "v2", "v3", "v4", "v5"):
            c["check"] = {"status": "QUOTE_NOT_FOUND"}
    c = card(claims=claims)
    assert c["receipts"]["rejected"] == 6
    row = next(r for r in c["rows"] if r["id"] == "buyer_voices")
    assert row["value"] == 0


def test_support_check_can_only_downgrade():
    claims = [dict(c) for c in GOOD_CLAIMS]
    claims[0]["support"] = "unsupported"
    assert score.claim_grade(claims[0]) == "unverified"
    assert score.claim_grade(dict(claims[1], support="confirmed")) == "verified"


def test_bad_arithmetic_makes_value_unknown():
    e = good_entries(); e["ltv_cac"] = {"value": 6.0, "claims": ["l1", "l2"], "math": [{"expr": "1200/200", "result": 60}]}
    row = next(r for r in card(e)["rows"] if r["id"] == "ltv_cac")
    assert row["result"] == "UNKNOWN" and "recompute" in row["note"]


def test_math_ok():
    assert math_ok("3 * 150k", 450000) and not math_ok("3 * 150k", 45000)
    assert math_ok("65*0.7*150,000", 6825000)
    assert not math_ok("__import__('os')", 1)


def test_two_blockers_pivot():
    e = good_entries()
    e["mvp_cash_eur"] = {"value": 30000, "claims": ["v4"]}
    e["cash_to_breakeven_eur"] = {"value": 90000, "claims": ["v5"]}
    c = card(e)
    assert c["verdict"] == "PIVOT" and c["tags"]["BLOCKER"] >= 2


def test_scale_changes_result():
    e = good_entries(); e["revenue_year3"] = {"value": 120000, "claims": ["r120"]}
    cl = GOOD_CLAIMS + [_src("r120", None, "120000")]
    assert card(e, claims=cl, scale="L1")["verdict"] == "GO"
    c3 = card(e, claims=cl, scale="L3")
    assert c3["verdict"] in ("NO-GO", "PIVOT", "DEFER") and c3["verdict"] != "GO"


def test_l3_investor_gates_unknown():
    c = card(scale="L3")
    ids = [r["id"] for r in c["rows"] if r["result"] == "UNKNOWN"]
    assert "comparable_rounds_12mo" in ids


def test_agent_judged_profile_factor_never_blocks():
    e = good_entries(); e["better_by_x"] = {"value": 1, "assumptions": ["x"]}
    row = next(r for r in card(e)["rows"] if r["id"] == "better_by_x")
    assert row["result"] == "WATCH" and row["tag"] == "RISK"


def test_render_has_all_groups():
    c = card()
    t = render.scorecard_text(c, REG, "2026-11-19")
    for title in ("DO PEOPLE WANT IT?", "CAN I REACH THEM?", "DOES THE MONEY WORK?", "CAN I BUILD IT?", "WHAT KILLS IT?", "DIMENSIONS"):
        assert title in t
    assert "VERDICT   GO" in t


def test_scorecard_is_deterministic():
    assert render.scorecard_text(card(), REG) == render.scorecard_text(card(), REG)
