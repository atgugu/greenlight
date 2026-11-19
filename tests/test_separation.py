"""Known-good vs known-bad fixtures: the tool must be able to say yes, and must say no for the right reasons.
Offline and synthetic; real-agent screens are a separate, slower check."""
from engine import score
from engine.cli import RANK
from tests.helpers import REG, IDEA, GOOD_CLAIMS, good_entries, claim


def card(entries, claims=None, scale="L1"):
    return score.evaluate({**IDEA, "scale": scale}, REG, entries, claims if claims is not None else GOOD_CLAIMS)


def key(c):
    wk = next((r["value"] for r in c["rows"] if r["id"] == "weeks_to_first_customer"), None)
    return (RANK[c["verdict"]], c["gates"]["NOGO"], wk if isinstance(wk, (int, float)) else 1e9)


def variants():
    good = []
    g1 = good_entries(); good.append(card(g1))
    g2 = good_entries(); g2["weeks_to_first_customer"] = {"value": 9, "claims": ["v2"]}; g2["revenue_year3"] = {"value": 90000, "claims": ["v5"]}; good.append(card(g2))
    g3 = good_entries(); g3["mvp_cash_eur"] = {"value": 6000, "claims": ["v4"]}; g3["weeks_to_first_customer"] = {"value": 10, "claims": ["v2"]}; good.append(card(g3))
    bad = []
    b1 = good_entries(); b1["ltv_cac"] = {"value": 0.5, "claims": ["v3"]}; bad.append(card(b1))                      # verified FATAL
    b2 = good_entries(); b2["legal_class"] = {"value": "unacceptable", "claims": ["why1"]}; bad.append(card(b2))       # prohibited
    b3 = {k: {"value": v["value"], "assumptions": ["guess"]} for k, v in good_entries().items() if "value" in v}       # everything a guess
    bad.append(card(b3, claims=[]))
    return good, bad


def test_known_good_are_not_all_deferred_or_killed():
    good, _ = variants()
    assert [c["verdict"] for c in good].count("GO") >= 2, [c["verdict"] for c in good]


def test_known_bad_are_never_go():
    _, bad = variants()
    assert all(c["verdict"] != "GO" for c in bad), [c["verdict"] for c in bad]
    assert bad[0]["verdict"] == "NO-GO" and bad[1]["verdict"] == "NO-GO"


def test_all_guesses_cannot_approve_or_kill():
    _, bad = variants()
    assert bad[2]["verdict"] in ("DEFER", "PIVOT") and bad[2]["tags"]["FATAL"] == 0


def test_board_ranks_every_good_above_every_bad():
    good, bad = variants()
    worst_good = max(key(c) for c in good if c["verdict"] == "GO")
    assert all(key(c) > worst_good for c in bad)
