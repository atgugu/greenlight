"""Known-good vs known-bad fixtures: the tool must be able to say yes, and must say no for the right reasons.
Offline and synthetic; real-agent screens are a separate, slower check."""
from engine import score
from engine.cli import RANK
from tests.helpers import REG, IDEA, GOOD_CLAIMS, good_entries, claim, _src


def card(entries, claims=None, scale="L1"):
    return score.evaluate({**IDEA, "scale": scale}, REG, entries, claims if claims is not None else GOOD_CLAIMS)


def key(c):
    wk = next((r["value"] for r in c["rows"] if r["id"] == "weeks_to_first_customer"), None)
    return (RANK[c["verdict"]], c["gates"]["NOGO"], wk if isinstance(wk, (int, float)) else 1e9)


def variants():
    good = []
    g1 = good_entries(); good.append(card(g1))
    ex = [_src("f9", None, "9"), _src("r90", None, "90000"), _src("k6", None, "6000"), _src("f10", None, "10")]
    g2 = good_entries(); g2["weeks_to_first_customer"] = {"value": 9, "claims": ["f9"]}; g2["revenue_year3"] = {"value": 90000, "claims": ["r90"]}; good.append(card(g2, GOOD_CLAIMS + ex))
    g3 = good_entries(); g3["mvp_cash_eur"] = {"value": 6000, "claims": ["k6"]}; g3["weeks_to_first_customer"] = {"value": 10, "claims": ["f10"]}; good.append(card(g3, GOOD_CLAIMS + ex))
    bad = []
    b1 = good_entries(); b1["ltv_cac"] = {"value": 0.5, "claims": ["lb"]}; bad.append(card(b1, GOOD_CLAIMS + [_src("lb", None, "0.5")]))   # verified FATAL
    b2 = good_entries(); b2["revenue_year3"] = {"value": 9000, "claims": ["rb"]}; bad.append(card(b2, GOOD_CLAIMS + [_src("rb", None, "9000")]))  # below the floor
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


def test_an_audit_alone_cannot_reach_go_but_proof_backed_evidence_can():
    """Required gates are projections, so agent output marks them as estimates and the verdict stays short of GO.
    Only proof-backed evidence (an experiment with a proof file) lifts them, which is the point of the evidence loop."""
    e = {k: dict(v) for k, v in good_entries().items()}
    required = [f for f in REG.required if f in e]      # buyer_voices is engine-counted from claims, not an agent row
    for fid in required:
        e[fid] = {"value": e[fid]["value"], "assumptions": ["projection, no source"]}
    assert card(e)["verdict"] != "GO"
    for fid in required:
        e[fid] = {"value": good_entries()[fid]["value"], "experiment": True, "strength": "money", "proof": "export.csv"}
    assert card(e)["verdict"] == "GO"


def test_board_ranks_every_good_above_every_bad():
    good, bad = variants()
    worst_good = max(key(c) for c in good if c["verdict"] == "GO")
    assert all(key(c) > worst_good for c in bad)
