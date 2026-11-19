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
                        "factor": "qualified_buyers", "strength": "money", "about": {"entity": "Pro plan", "unit": "per user per month"}}],
            "factors": {"qualified_buyers": {"value": 4200, "claims": ["c1"]},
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


def test_answer_and_lint_verdict(ws, capsys):
    submit(ws, capsys, result()); cli.main(["score", "t1"]); capsys.readouterr()
    cli.main(["answer", "t1", "own_audience", "40"]); capsys.readouterr()
    vp = ws / "ideas/t1/verdict.md"
    vp.write_text("## Killer finding\nThe plan costs 49 EUR per user per month [c:market.c1].\n## Base rate\nx\n## Strongest case for\nx\n"
                  "## Strongest case against\nx\n## Next four weeks\nx\n## Cheapest experiment\nx\n")
    assert cli.main(["lint-verdict", "t1"]) == 0; capsys.readouterr()
    vp.write_text(vp.read_text() + "Revenue will reach €90M [c:nope].\n")
    assert cli.main(["lint-verdict", "t1"]) == 1
    out = capsys.readouterr().out
    assert "untraced_number" in out and "dangling_claim" in out


def test_report_and_board_html_render_and_escape(ws, capsys):
    r = result()
    r["claims"][0]["quote"] = "the Pro plan costs 49 EUR per user per month"
    submit(ws, capsys, r); cli.main(["score", "t1"]); capsys.readouterr()
    (ws / "ideas/t1/verdict.md").write_text("## Killer finding\n<script>alert(1)</script> costs 49 EUR [c:market.c1]\n")
    cli.main(["report", "t1"]); cli.main(["board", "--html"]); capsys.readouterr()
    rep = (ws / "ideas/t1/report.html").read_text()
    assert "<script>alert" not in rep and "&lt;script&gt;" in rep and "claim-market.c1" in rep
    assert "t1" in (ws / "board.html").read_text()


def test_thin_about_is_flagged(ws, capsys):
    r = result(); r["claims"][0]["about"] = {"geo": "DE"}
    out = submit(ws, capsys, r)
    assert any(v["kind"] == "claim_about_thin" for v in out["violations"])


def test_experiment_has_its_own_metric_and_does_not_touch_factors(ws, capsys):
    """Regression: an experiment used to be tied to a factor, so '2 signed pilots' could be scored as a price ratio of 2."""
    submit(ws, capsys, result()); cli.main(["score", "t1"]); capsys.readouterr()
    cli.main(["experiment", "t1", "30 contacts offered a paid pilot", "--metric", "signed paid pilots out of 30 contacts", "--pass", ">=2"]); capsys.readouterr()
    before = (ws / "ideas/t1/factors.json").read_text()
    cli.main(["evidence", "t1", "--experiment", "e1", "--value", "3", "--proof", "pilots.csv", "--log"])
    out = capsys.readouterr().out
    assert "e1 PASSED" in out and "signed paid pilots" in out and "pre-registered" in out
    assert (ws / "ideas/t1/factors.json").read_text() == before                  # the experiment result alone changes no scorecard row
    cli.main(["evidence", "t1", "--factor", "paying_today", "--value", "2.5", "--strength", "money", "--proof", "stripe-export.csv", "--note", "3 deposits"])
    capsys.readouterr()
    card = json.loads((ws / "ideas/t1/scorecard.json").read_text())
    row = next(r for r in card["rows"] if r["id"] == "paying_today")
    assert row["grade"] == "verified" and row["strength"] == "money" and row["result"] == "GO"
    assert (ws / "ledger.jsonl").read_text().strip()


def test_evidence_needs_exactly_one_target(ws, capsys):
    with pytest.raises(SystemExit):
        cli.main(["evidence", "t1", "--value", "1"])
    with pytest.raises(SystemExit):
        cli.main(["evidence", "t1", "--value", "1", "--factor", "paying_today", "--experiment", "e1"])


def test_evidence_without_proof_is_not_verified(ws, capsys):
    submit(ws, capsys, result())
    cli.main(["evidence", "t1", "--factor", "paying_today", "--value", "2.5", "--strength", "money"])
    out = capsys.readouterr().out
    assert "cannot approve or kill" in out
    card = json.loads((ws / "ideas/t1/scorecard.json").read_text())
    row = next(r for r in card["rows"] if r["id"] == "paying_today")
    assert row["grade"] == "founder-stated" and row["result"] == "WATCH" and row["capped"]


def _write_entries(ws, extra=None):
    d = ws / "ideas/t1"
    e = {"qualified_buyers": {"value": 2000, "assumptions": ["x"]}, "new_customers_per_month": {"value": 2, "range": [0.5, 6], "assumptions": ["x"]},
         "churn_monthly_pct": {"value": 3, "range": [1.5, 8], "assumptions": ["x"]}, "weeks_to_first_customer": {"value": 10, "range": [6, 30], "assumptions": ["x"]},
         "mvp_weeks": {"value": 8, "range": [4, 20], "assumptions": ["x"]}, "fixed_monthly_eur": {"value": 200, "range": [100, 500], "assumptions": ["x"]},
         "mvp_cash_eur": {"value": 2000, "range": [800, 6000], "assumptions": ["x"]}}
    e.update(extra or {})
    (d / "factors.json").write_text(json.dumps(e)); (d / "claims.json").write_text("[]")


def test_model_block_in_scorecard(ws, capsys):
    _write_entries(ws)
    cli.main(["score", "t1"])
    out = capsys.readouterr().out
    assert "MUST BE TRUE" in out and "MONEY MODEL" in out and "informs only" in out
    card = json.loads((ws / "ideas/t1/scorecard.json").read_text())
    assert card["model"]["simulation"]["n"] == 4000 and card["model"]["experiment_input"] in (None, "adds_per_month", "churn_monthly", "launch_weeks", "fixed_monthly", "mvp_cash")


def test_model_is_deterministic_across_runs(ws, capsys):
    _write_entries(ws)
    cli.main(["score", "t1"]); a = capsys.readouterr().out
    cli.main(["score", "t1"]); b = capsys.readouterr().out
    assert a.replace(a.split("\n")[1], "") == b.replace(b.split("\n")[1], "")


def test_model_reports_missing_inputs(ws, capsys):
    cli.main(["score", "t1"])
    assert "not run — missing inputs" in capsys.readouterr().out


def test_bad_range_flagged(ws, capsys):
    r = result(); r["factors"]["qualified_buyers"]["range"] = [5000, 6000]
    out = submit(ws, capsys, r)
    assert any(v["kind"] == "bad_range" for v in out["violations"])


def test_parallel_submits_do_not_lose_updates(ws, capsys, monkeypatch):
    """Regression: parallel roles used to overwrite each other's claims.json (read, slow network check, write)."""
    import threading, time
    real = V.check_claims
    def slow(claims, snap_dir=None, fetcher=None, workers=8):
        time.sleep(0.15)                       # widen the old read-modify-write window
        return real(claims, snap_dir=snap_dir, fetcher=fetcher, workers=workers)
    monkeypatch.setattr(V, "check_claims", slow)
    roles = {"market": "qualified_buyers", "demand": "buyer_voices", "build": "mvp_cash_eur", "channels": "weeks_to_first_customer", "rules": "legal_class"}
    def mk(role, fid):
        a = good_analysis().replace("[c:c1]", "[c:c1]")
        facs = {f: {"value": None, "note": "none"} for f in __import__("engine.factors", fromlist=["x"]).role_factors(__import__("engine.factors", fromlist=["x"]).load(), role)}
        facs[fid] = {"value": 3, "claims": ["c1"]}
        r = {"analysis": a, "claims": [{"id": "c1", "url": f"https://v{role}.example.com/p", "quote": "the Pro plan costs 49 EUR per user per month",
                                         "value": "49 EUR", "factor": fid, "strength": "money", "about": {"entity": "Pro plan", "unit": "per user per month"}}], "factors": facs}
        p = ws / f"{role}.json"; p.write_text(json.dumps(r)); return p
    paths = {r: mk(r, f) for r, f in roles.items()}
    ts = [threading.Thread(target=cli.main, args=(["submit", "t1", r, str(p)],)) for r, p in paths.items()]
    [t.start() for t in ts]; [t.join() for t in ts]
    claims = json.loads((ws / "ideas/t1/claims.json").read_text())
    assert len(claims) == 5 and all(c["check"]["status"] == "VERIFIED" for c in claims), [(c["id"], c.get("check")) for c in claims]
    st = json.loads((ws / "ideas/t1/state.json").read_text())
    assert set(st["roles"]) == set(roles)
    facs = json.loads((ws / "ideas/t1/factors.json").read_text())
    assert all(f in facs for f in roles.values())


def test_abridged_scorecard_keeps_decisive_rows(ws, capsys):
    from engine import render, factors as F
    _write_entries(ws)
    cli.main(["score", "t1"]); capsys.readouterr()
    card = json.loads((ws / "ideas/t1/scorecard.json").read_text())
    full = render.scorecard_text(card, F.load(), "d")
    short = render.scorecard_text(card, F.load(), "d", abridged=True)
    assert len(short) < len(full) and "VERDICT" in short and "DIMENSIONS" in short


def test_claim_shards_partition_the_list_even_as_verdicts_arrive(ws, capsys):
    d = ws / "ideas/t1"
    claims = [{"id": f"r.c{i:02d}", "url": "u", "quote": "q", "value": "1", "check": {"status": "VERIFIED"}} for i in range(23)]
    (d / "claims.json").write_text(json.dumps(claims))
    seen = []
    for shard in range(3):
        cli.main(["claims", "t1", "--pending", "--shard", str(shard), "--of", "3"])
        out = json.loads(capsys.readouterr().out)
        seen += [c["id"] for c in out]
        # a sibling reviewer records verdicts between slices: must not shift anyone else's shard
        sup = [{"id": c["id"], "support": "confirmed"} for c in out]
        (ws / "s.json").write_text(json.dumps(sup)); cli.main(["support", "t1", str(ws / "s.json")]); capsys.readouterr()
    assert sorted(seen) == sorted(c["id"] for c in claims)


def test_verdict_lint_accepts_roundings_but_not_inventions(ws, capsys):
    _write_entries(ws, {"mvp_cash_eur": {"value": 5571.64, "range": [3000, 12000], "assumptions": ["x"]}})
    cli.main(["score", "t1"]); capsys.readouterr()
    vp = ws / "ideas/t1/verdict.md"
    base = "## Killer finding\n%s\n## Base rate\nx\n## Strongest case for\nx\n## Strongest case against\nx\n## Next four weeks\nx\n## Cheapest experiment\nx\n"
    vp.write_text(base % "MVP cash is about €5,572 [E: from the build analysis].")
    assert cli.main(["lint-verdict", "t1"]) == 0; capsys.readouterr()
    vp.write_text(base % "MVP cash is about €123,457.")
    assert cli.main(["lint-verdict", "t1"]) == 1


def test_readme_scorecard_matches_showcase():
    """The README hero block is generated from the showcase scorecard; it must never drift."""
    from engine import render, factors as F
    root = Path(__file__).resolve().parent.parent
    card = json.loads((root / "examples/showcase/ideas/aiact-saas-de/scorecard.json").read_text())
    want = "```\n" + render.scorecard_text(card, F.load(), (card.get("scored_at") or "")[:10], abridged=True) + "\n```"
    text = (root / "README.md").read_text()
    got = text[text.index(cli.SC_START) + len(cli.SC_START): text.index(cli.SC_END)].strip("\n")
    assert got == want, "README scorecard block is stale: run `python3 gl.py --home examples/showcase readme-sync aiact-saas-de`"


def _hunter_file(ws, cands):
    p = ws / "h.json"; p.write_text(json.dumps({"candidates": cands})); return p


def test_scout_keeps_verified_drops_fake_and_duplicates(ws, capsys):
    good = {"neutral": "Small accounting firms pay a monthly fee for invoice checking software", "buyer": "accounting firms", "signal": "tenders",
            "strength": "money", "claims": [{"id": "c1", "url": "https://v.example.com/p", "quote": "the Pro plan costs 49 EUR per user per month", "value": "49 EUR",
                                             "about": {"entity": "Pro plan", "unit": "per user per month"}}]}
    fake = dict(good, neutral="Dentists pay for appointment reminder software every month", claims=[dict(good["claims"][0], quote="the Pro plan costs 5 EUR per user per month", value="5 EUR")])
    dup = dict(good, neutral="Small accounting firms pay monthly fee for invoice checking software tools")
    cli.main(["scout-submit", "tenders", str(_hunter_file(ws, [good, fake, dup]))])
    out = json.loads(capsys.readouterr().out)
    assert out["kept"] == ["tenders-1"] and out["dropped_no_verified_quote"] == 1 and out["dropped_duplicate"] == 1
    cli.main(["candidates"]); assert "tenders-1" in capsys.readouterr().out


def test_scout_dedups_against_existing_ideas_and_promote(ws, capsys):
    cli.main(["new", "Small accounting firms pay a monthly fee for invoice checking software", "--slug", "acct"]); capsys.readouterr()
    c = {"neutral": "Small accounting firms pay a monthly fee for invoice checking software", "signal": "tenders", "strength": "money",
         "claims": [{"id": "c1", "url": "https://v.example.com/p", "quote": "the Pro plan costs 49 EUR per user per month", "value": "49 EUR", "about": {"entity": "Pro plan", "unit": "x"}}]}
    cli.main(["scout-submit", "tenders", str(_hunter_file(ws, [c]))])
    assert json.loads(capsys.readouterr().out)["dropped_duplicate"] == 1
    c2 = dict(c, neutral="Landlords in Germany pay for rent increase letter generators every year")
    cli.main(["scout-submit", "tenders", str(_hunter_file(ws, [c2]))]); capsys.readouterr()
    cli.main(["promote", "tenders-1", "--price", "600"]); capsys.readouterr()
    assert (ws / "ideas/landlords-in-germany-pay-for-rent/idea.yaml").exists()


def test_next_stops_when_a_role_keeps_failing_and_caps_judge_runs(ws, capsys):
    d = ws / "ideas/t1"
    cli.main(["prereg", "t1"]); capsys.readouterr()
    (d / "state.json").write_text(json.dumps({"roles": {"demand": {"status": "needs_fix", "violations": 3, "attempts": 3}}}))
    cli.main(["next", "t1"])
    assert json.loads(capsys.readouterr().out)["action"] == "stop"
    done = {r: {"status": "done", "violations": 0, "attempts": 0} for r in cli.ROLE_ORDER}
    (d / "state.json").write_text(json.dumps({"roles": done, "judge_runs": 2}))
    (d / "claims.json").write_text(json.dumps([{"id": "a.c1", "url": "u", "quote": "q", "value": "1", "check": {"status": "VERIFIED"}}]))
    cli.main(["next", "t1"])
    out = json.loads(capsys.readouterr().out)
    assert out["action"] == "stop" and "judge already ran" in out["reason"]


def test_readme_indicator_table_matches_registry():
    """The README's indicator table is generated from factors.yaml; it must never drift."""
    root = Path(__file__).resolve().parent.parent
    text = (root / "README.md").read_text()
    got = text[text.index(cli.G_START) + len(cli.G_START): text.index(cli.G_END)].strip("\n")
    assert got == cli.gates_markdown("L1"), "README indicator table is stale: run `python3 gl.py --home examples/showcase readme-sync aiact-saas-de`"
