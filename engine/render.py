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
        elif unit in ("ratio", "ratio_to_price", "multiple"):
            s = f"{v:.2f}".rstrip("0").rstrip(".")
        else:
            s = f"{v:g}"
        return s
    return str(v)


def scorecard_text(card: dict, reg: Registry, date: str = "") -> str:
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
               f"{rc['rejected']} rejected · {rc['unfetchable']} unfetchable   "
               f"factors {card['factors_assessed']} of {card['factors_total']} assessed")
    out.append("WHY       " + "; ".join(card["reasons"]))
    out.append("─" * W)
    rows = [r for r in card["rows"] if r["kind"] == "gate"]
    for gid, title in reg.groups.items():
        grp = [r for r in rows if r["group"] == gid]
        if not grp:
            continue
        if gid == grp[0]["group"] and gid == list(reg.groups)[0]:
            out.append(f"{title:<34}{'value':<14}{'bar (' + card['scale'] + ')':<26}{'result':<8}{'grade':<15}strength")
        else:
            out.append(title)
        for r in grp:
            tag = f" [{r['tag']}]" if r["tag"] and r["result"] in ("NOGO", "WATCH") and r["tag"] != "RISK" else ""
            out.append(f"  {r['label'][:32]:<32}{_val(r['value'], r['unit'])[:12]:<14}{(r['bar'] or '')[:24]:<26}"
                       f"{RES[r['result']]:<8}{r['grade']:<15}{r['strength'] or '-'}{tag}")
    out.append("─" * W)
    dims = card["dimensions"]
    out.append("DIMENSIONS  " + " · ".join(f"{d} {LIGHT[dims[d]]}" for d in reg.dimensions))
    out.append("TAGS        " + "  ".join(f"{k}: {v}" for k, v in card["tags"].items()))
    out.append("═" * W)
    return "\n".join(out)
