"""gl: the greenlight command line."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from . import factors as F, lint as L, render, score as S, state as ST, verify as V
from .derive import derive

ROLE_ORDER = ["demand", "market", "competition", "channels", "economics", "build", "rules"]
JUDGE_ROLES = ["redteam"]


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


# ---------- submit (ingest + check) ----------

def _check_role(h: Path, slug: str, role: str) -> list[dict]:
    d = ST.idea_dir(h, slug)
    claims = ST.read_json(d / "claims.json", [])
    mine = [c for c in claims if c.get("role") == role]
    if not mine:
        return []
    results = V.check_claims(mine, snap_dir=d / "snapshots")
    by_id = {r["id"]: r for r in results}
    for c in claims:
        if c["id"] in by_id:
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
    claims = ST.merge_claims(ST.read_json(d / "claims.json", []), result.get("claims") or [], role)
    ST.write_json(d / "claims.json", claims)
    factors = ST.read_json(d / "factors.json", {})
    allowed = set(F.role_factors(reg, role))
    for fid, e in (result.get("factors") or {}).items():
        if fid in allowed:
            factors[fid] = dict(e, role=role)
    ST.write_json(d / "factors.json", factors)
    violations += _check_role(h, a.slug, role)
    st = ST.read_json(d / "state.json", {"roles": {}})
    st["roles"][role] = {"status": "done" if not violations else "needs_fix", "violations": len(violations), "at": ST.now()}
    ST.write_json(d / "state.json", st)
    claims = ST.read_json(d / "claims.json", [])
    mine = [c for c in claims if c.get("role") == role]
    summary = {k: sum(1 for c in mine if (c.get("check") or {}).get("status") == k) for k in
               ("VERIFIED", "UNFETCHABLE", "QUOTE_NOT_FOUND", "NUMBER_NOT_IN_QUOTE", "ENTITY_NOT_NEAR")}
    _out({"ok": not violations, "role": role, "claims": len(mine), "claim_status": summary, "violations": violations[:25],
          "violation_count": len(violations),
          "instruction": "fix every violation and run submit again (at most twice); then finish." if violations else "clean"})
    return 0


# ---------- score / board / next ----------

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


def _evaluate_scale(h, slug, scale):
    reg = F.load()
    idea = ST.load_idea(h, slug)
    idea["scale"] = scale
    d = ST.idea_dir(h, slug)
    claims = ST.read_json(d / "claims.json", [])
    entries = ST.read_json(d / "factors.json", {})
    first = S.evaluate(idea, reg, entries, claims)
    extra = derive(idea, ST.profile(h), entries, {r["id"]: r["grade"] for r in first["rows"]})
    return reg, idea, S.evaluate(idea, reg, {**entries, **extra}, claims)


def cmd_next(a):
    h = _h(a)
    idea = ST.load_idea(h, a.slug)
    d = ST.idea_dir(h, a.slug)
    st = ST.read_json(d / "state.json", {"roles": {}})
    done = {r for r, v in st["roles"].items() if v["status"] == "done"}
    if not (d / "prereg.json").exists():
        return _out({"action": "shell", "run": f"python3 {Path(__file__).resolve().parent.parent / 'gl.py'} prereg {a.slug}"})
    todo = [r for r in ROLE_ORDER if r not in done]
    if todo:
        return _out({"action": "workflow", "name": "research", "args": {"slug": a.slug, "roles": todo}})
    if "redteam" not in done:
        return _out({"action": "workflow", "name": "judge", "args": {"slug": a.slug}})
    return _out({"action": "shell", "run": f"python3 {Path(__file__).resolve().parent.parent / 'gl.py'} score {a.slug}"})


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
    if not rows:
        print("board is empty — add an idea with /greenlight:idea")
        return
    print(f"{'#':<3}{'idea':<34}{'verdict':<9}{'conf':<6}{'scale':<6}{'no-go':<6}{'watch':<6}{'unk':<5}weeks")
    for i, r in enumerate(rows, 1):
        print(f"{i:<3}{r['slug'][:32]:<34}{r['verdict']:<9}{r.get('confidence', '-'):<6}{r['scale']:<6}{r['nogo']:<6}{r.get('watch', '-'):<6}{r.get('unknown', '-'):<5}{r['weeks'] if r['weeks'] is not None else '-'}")
    print("\nranked by: verdict class, then fewer failed gates, then fewer weeks to first customer")


def cmd_factors(a):
    reg = F.load()
    for f in reg.applicable(a.scale):
        print(f"{f['kind']:<8}{f['dimension']:<11}{f['assessor']:<11}{f['id']:<28}{f['label']}")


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
    s = sp.add_parser("submit"); s.add_argument("slug"); s.add_argument("role"); s.add_argument("result", help="path to result JSON, or - for stdin"); s.set_defaults(f=cmd_submit)
    s = sp.add_parser("score"); s.add_argument("slug"); s.add_argument("--scale", choices=["L1", "L2", "L3"], help="re-score at another scale without saving"); s.set_defaults(f=cmd_score)
    s = sp.add_parser("next"); s.add_argument("slug"); s.set_defaults(f=cmd_next)
    s = sp.add_parser("board"); s.set_defaults(f=cmd_board)
    s = sp.add_parser("factors"); s.add_argument("--scale", default="L1"); s.set_defaults(f=cmd_factors)
    s = sp.add_parser("doctor"); s.set_defaults(f=cmd_doctor)
    a = p.parse_args(argv)
    return a.f(a) or 0
