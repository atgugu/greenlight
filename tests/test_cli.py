import json
from pathlib import Path

import pytest

from engine import cli, state as ST, verify as V

PAGE = V.Page(url="x", status="OK", fetched_at="2026-11-19T00:00:00Z", text=(
    "Pricing: the Pro plan costs 49 EUR per user per month. The registry lists 4,200 companies "
    "with 10 to 49 employees in section J62. Annual churn in this segment is about 12 percent."))


@pytest.fixture
def ws(tmp_path, monkeypatch):
    monkeypatch.setenv("GL_HOME", str(tmp_path))
    monkeypatch.setattr(V, "fetch", lambda url, **kw: V.Page(url=url, status="OK", text=PAGE.text, fetched_at=PAGE.fetched_at))
    cli.main(["init"])
    cli.main(["new", "A neutral idea statement", "--slug", "t1", "--price", "2000"])
    return tmp_path


def good_analysis(extra=""):
    return ("## Base rate\nReference class: small B2B tools; see [c:c1].\n## Findings\nThe plan costs 49 EUR per user per month [c:c1].\n"
            "## Could not find\nNo public churn for the niche.\n## What would change this\nA cheaper plan.\n" + extra)


def submit(ws, capsys, result, role="market"):
    p = ws / "r.json"
    p.write_text(json.dumps(result))
    cli.main(["submit", "t1", role, str(p)])
    out = capsys.readouterr().out
    return json.loads(out[out.index("{"):])


def result(quote="the Pro plan costs 49 EUR per user per month", value="49 EUR", analysis=None):
    return {"analysis": analysis or good_analysis(),
            "claims": [{"id": "c1", "url": "https://vendor.example.com/pricing", "quote": quote, "value": value,
                        "factor": "qualified_buyers", "strength": "money", "about": {"entity": "Pro plan"}}],
            "factors": {"qualified_buyers": {"value": 4200, "claims": ["c1"]},
                        "buyer_tier": {"value": "small_business", "claims": ["c1"]},
                        "market_direction": {"value": None, "note": "searched Eurostat, nothing on direction"}}}


def test_clean_submit_verifies_claim(ws, capsys):
    out = submit(ws, capsys, result())
    assert out["ok"], out["violations"]
    assert out["claim_status"]["VERIFIED"] == 1
    claims = json.loads((ws / "ideas/t1/claims.json").read_text())
    assert claims[0]["id"] == "market.c1" and claims[0]["check"]["status"] == "VERIFIED"


def test_planted_fake_quote_is_rejected(ws, capsys):
    out = submit(ws, capsys, result(quote="the Pro plan costs 19 EUR per user per month", value="19 EUR"))
    assert not out["ok"]
    assert any(v["kind"] == "claim_quote_not_found" for v in out["violations"])


def test_wrong_role_factor_rejected(ws, capsys):
    r = result()
    r["factors"]["ltv_cac"] = {"value": 5, "assumptions": ["guess"]}
    out = submit(ws, capsys, r)
    assert any(v["kind"] == "wrong_role_factor" for v in out["violations"])


def test_uncited_number_and_banned_phrase_flagged(ws, capsys):
    out = submit(ws, capsys, result(analysis=good_analysis("This is a huge market worth €50M a year.\n")))
    kinds = {v["kind"] for v in out["violations"]}
    assert "banned_phrase" in kinds and "number_without_receipt" in kinds


def test_math_line_recomputed(ws, capsys):
    out = submit(ws, capsys, result(analysis=good_analysis("MATH: 4200 * 0.05 = 300\n")))
    assert any(v["kind"] == "math_mismatch" for v in out["violations"])


def test_missing_rows_reported(ws, capsys):
    r = result(); del r["factors"]["market_direction"]
    out = submit(ws, capsys, r)
    assert any(v["kind"] == "missing_rows" for v in out["violations"])


def test_score_runs_and_is_defer_without_required_evidence(ws, capsys):
    submit(ws, capsys, result())
    cli.main(["score", "t1"])
    out = capsys.readouterr().out
    assert "VERDICT   DEFER" in out and "GREENLIGHT  t1" in out
    assert (ws / "ideas/t1/scorecard.json").exists()


def test_what_must_be_true_is_derived(ws, capsys):
    submit(ws, capsys, result())
    cli.main(["score", "t1"]); capsys.readouterr()
    card = json.loads((ws / "ideas/t1/scorecard.json").read_text())
    row = next(r for r in card["rows"] if r["id"] == "customers_vs_buyers")
    assert row["value"] == pytest.approx(30 / 4200, rel=1e-3)


def test_rescore_other_scale_does_not_overwrite(ws, capsys):
    submit(ws, capsys, result())
    cli.main(["score", "t1"]); capsys.readouterr()
    before = (ws / "ideas/t1/scorecard.json").read_text()
    cli.main(["score", "t1", "--scale", "L3"]); capsys.readouterr()
    assert (ws / "ideas/t1/scorecard.json").read_text() == before


def test_board_ranks(ws, capsys):
    submit(ws, capsys, result()); cli.main(["score", "t1"]); capsys.readouterr()
    cli.main(["board"])
    assert "t1" in capsys.readouterr().out
