"""gl: the greenlight command line."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

from . import factors as F, lint as L, render, report as R, score as S, state as ST, verify as V
from .derive import derive, model_inputs
from . import model as M

ROLE_ORDER = ["demand", "market", "competition", "channels", "economics", "build", "rules"]
SCREEN_ROLES = ["demand", "market", "rules"]
MAX_ATTEMPTS = 3
MAX_JUDGE_RUNS = 2


def _h(a) -> Path:
    return ST.home(getattr(a, "home", None))


def _out(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=1))


# ---------- init / new / prereg ----------

def cmd_init(a):
    h = _h(a)
    ST.init(h)
    print(f"workspace ready: {h}\nedit {h / 'greenlight.yaml'} (hours, runway, skills) — optional but it sharpens the founder-fit rows")


def cmd_new(a):
    h = _h(a)
    ST.init(h)
    reg = F.load()
    slug = a.slug or ST.slugify(a.neutral)
    if (ST.idea_dir(h, slug) / "idea.yaml").exists() and not a.force:
        raise SystemExit(f"idea exists: {slug} (use --force to overwrite)")
    prof = ST.profile(h)
    idea = {"slug": slug, "neutral": a.neutral, "scale": a.scale or prof.get("scale", "L1"), "geo": a.geo or prof.get("geo", "EU27"),
            "price_eur_per_year": a.price, "target_revenue_eur": a.target, "created": ST.now(), "stage": "new"}
    ST.save_idea(h, idea)
    if a.seed_file:
        d = ST.idea_dir(h, slug)
        shutil.copy(a.seed_file, d / "seed_private.txt")
    print(slug)


def _prereg_payload(reg: F.Registry, scale: str) -> dict:
    return {"scale": scale, "gates": {f["id"]: F.bands_for(f, scale) for f in reg.gates(scale)}, "required": reg.required}


def cmd_prereg(a):
    h = _h(a)
    reg = F.load()
    idea = ST.load_idea(h, a.slug)
    d = ST.idea_dir(h, a.slug)
    if (d / "prereg.json").exists() and not a.force:
        print(json.dumps(ST.read_json(d / "prereg.json", {}).get("hash")))
        return
    payload = _prereg_payload(reg, idea["scale"])
    kills = [{"id": f"k{i + 1}", "text": t} for i, t in enumerate(a.kill or [])]
    rec = {"frozen_at": ST.now(), "payload": payload, "kill_conditions": kills, "hash": ST.prereg_hash(payload)}
    ST.write_json(d / "prereg.json", rec)
    print(f"pre-registered {len(payload['gates'])} gates at {idea['scale']} + {len(kills)} kill conditions · hash {rec['hash']}")


# ---------- fetch / verify ----------

def cmd_fetch(a):
    p = V.fetch(a.url)
    if a.snapshot_to:
        V.save_snapshot(p, Path(a.snapshot_to))
    if p.status != "OK":
        print(f"[{p.status}] {p.note}", file=sys.stderr)
        return sys.exit(2)
    text = p.text if a.full else p.text[: a.max_chars]
    print(f"# via={p.via} fetched={p.fetched_at} chars={len(p.text)}\n{text}")


def cmd_verify(a):
    if a.claims:
        claims = json.loads(Path(a.claims).read_text())
        _out(V.check_claims(claims))
        return
    page = V.fetch(a.url)
    if page.status != "OK":
        _out({"status": "UNFETCHABLE", "note": page.status})
        return
    _out(V.verify_in_text(a.claim, page.text, [t for t in (a.context or "").split(",")]))


def cmd_brief(a):
    """Sanitized brief for a role: neutral statement, scale, price, kill conditions, factor rows. No pitch, no profile."""
    h = _h(a)
    reg = F.load()
    idea = ST.load_idea(h, a.slug)
    d = ST.idea_dir(h, a.slug)
    pre = ST.read_json(d / "prereg.json", {})
    scale = idea["scale"]
    L_ = []
    L_.append(f"# Brief — role `{a.role}` — idea `{a.slug}`\n")
    L_.append(f"Neutral statement: {idea['neutral']}")
    L_.append(f"Scale: {scale}   Geography: {idea.get('geo', 'EU27')}   Planned price per customer per year: "
              f"{('€%s' % idea['price_eur_per_year']) if idea.get('price_eur_per_year') else 'not set (use a stated assumption and say so)'}")
    if pre.get("kill_conditions"):
        L_.append("\nPre-registered kill conditions (look for evidence on each, for and against):")
        L_ += [f"- {k['text']}" for k in pre["kill_conditions"]]
    L_.append("\n## Your rows (fill every one)\n")
    skel = {}
    for fid in F.role_factors(reg, a.role):
        f = reg.factors[fid]
        if scale not in f.get("scales", reg.raw["scales"]):
            continue
        extra = ""
        if f.get("anchors"):
            extra = " Scale 1-5: " + "; ".join(f"{k} = {v}" for k, v in f["anchors"].items()) + "."
        if f.get("values"):
            extra = " Allowed: " + ", ".join(map(str, f["values"])) + "."
        if str(f.get("unit", "")).startswith("enum:"):
            extra = " Allowed: " + f["unit"][5:].replace("|", ", ") + "."
        bar = f" Bar at {scale}: {F.bar_text(f, scale)}." if f["kind"] == "gate" else ""
        auto = " (engine counts your verified claims tagged with this factor)" if f.get("count_claims") else ""
        L_.append(f"- `{fid}` — {f['label']}. Unit: {f.get('unit') or f.get('type', '')}.{bar}{extra}{auto}")
        skel[fid] = {"value": None, "claims": [], "note": ""}
    L_.append("\n## Result skeleton\n\n```json\n" + json.dumps({"analysis": "## Base rate\n...", "claims": [], "factors": skel}, indent=1) + "\n```")
    print("\n".join(L_))


# ---------- submit (ingest + check) ----------

def _check_role(h: Path, slug: str, role: str) -> list[dict]:
    d = ST.idea_dir(h, slug)
    with ST.lock(d):
        mine = [dict(c) for c in ST.read_json(d / "claims.json", []) if c.get("role") == role]
    if not mine:
        return []
    results = V.check_claims(mine, snap_dir=d / "snapshots")          # network: outside the lock
    by_id = {r["id"]: r for r in results}
    with ST.lock(d):
        claims = ST.read_json(d / "claims.json", [])
        for c in claims:
            if c["id"] in by_id and c.get("role") == role:
                c["check"] = by_id[c["id"]]
        ST.write_json(d / "claims.json", claims)
    v = []
    for c in mine:
        st = by_id[c["id"]]["status"]
        if st in ("QUOTE_NOT_FOUND", "NUMBER_NOT_IN_QUOTE", "QUOTE_TOO_LONG", "ENTITY_NOT_NEAR", "NO_NUMBER"):
            v.append({"kind": "claim_" + st.lower(), "detail": f"{c['id']} ({c['url'][:70]}): fix the quote/value or drop the claim"})
    return v


def cmd_submit(a):
    h = _h(a)
    reg = F.load()
    idea = ST.load_idea(h, a.slug)
    role = a.role
    if role not in reg.raw["roles"]:
        raise SystemExit(f"unknown role {role}; roles: {', '.join(reg.raw['roles'])}")
    raw = json.loads(sys.stdin.read() if a.result == "-" else Path(a.result).read_text(encoding="utf-8"))
    result = ST.remap_ids(raw, role)
    violations = L.lint_result(role, result, reg) + L.lint_analysis(result.get("analysis", ""))
    d = ST.idea_dir(h, a.slug)
    (d / "analysis").mkdir(parents=True, exist_ok=True)
    (d / "analysis" / f"{role}.md").write_text(result.get("analysis", ""), encoding="utf-8")
    allowed = set(F.role_factors(reg, role))
    with ST.lock(d):
        ST.write_json(d / "claims.json", ST.merge_claims(ST.read_json(d / "claims.json", []), result.get("claims") or [], role))
        factors = ST.read_json(d / "factors.json", {})
        for fid, e in (result.get("factors") or {}).items():
            if fid in allowed:
                factors[fid] = dict(e, role=role)
        ST.write_json(d / "factors.json", factors)
    violations += _check_role(h, a.slug, role)
    with ST.lock(d):
        st = ST.read_json(d / "state.json", {"roles": {}})
        st["roles"][role] = {"status": "done" if not violations else "needs_fix", "violations": len(violations), "at": ST.now(),
                             "attempts": (st["roles"].get(role, {}).get("attempts", 0) + 1) if violations else 0}
        ST.write_json(d / "state.json", st)
        claims = ST.read_json(d / "claims.json", [])
    mine = [c for c in claims if c.get("role") == role]
    summary = {k: sum(1 for c in mine if (c.get("check") or {}).get("status") == k) for k in
               ("VERIFIED", "UNFETCHABLE", "QUOTE_NOT_FOUND", "NUMBER_NOT_IN_QUOTE", "ENTITY_NOT_NEAR")}
    _out({"ok": not violations, "role": role, "claims": len(mine), "claim_status": summary, "violations": violations[:25],
          "violation_count": len(violations),
          "instruction": "fix every violation and run submit again (at most twice); then finish." if violations else "clean"})
    return 0


def cmd_claims(a):
    """Claims for the blind support check: what was claimed and quoted, never the conclusion drawn from it.
    Shards are assigned over the STABLE sorted list of all checkable claims, then filtered to pending, so parallel
    reviewers recording verdicts cannot shift each other's slices (offsets over a shrinking list skipped claims)."""
    h = _h(a)
    d = ST.idea_dir(h, a.slug)
    allc = [c for c in ST.read_json(d / "claims.json", []) if (c.get("check") or {}).get("status") in ("VERIFIED", "UNFETCHABLE")]
    allc.sort(key=lambda c: c["id"])
    if a.of:
        allc = allc[a.shard::a.of]
    out = []
    for c in allc:
        if a.pending and c.get("support", "unchecked") != "unchecked":
            continue
        st = c["check"]["status"]
        out.append({"id": c["id"], "url": c["url"], "quote": c["quote"], "value": c["value"], "about": c.get("about", {}),
                    "strength_claimed": c.get("strength", "talk"), "code_check": st, "must_fetch_yourself": st == "UNFETCHABLE"})
    _out(out[a.offset: a.offset + a.limit] if a.limit else out)


def cmd_support(a):
    h = _h(a)
    d = ST.idea_dir(h, a.slug)
    verdicts = json.loads(sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8"))
    by_id = {v["id"]: v for v in verdicts}
    n = 0
    with ST.lock(d):
        claims = ST.read_json(d / "claims.json", [])
        for c in claims:
            v = by_id.get(c["id"])
            if v and v.get("support") in ("confirmed", "partial", "unsupported"):
                # the review can only downgrade a code-verified claim; it can upgrade nothing
                c["support"] = v["support"]
                c["support_note"] = v.get("note", "")
                n += 1
        ST.write_json(d / "claims.json", claims)
    print(f"recorded {n} support verdicts")


def cmd_answer(a):
    h = _h(a)
    reg = F.load()
    f = reg.factors.get(a.factor)
    if not f or f["assessor"] != "founder":
        raise SystemExit(f"{a.factor} is not a founder factor; run `gl factors` and look for assessor=founder")
    d = ST.idea_dir(h, a.slug)
    val = float(a.value) if a.value.replace(".", "", 1).isdigit() else a.value
    with ST.lock(d):
        entries = ST.read_json(d / "factors.json", {})
        entries[a.factor] = {"value": val, "note": a.note or "", "role": "founder", "at": ST.now()}
        ST.write_json(d / "factors.json", entries)
    print(f"recorded {a.factor} = {val}")


def cmd_show(a):
    h = _h(a)
    idea = ST.load_idea(h, a.slug)
    d = ST.idea_dir(h, a.slug)
    pre = ST.read_json(d / "prereg.json", {})
    st = ST.read_json(d / "state.json", {"roles": {}})
    print(f"{idea['slug']}  scale {idea['scale']}  geo {idea.get('geo')}  price €{idea.get('price_eur_per_year')}/yr")
    print(f"neutral: {idea['neutral']}")
    print(f"pre-registered {pre.get('frozen_at', 'NOT YET')} hash {pre.get('hash', '-')}")
    for k in pre.get("kill_conditions", []):
        print(f"  kill {k['id']}: {k['text']}")
    print("roles: " + (", ".join(f"{r}={v['status']}" for r, v in st["roles"].items()) or "none run"))
    for e in ST.read_json(d / "experiments.json", []):
        print(f"  experiment [{e['status']}] {e['text']}  pass if {e['pass']}")


def cmd_lint_verdict(a):
    h = _h(a)
    d = ST.idea_dir(h, a.slug)
    vp = d / "verdict.md"
    if not vp.exists():
        raise SystemExit(f"{vp} not found; write the verdict prose first")
    card = ST.read_json(d / "scorecard.json", None)
    if not card:
        raise SystemExit("no scorecard yet; run gl score first")
    analyses = [p.read_text(encoding="utf-8") for p in sorted((d / "analysis").glob("*.md"))] if (d / "analysis").exists() else []
    v = L.lint_verdict(vp.read_text(encoding="utf-8"), card, ST.read_json(d / "claims.json", []), analyses)
    _out({"ok": not v, "violations": v})
    return 0 if not v else 1


def cmd_experiment(a):
    """Pre-register a real-world test with its OWN metric and pass threshold, fixed before it runs."""
    h = _h(a)
    d = ST.idea_dir(h, a.slug)
    from .factors import _holds
    _holds(a.pass_when, 0)  # validates the condition syntax
    with ST.lock(d):
        ex = ST.read_json(d / "experiments.json", [])
        e = {"id": f"e{len(ex) + 1}", "text": a.text, "metric": a.metric, "pass": a.pass_when, "cost_eur": a.cost, "weeks": a.weeks,
             "status": "open", "registered_at": ST.now()}
        ex.append(e)
        ST.write_json(d / "experiments.json", ex)
    print(f"registered {e['id']}: {a.text}\n  metric: {a.metric} — pass if {a.pass_when} (fixed {e['registered_at'][:10]})")


def cmd_evidence(a):
    """Two separate things, deliberately not conflated:
    --experiment eN --value V  resolves a pre-registered experiment against ITS metric and threshold;
    --factor F --value V       records a measured value for a scorecard row (proof-backed = verified)."""
    h = _h(a)
    d = ST.idea_dir(h, a.slug)
    from .factors import _holds
    val = float(a.value) if a.value.replace(".", "", 1).replace("-", "", 1).isdigit() else a.value
    if bool(a.experiment) == bool(a.factor):
        raise SystemExit("give exactly one of --experiment <id> or --factor <factor id>")
    if a.experiment:
        with ST.lock(d):
            ex = ST.read_json(d / "experiments.json", [])
            e = next((x for x in ex if x["id"] == a.experiment), None)
            if not e:
                raise SystemExit(f"no experiment {a.experiment}")
            passed = _holds(e["pass"], val)
            e.update(status="passed" if passed else "failed", resolved_at=ST.now(), result=val, proof=a.proof, note=a.note)
            ST.write_json(d / "experiments.json", ex)
        print(f"{e['id']} {'PASSED' if passed else 'FAILED'}: {e['metric']} = {val} vs pre-registered '{e['pass']}' (fixed {e['registered_at'][:10]})")
        print("Next: record what it means for the scorecard, e.g. `gl evidence --factor paying_today --value <ratio> --proof <file>`.")
    else:
        reg = F.load()
        if a.factor not in reg.factors:
            raise SystemExit(f"unknown factor {a.factor}")
        with ST.lock(d):
            entries = ST.read_json(d / "factors.json", {})
            entries[a.factor] = {"value": val, "experiment": True, "strength": a.strength, "proof": a.proof, "note": a.note or "",
                                 "role": "experiment", "at": ST.now()}
            ST.write_json(d / "factors.json", entries)
        print(f"recorded {a.factor} = {val}")
        if not a.proof:
            print("NOTE: no --proof given, so this counts as founder-stated and cannot approve or kill on its own")
    with (d / "evidence.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": ST.now(), "experiment": a.experiment, "factor": a.factor, "value": val, "strength": a.strength, "proof": a.proof, "note": a.note}) + "\n")
    cmd_score(argparse.Namespace(home=a.home, slug=a.slug, scale=None, log=a.log))


def cmd_recheck(a):
    """Re-verify every claim from scratch (repairs state after any interrupted or racing run)."""
    h = _h(a)
    d = ST.idea_dir(h, a.slug)
    with ST.lock(d):
        claims = ST.read_json(d / "claims.json", [])
    results = V.check_claims(claims, snap_dir=d / "snapshots")
    by_id = {r["id"]: r for r in results}
    with ST.lock(d):
        cur = ST.read_json(d / "claims.json", [])
        for c in cur:
            if c["id"] in by_id:
                c["check"] = by_id[c["id"]]
        ST.write_json(d / "claims.json", cur)
    import collections
    print(dict(collections.Counter(r["status"] for r in results)))


def cmd_source(a):
    from . import sources as SRC
    if a.kind == "hn":
        _out(SRC.hn_search(a.query, kind=a.tags, n=a.n))
    elif a.kind == "ted":
        _out(SRC.ted_search(a.query, limit=a.n))
    elif a.kind == "eurostat":
        flt = dict(kv.split("=", 1) for kv in (a.filter or []))
        d = SRC.eurostat(a.query, **flt)
        d["rows"] = d["rows"][: a.n * 5]
        _out(d)
    elif a.kind == "wayback":
        print(SRC.wayback(a.query) or "no snapshot")


# ---------- score / board / next ----------

def _model_block(idea: dict, entries: dict, grades: dict) -> dict:
    inp, buyers, price, target, missing, notes = model_inputs(idea, entries, grades)
    if missing:
        return {"missing": missing}
    churn = inp["churn_monthly"].base
    wmbt = M.what_must_be_true(target, price, buyers, churn)
    sim = M.simulate(inp, price, buyers, target)
    sens = M.sensitivity(inp, price, buyers, target)
    weak = [k for k, r in inp.items() if r.grade == "estimate"]
    return {"target_year": target, "price_year": price, "buyers": buyers, "must_be_true": wmbt, "simulation": sim, "sensitivity": sens,
            "experiment_input": M.pick_experiment_input(sens), "estimated_inputs": weak, "notes": notes,
            "inputs": {k: {"low": r.low, "base": r.base, "high": r.high, "grade": r.grade} for k, r in inp.items()}}


def _evaluate(h: Path, slug: str):
    reg = F.load()
    idea = ST.load_idea(h, slug)
    d = ST.idea_dir(h, slug)
    claims = ST.read_json(d / "claims.json", [])
    entries = ST.read_json(d / "factors.json", {})
    # rows the engine computes: evaluate once to learn grades, derive, evaluate again
    first = S.evaluate(idea, reg, entries, claims, ST.profile(h))
    grades = {r["id"]: r["grade"] for r in first["rows"]}
    extra = derive(idea, ST.profile(h), entries, grades)
    entries = {**entries, **extra}
    card = S.evaluate(idea, reg, entries, claims, ST.profile(h))
    card["model"] = _model_block(idea, entries, {r["id"]: r["grade"] for r in card["rows"]})
    card["scored_at"] = ST.now()
    pre = ST.read_json(d / "prereg.json", None)
    card["prereg"] = {"hash": pre["hash"], "unchanged": pre["hash"] == ST.prereg_hash(_prereg_payload(reg, idea["scale"]))} if pre else None
    return reg, idea, card


def cmd_score(a):
    h = _h(a)
    reg, idea, card = _evaluate(h, a.slug)
    if a.scale:
        idea["scale"] = a.scale
        reg, idea, card = _evaluate_scale(h, a.slug, a.scale)
    d = ST.idea_dir(h, a.slug)
    text = render.scorecard_text(card, reg, ST.now()[:10])
    if not a.scale:
        ST.write_json(d / "scorecard.json", card)
        (d / "scorecard.txt").write_text(text, encoding="utf-8")
    if card.get("prereg") and not card["prereg"]["unchanged"]:
        text += "\nNOTE: thresholds differ from the pre-registered ones (factors.yaml changed after the audit started)."
    print(text)
    if getattr(a, "log", False) and not a.scale:
        open_exp = [e for e in ST.read_json(d / "experiments.json", []) if e["status"] == "open"]
        ST.ledger_append(h, {"at": ST.now(), "idea": a.slug, "scale": card["scale"], "verdict": card["verdict"], "confidence": card["confidence"],
                             "gates": card["gates"], "predictions": [{"id": e["id"], "metric": e.get("metric"), "pass": e["pass"]} for e in open_exp]})


def _evaluate_scale(h, slug, scale):
    reg = F.load()
    idea = ST.load_idea(h, slug)
    idea["scale"] = scale
    d = ST.idea_dir(h, slug)
    claims = ST.read_json(d / "claims.json", [])
    entries = ST.read_json(d / "factors.json", {})
    first = S.evaluate(idea, reg, entries, claims)
    extra = derive(idea, ST.profile(h), entries, {r["id"]: r["grade"] for r in first["rows"]})
    card = S.evaluate(idea, reg, {**entries, **extra}, claims)
    card["model"] = _model_block(idea, {**entries, **extra}, {r["id"]: r["grade"] for r in card["rows"]})
    return reg, idea, card


def cmd_next(a):
    h = _h(a)
    ST.load_idea(h, a.slug)
    d = ST.idea_dir(h, a.slug)
    root = str(Path(__file__).resolve().parent.parent)
    st = ST.read_json(d / "state.json", {"roles": {}})
    done = {r for r, v in st["roles"].items() if v["status"] == "done"}
    claims = ST.read_json(d / "claims.json", [])
    base = {"slug": a.slug, "root": root, "home": str(h)}
    gl = f"python3 {root}/gl.py --home {h}"
    if not (d / "prereg.json").exists():
        return _out({"action": "shell", "run": f"{gl} prereg {a.slug}", "why": "freeze thresholds before research"})
    stuck = [r for r, v in st["roles"].items() if v["status"] == "needs_fix" and v.get("attempts", 1) >= MAX_ATTEMPTS]
    if stuck:
        return _out({"action": "stop", "reason": f"roles still failing checks after {MAX_ATTEMPTS} attempts: {', '.join(stuck)}; fix the role file or the evidence, do not loop"})
    todo = [r for r in (SCREEN_ROLES if a.screen else ROLE_ORDER) if r not in done]
    if todo:
        return _out({"action": "workflow", "name": "research", "args": {**base, "roles": todo}})
    if a.screen:
        return _out({"action": "shell", "run": f"{gl} score {a.slug}", "why": "screen evidence is in; compute the scorecard"})
    checkable = [c for c in claims if (c.get("check") or {}).get("status") in ("VERIFIED", "UNFETCHABLE")]
    pending = sum(1 for c in checkable if c.get("support", "unchecked") == "unchecked")
    if (pending or "redteam" not in done) and st.get("judge_runs", 0) >= MAX_JUDGE_RUNS:
        return _out({"action": "stop", "reason": f"judge already ran {MAX_JUDGE_RUNS} times; {pending} claims remain unreviewed. Score as is; the scorecard shows review coverage."})
    if pending or "redteam" not in done:
        with ST.lock(d):
            st2 = ST.read_json(d / "state.json", {"roles": {}})
            st2["judge_runs"] = st2.get("judge_runs", 0) + 1
            ST.write_json(d / "state.json", st2)
        return _out({"action": "workflow", "name": "judge", "args": {**base, "claimCount": len(checkable), "redteam": "redteam" not in done}})
    return _out({"action": "shell", "run": f"{gl} score {a.slug}", "why": "all evidence checked; compute the scorecard"})


def cmd_report(a):
    h = _h(a)
    reg = F.load()
    d = ST.idea_dir(h, a.slug)
    card = ST.read_json(d / "scorecard.json", None)
    if not card:
        raise SystemExit("no scorecard yet; run gl score first")
    vp = d / "verdict.md"
    analyses = {p.stem: p.read_text(encoding="utf-8") for p in sorted((d / "analysis").glob("*.md"))} if (d / "analysis").exists() else {}
    page = R.report_html(card, reg.groups, reg.dimensions, ST.read_json(d / "claims.json", []),
                         vp.read_text(encoding="utf-8") if vp.exists() else None, analyses, ST.now()[:10])
    (d / "report.html").write_text(page, encoding="utf-8")
    print(f"wrote {d / 'report.html'}")
    if a.pdf:
        import subprocess
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        if not chrome:
            raise SystemExit("no Chrome/Chromium found for --pdf")
        pdf = d / "report.pdf"
        subprocess.run([chrome, "--headless", "--no-sandbox", f"--print-to-pdf={pdf}", "--no-pdf-header-footer", (d / "report.html").as_uri()],
                       capture_output=True, timeout=90)
        print(f"wrote {pdf}" if pdf.exists() else "PDF render failed; open report.html in a browser and print")


SC_START, SC_END = "<!-- scorecard:start -->", "<!-- scorecard:end -->"


def readme_block(h: Path, slug: str) -> str:
    reg = F.load()
    card = ST.read_json(ST.idea_dir(h, slug) / "scorecard.json", None)
    if not card:
        raise SystemExit("no scorecard")
    return "```\n" + render.scorecard_text(card, reg, (card.get("scored_at") or "")[:10], abridged=True) + "\n```"


G_START, G_END = "<!-- gates:start -->", "<!-- gates:end -->"


def cmd_readme_sync(a):
    """Dev tool: regenerate the README's scorecard block (from the showcase idea) and indicator table (from factors.yaml)."""
    readme = Path(a.readme)
    text = readme.read_text(encoding="utf-8")
    i, j = text.index(SC_START) + len(SC_START), text.index(SC_END)
    text = text[:i] + "\n" + readme_block(_h(a), a.slug) + "\n" + text[j:]
    i, j = text.index(G_START) + len(G_START), text.index(G_END)
    text = text[:i] + "\n" + gates_markdown("L1") + "\n" + text[j:]
    readme.write_text(text, encoding="utf-8")
    print(f"updated {readme}")


# ---------- scout ----------

STRENGTH_RANK = {"money": 3, "intent": 2, "talk": 1}


def _tokens(t: str) -> set:
    return {w for w in re.findall(r"[a-zäöüß0-9]{4,}", t.lower())}


def _jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def cmd_scout_submit(a):
    h = _h(a)
    ST.init(h)
    raw = json.loads(sys.stdin.read() if a.result == "-" else Path(a.result).read_text(encoding="utf-8"))
    cands = raw.get("candidates") or []
    d = h / "scout"
    d.mkdir(parents=True, exist_ok=True)
    claims_flat = []
    for i, c in enumerate(cands):
        for cl in c.get("claims") or []:
            cl = dict(cl, id=f"{a.hunter}.{i}.{cl.get('id', 'c')}")
            claims_flat.append(cl)
    results = V.check_claims(claims_flat, snap_dir=d / "snapshots") if claims_flat else []
    by_id = {r["id"]: r for r in results}
    existing = [(x["id"], _tokens(x["neutral"])) for x in ST.read_json(d / "candidates.json", [])]
    existing += [(s_, _tokens(ST.load_idea(h, s_)["neutral"])) for s_ in ST.list_ideas(h)]
    kept, dropped_unverified, dropped_dup = [], 0, 0
    with ST.lock(d):
        store = ST.read_json(d / "candidates.json", [])
        for i, c in enumerate(cands):
            verified = []
            for cl in c.get("claims") or []:
                r = by_id.get(f"{a.hunter}.{i}.{cl.get('id', 'c')}")
                if r and r["status"] == "VERIFIED":
                    verified.append(dict(cl, check=r))
            if not verified:
                dropped_unverified += 1
                continue
            toks = _tokens(c.get("neutral", ""))
            if any(_jaccard(toks, t) >= 0.5 for _, t in existing):
                dropped_dup += 1
                continue
            cid = f"{a.hunter}-{len(store) + 1}"
            row = {"id": cid, "neutral": c["neutral"], "buyer": c.get("buyer"), "signal": a.hunter,
                   "strength": c.get("strength", "talk") if c.get("strength") in STRENGTH_RANK else "talk",
                   "why_now": c.get("why_now", ""), "claims": verified, "found_at": ST.now()}
            store.append(row)
            existing.append((cid, toks))
            kept.append(cid)
        ST.write_json(d / "candidates.json", store)
    _out({"kept": kept, "dropped_no_verified_quote": dropped_unverified, "dropped_duplicate": dropped_dup, "proposed": len(cands)})


def cmd_scout_recheck(a):
    """Re-verify every stored candidate claim from scratch; drop candidates left with no verified claim."""
    h = _h(a)
    d = h / "scout"
    with ST.lock(d):
        store = ST.read_json(d / "candidates.json", [])
    flat = [dict(cl, id=f"{c['id']}.{i}") for c in store for i, cl in enumerate(c["claims"])]
    res = {r["id"]: r for r in V.check_claims(flat, snap_dir=d / "snapshots")}
    kept, dropped = [], []
    for c in store:
        ok = []
        for i, cl in enumerate(c["claims"]):
            r = res[f"{c['id']}.{i}"]
            if r["status"] == "VERIFIED":
                ok.append(dict(cl, check=r))
        if ok:
            c["claims"] = ok
            kept.append(c)
        else:
            dropped.append(c["id"])
    with ST.lock(d):
        ST.write_json(d / "candidates.json", kept)
    _out({"kept": len(kept), "dropped": dropped})


def cmd_candidates(a):
    h = _h(a)
    store = ST.read_json(h / "scout" / "candidates.json", [])
    store.sort(key=lambda c: (-STRENGTH_RANK.get(c["strength"], 0), -len(c["claims"]), c["id"]))
    if not store:
        print("no candidates yet — run /greenlight:scout")
        return
    for c in store:
        print(f"{c['id']:<16}{c['strength']:<7}{c['signal']:<16}{len(c['claims'])} verified  {c['neutral']}")
    print("\nranked by evidence strength (money > intent > talk), then verified claims. Promote with: gl promote <id> --price <EUR per year>")


def cmd_promote(a):
    h = _h(a)
    d = h / "scout"
    with ST.lock(d):
        store = ST.read_json(d / "candidates.json", [])
        c = next((x for x in store if x["id"] == a.id), None)
        if not c:
            raise SystemExit(f"no candidate {a.id}")
        store = [x for x in store if x["id"] != a.id]
        ST.write_json(d / "candidates.json", store)
    ns = argparse.Namespace(home=a.home, neutral=c["neutral"], slug=a.slug, scale=a.scale, geo=None, price=a.price, target=None, seed_file=None, force=False)
    cmd_new(ns)
    slug = a.slug or ST.slugify(c["neutral"])
    ST.write_json(ST.idea_dir(h, slug) / "scout_origin.json", c)
    print(f"promoted {a.id} -> idea {slug}; next: /greenlight:idea screening (gl next {slug} --screen)")


RANK = {"GO": 0, "PIVOT": 1, "DEFER": 2, "NO-GO": 3}


def board_rows(h: Path) -> list[dict]:
    rows = []
    for slug in ST.list_ideas(h):
        card = ST.read_json(ST.idea_dir(h, slug) / "scorecard.json", None)
        if not card:
            rows.append({"slug": slug, "verdict": "UNSCORED", "scale": ST.load_idea(h, slug)["scale"], "nogo": 0, "weeks": None})
            continue
        wk = next((r["value"] for r in card["rows"] if r["id"] == "weeks_to_first_customer"), None)
        rows.append({"slug": slug, "verdict": card["verdict"], "confidence": card["confidence"], "scale": card["scale"],
                     "nogo": card["gates"]["NOGO"], "watch": card["gates"]["WATCH"], "unknown": card["gates"]["UNKNOWN"],
                     "weeks": wk, "dims": card["dimensions"]})
    # stated rule: verdict class, then fewer failed gates, then fewer weeks to first customer
    rows.sort(key=lambda r: (RANK.get(r["verdict"], 9), r["nogo"], r["weeks"] if isinstance(r["weeks"], (int, float)) else 1e9))
    return rows


def cmd_board(a):
    h = _h(a)
    rows = board_rows(h)
    if a.html:
        (h / "board.html").write_text(R.board_html(rows, F.load().dimensions), encoding="utf-8")
        print(f"wrote {h / 'board.html'}")
        return
    if not rows:
        print("board is empty — add an idea with /greenlight:idea")
        return
    print(f"{'#':<3}{'idea':<34}{'verdict':<9}{'conf':<6}{'scale':<6}{'no-go':<6}{'watch':<6}{'unk':<5}weeks")
    for i, r in enumerate(rows, 1):
        print(f"{i:<3}{r['slug'][:32]:<34}{r['verdict']:<9}{r.get('confidence', '-'):<6}{r['scale']:<6}{r['nogo']:<6}{r.get('watch', '-'):<6}{r.get('unknown', '-'):<5}{r['weeks'] if r['weeks'] is not None else '-'}")
    print("\nranked by: verdict class, then fewer failed gates, then fewer weeks to first customer")


def gates_markdown(scale: str = "L1") -> str:
    """The indicator table for the README, generated from factors.yaml so it cannot drift."""
    reg = F.load()
    rows = ["| Indicator | Why it is here | Bar at " + scale + " |", "|---|---|---|"]
    for f in reg.gates(scale):
        rows.append(f"| {f['label']} | {f['why']} | {F.bar_text(f, scale)} |")
    return "\n".join(rows)


def cmd_factors(a):
    reg = F.load()
    if a.md:
        print(gates_markdown(a.scale))
        return
    for f in reg.applicable(a.scale):
        print(f"{f['kind']:<8}{f['dimension']:<11}{f['assessor']:<11}{f['label']:<36}{F.bar_text(f, a.scale) if f['kind'] == 'gate' else ''}")


def cmd_doctor(a):
    ok = True
    for mod in ("yaml", "requests", "bs4"):
        try:
            __import__(mod); print(f"  ok   python module {mod}")
        except ImportError:
            ok = False; print(f"  MISS python module {mod}  (pip install -r requirements.txt)")
    for tool, why in (("pdftotext", "read PDF sources"), ("google-chrome", "print reports to PDF")):
        print(f"  {'ok  ' if shutil.which(tool) else 'warn'} {tool} — {why}{'' if shutil.which(tool) else ' (optional; missing)'}")
    reg = F.load()
    print(f"  ok   factors.yaml: {len(reg.factors)} factors, {len(reg.gates('L1'))} gates at L1")
    print("\nsuggested permission allow-list for background agents (settings.json -> permissions.allow):")
    gl = Path(__file__).resolve().parent.parent / "gl.py"
    print(f'  "Bash(python3 {gl}:*)", "WebFetch", "WebSearch"')
    sys.exit(0 if ok else 1)


def main(argv=None):
    p = argparse.ArgumentParser(prog="gl", description="greenlight: scout and judge business ideas with machine-checked evidence")
    p.add_argument("--home", help="workspace directory (default: $GL_HOME, nearest greenlight.yaml, or ~/greenlight-workspace)")
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("init"); s.set_defaults(f=cmd_init)
    s = sp.add_parser("new"); s.add_argument("neutral", help="neutral third-person statement of the idea")
    s.add_argument("--slug"); s.add_argument("--scale", choices=["L1", "L2", "L3"]); s.add_argument("--geo")
    s.add_argument("--price", type=float, help="planned price per customer per year (EUR)"); s.add_argument("--target", type=float)
    s.add_argument("--seed-file"); s.add_argument("--force", action="store_true"); s.set_defaults(f=cmd_new)
    s = sp.add_parser("prereg"); s.add_argument("slug"); s.add_argument("--kill", action="append"); s.add_argument("--force", action="store_true"); s.set_defaults(f=cmd_prereg)
    s = sp.add_parser("fetch"); s.add_argument("url"); s.add_argument("--max-chars", type=int, default=20000); s.add_argument("--full", action="store_true")
    s.add_argument("--snapshot-to"); s.set_defaults(f=cmd_fetch)
    s = sp.add_parser("verify"); s.add_argument("--claims"); s.add_argument("--claim"); s.add_argument("--url"); s.add_argument("--context"); s.set_defaults(f=cmd_verify)
    s = sp.add_parser("brief"); s.add_argument("slug"); s.add_argument("role"); s.set_defaults(f=cmd_brief)
    s = sp.add_parser("submit"); s.add_argument("slug"); s.add_argument("role"); s.add_argument("result", help="path to result JSON, or - for stdin"); s.set_defaults(f=cmd_submit)
    s = sp.add_parser("claims"); s.add_argument("slug"); s.add_argument("--pending", action="store_true"); s.add_argument("--offset", type=int, default=0); s.add_argument("--limit", type=int, default=0)
    s.add_argument("--shard", type=int, default=0); s.add_argument("--of", type=int, default=0, help="split the stable claim list into N shards and print shard --shard"); s.set_defaults(f=cmd_claims)
    s = sp.add_parser("support"); s.add_argument("slug"); s.add_argument("file"); s.set_defaults(f=cmd_support)
    s = sp.add_parser("answer"); s.add_argument("slug"); s.add_argument("factor"); s.add_argument("value"); s.add_argument("--note"); s.set_defaults(f=cmd_answer)
    s = sp.add_parser("show"); s.add_argument("slug"); s.set_defaults(f=cmd_show)
    s = sp.add_parser("lint-verdict"); s.add_argument("slug"); s.set_defaults(f=cmd_lint_verdict)
    s = sp.add_parser("report"); s.add_argument("slug"); s.add_argument("--pdf", action="store_true"); s.set_defaults(f=cmd_report)
    s = sp.add_parser("experiment"); s.add_argument("slug"); s.add_argument("text"); s.add_argument("--metric", required=True, help='what is counted, e.g. "signed paid pilots out of 30 contacts"')
    s.add_argument("--pass", dest="pass_when", required=True, help='condition fixed now, e.g. ">=2"'); s.add_argument("--cost", type=float); s.add_argument("--weeks", type=float); s.set_defaults(f=cmd_experiment)
    s = sp.add_parser("evidence"); s.add_argument("slug"); s.add_argument("--experiment"); s.add_argument("--factor"); s.add_argument("--value", required=True)
    s.add_argument("--strength", choices=["talk", "intent", "money"], default="intent"); s.add_argument("--proof"); s.add_argument("--note"); s.add_argument("--log", action="store_true"); s.set_defaults(f=cmd_evidence)
    s = sp.add_parser("source", help="keyless public sources (hn | ted | eurostat | wayback) whose rows code can re-check")
    s.add_argument("kind", choices=["hn", "ted", "eurostat", "wayback"]); s.add_argument("query", help="search text, Eurostat table code, or URL")
    s.add_argument("--tags", default="comment"); s.add_argument("-n", type=int, default=10); s.add_argument("--filter", action="append", help="Eurostat filter k=v"); s.set_defaults(f=cmd_source)
    s = sp.add_parser("recheck"); s.add_argument("slug"); s.set_defaults(f=cmd_recheck)
    s = sp.add_parser("readme-sync"); s.add_argument("slug"); s.add_argument("--readme", default="README.md"); s.set_defaults(f=cmd_readme_sync)
    s = sp.add_parser("scout-submit"); s.add_argument("hunter"); s.add_argument("result"); s.set_defaults(f=cmd_scout_submit)
    s = sp.add_parser("scout-recheck"); s.set_defaults(f=cmd_scout_recheck)
    s = sp.add_parser("candidates"); s.set_defaults(f=cmd_candidates)
    s = sp.add_parser("promote"); s.add_argument("id"); s.add_argument("--price", type=float); s.add_argument("--slug"); s.add_argument("--scale", choices=["L1", "L2", "L3"]); s.set_defaults(f=cmd_promote)
    s = sp.add_parser("score"); s.add_argument("slug"); s.add_argument("--log", action="store_true", help="append the verdict and open predictions to ledger.jsonl"); s.add_argument("--scale", choices=["L1", "L2", "L3"], help="re-score at another scale without saving"); s.set_defaults(f=cmd_score)
    s = sp.add_parser("next"); s.add_argument("slug"); s.add_argument("--screen", action="store_true", help="quick screen: demand, market, rules only"); s.set_defaults(f=cmd_next)
    s = sp.add_parser("board"); s.add_argument("--html", action="store_true"); s.set_defaults(f=cmd_board)
    s = sp.add_parser("factors"); s.add_argument("--scale", default="L1"); s.add_argument("--md", action="store_true", help="markdown table of the gates"); s.set_defaults(f=cmd_factors)
    s = sp.add_parser("doctor"); s.set_defaults(f=cmd_doctor)
    a = p.parse_args(argv)
    return a.f(a) or 0
