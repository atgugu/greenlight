"""Plain-text scorecard. Rendered from scorecard.json only; no model writes any of these cells."""
from __future__ import annotations

from .factors import Registry

SCALE_NAME = {"L1": "L1 replace-salary", "L2": "L2 indie", "L3": "L3 venture"}
LIGHT = {"green": "GREEN", "amber": "AMBER", "red": "RED", "grey": "grey"}
RES = {"GO": "GO", "WATCH": "WATCH", "NOGO": "NO-GO", "UNKNOWN": "?"}


def _val(v, unit) -> str:
    if v is None:
        return "-"
    if isinstance(v, (int, float)):
        if unit and unit.startswith("eur"):
            s = f"€{v:,.0f}"
        elif unit == "percent":
            s = f"{v:g}%"
        elif unit == "share":
            s = f"{v * 100:.2g}%"
        elif unit in ("ratio", "ratio_to_price", "multiple"):
            s = f"{v:.3g}×"
        else:
            s = f"{v:g}"
        return s
    return str(v)


def scorecard_text(card: dict, reg: Registry, date: str = "", abridged: bool = False) -> str:
    W = 104
    out = []
    head = f"GREENLIGHT  {card['idea']}  ·  {SCALE_NAME.get(card['scale'], card['scale'])}  ·  {card['geo']}" + (f"  ·  {date}" if date else "")
    out.append("═" * W)
    out.append(head)
    out.append("═" * W)
    g, rc = card["gates"], card["receipts"]
    out.append(f"VERDICT   {card['verdict']}   confidence {card['confidence']}   "
               f"gates {g['GO']} GO · {g['WATCH']} WATCH · {g['NOGO']} NO-GO · {g['UNKNOWN']} unknown")
    out.append(f"RECEIPTS  {rc['verified']} verified · {rc['agent_read']} agent-read · {rc['estimates']} estimated rows · "
               f"{rc['rejected']} rejected · {rc['unfetchable']} unfetchable · {rc.get('reviewed', 0)} of {rc.get('checkable', 0)} reviewed by a second model   "
               f"factors {card['factors_assessed']} of {card['factors_total']} assessed")
    out.append("WHY       " + "; ".join(card["reasons"]))
    out.append("─" * W)
    rows = [r for r in card["rows"] if r["kind"] == "gate"]
    omitted = 0
    if abridged:   # keep what decides the verdict: GO / NO-GO rows and anything tagged BLOCKER or FATAL
        keep = [r for r in rows if r["result"] in ("GO", "NOGO") or r["tag"] in ("BLOCKER", "FATAL")]
        omitted = len(rows) - len(keep)
        rows = keep
    for gid, title in reg.groups.items():
        grp = [r for r in rows if r["group"] == gid]
        if not grp:
            continue
        if gid == grp[0]["group"] and gid == list(reg.groups)[0]:
            out.append(f"{title:<39}{'value':<10}{'bar (' + card['scale'] + ')':<41}{'result':<8}{'grade':<15}strength")
        else:
            out.append(title)
        for r in grp:
            tag = f" [{r['tag']}]" if r["tag"] and r["result"] in ("NOGO", "WATCH") and r["tag"] != "RISK" else ""
            out.append(f"  {r['label'][:36]:<38}{_val(r['value'], r['unit'])[:9]:<10}{(r['bar'] or '')[:40]:<41}"
                       f"{RES[r['result']]:<8}{r['grade']:<15}{r['strength'] or '-'}{tag}")
    if omitted:
        out.append(f"  ... {omitted} more gates (WATCH or unknown) omitted from this excerpt; full scorecard in the report")
    out.append("─" * W)
    dims = card["dimensions"]
    out.append("DIMENSIONS  " + " · ".join(f"{d} {LIGHT[dims[d]]}" for d in reg.dimensions))
    out.append("TAGS        " + "  ".join(f"{k}: {v}" for k, v in card["tags"].items()))
    m = card.get("model")
    if m and m.get("missing"):
        out.append("MONEY MODEL not run — missing inputs: " + ", ".join(m["missing"]))
    elif m:
        w, sim = m["must_be_true"], m["simulation"]
        out.append(f"MUST BE TRUE  {w['customers_needed']:.0f} customers at €{m['price_year']:,.0f}/yr = {w['share_of_reachable_buyers'] * 100:.1f}% of "
                   f"{m['buyers']:,.0f} reachable buyers · {w['new_customers_per_month_needed']:.1f} new customers/month for 36 months to reach €{m['target_year']:,.0f}/yr")
        m12, fr, pc = sim["mrr_month12"], sim["first_revenue_month"], sim["peak_cash_out"]
        out.append(f"MONEY MODEL   month-12 revenue €{m12['p10']:,.0f}–€{m12['p90']:,.0f}/month (median €{m12['p50']:,.0f}) · first revenue month "
                   f"{fr['p10']}–{fr['p90']} · peak cash out €{pc['p50']:,.0f} (p90 €{pc['p90']:,.0f})")
        out.append(f"              informs only: {len(m['estimated_inputs'])} of {len(m['inputs'])} inputs are estimates; "
                   + (f"test {m['experiment_input']} first (it can flip the answer)" if m["experiment_input"] else "no single input flips the answer within its range"))
        for n in m.get("notes", [])[:3]:
            out.append(f"              note: {n}")
    out.append("═" * W)
    return "\n".join(out)
