"""Single-file HTML: the board and a per-idea report. Rendered from JSON (scorecard, claims) only;
no parsing of free-form markdown beyond a tiny converter for the verdict and analysis prose."""
from __future__ import annotations

import html
import re
from typing import Optional

from .render import _val

CSS = """
:root{--bg:#f7f6f2;--fg:#1c1b18;--mut:#6b685f;--card:#fff;--line:#e4e1d8;--go:#1f7a4d;--watch:#b7791f;--nogo:#b3372f;--unk:#8a877d;
--pivot:#b7791f;--defer:#5a6b8c;--acc:#1f7a4d}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#15161a;--fg:#ecebe6;--mut:#9a978d;--card:#1d1f24;--line:#2d3038;--go:#4cc38a;--watch:#e0a73a;--nogo:#ef6b61;--unk:#7d7b73;--pivot:#e0a73a;--defer:#8aa0cc;--acc:#4cc38a}}
:root[data-theme=dark]{--bg:#15161a;--fg:#ecebe6;--mut:#9a978d;--card:#1d1f24;--line:#2d3038;--go:#4cc38a;--watch:#e0a73a;--nogo:#ef6b61;--unk:#7d7b73;--pivot:#e0a73a;--defer:#8aa0cc;--acc:#4cc38a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:980px;margin:0 auto;padding:28px 16px 64px}
h1{font-size:22px;margin:0 0 4px;letter-spacing:-.01em}h2{font-size:13px;text-transform:uppercase;letter-spacing:.08em;color:var(--mut);margin:34px 0 10px}
.sub{color:var(--mut);margin:0 0 22px}.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:10px 0}
.verdict{display:flex;gap:14px;align-items:center;flex-wrap:wrap}.badge{font-weight:700;letter-spacing:.04em;border-radius:8px;padding:4px 12px;color:#fff;font-size:14px}
.b-GO{background:var(--go)}.b-PIVOT{background:var(--pivot)}.b-DEFER{background:var(--defer)}.b-NO-GO{background:var(--nogo)}.b-UNSCORED{background:var(--unk)}
table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:12px;color:var(--mut);font-weight:600;text-transform:uppercase;letter-spacing:.05em}td.num{font-variant-numeric:tabular-nums;white-space:nowrap}
.r-GO{color:var(--go);font-weight:700}.r-WATCH{color:var(--watch);font-weight:700}.r-NOGO{color:var(--nogo);font-weight:700}.r-UNKNOWN{color:var(--unk)}
.chip{display:inline-block;font-size:12px;border:1px solid var(--line);border-radius:999px;padding:1px 9px;color:var(--mut);margin-right:4px;white-space:nowrap}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;vertical-align:middle}
.green{background:var(--go)}.amber{background:var(--watch)}.red{background:var(--nogo)}.grey{background:var(--unk)}
.dims{display:flex;flex-wrap:wrap;gap:6px 18px}.mut{color:var(--mut)}blockquote{margin:6px 0;padding:6px 12px;border-left:3px solid var(--line);color:var(--mut)}
a{color:var(--acc)}details summary{cursor:pointer;font-size:12px;margin-top:4px}code{font-size:13px}.why{margin:10px 0 0;color:var(--mut)}.tabular{overflow-x:auto}
@media print{body{background:#fff}.noprint{display:none}.card{break-inside:avoid}h2{break-after:avoid}}
@media (max-width:640px){th:nth-child(n+5),td:nth-child(n+5){display:none}}
"""


def _e(x) -> str:
    return html.escape("" if x is None else str(x))


def _page(title: str, body: str) -> str:
    return (f"<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>{_e(title)}</title><style>{CSS}</style></head><body><main>{body}</main></body></html>")


def _md(md: str, claim_ids: set) -> str:
    """Tiny, safe markdown: headings, paragraphs, bullet lists, bold, code, [c:ID] anchors."""
    out, in_list = [], False
    for raw in md.splitlines():
        line = raw.rstrip()
        if line.startswith("MATH:"):
            line = "<code>" + _e(line) + "</code>"
            out.append(f"<p>{line}</p>")
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            if in_list: out.append("</ul>"); in_list = False
            out.append(f"<h3>{_e(m.group(2))}</h3>")
            continue
        li = re.match(r"^\s*[-*]\s+(.*)", line)
        if li:
            if not in_list: out.append("<ul>"); in_list = True
            out.append(f"<li>{_inline(li.group(1), claim_ids)}</li>")
            continue
        if in_list: out.append("</ul>"); in_list = False
        if line.strip():
            out.append(f"<p>{_inline(line, claim_ids)}</p>")
    if in_list: out.append("</ul>")
    return "\n".join(out)


def _inline(s: str, claim_ids: set) -> str:
    s = _e(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return re.sub(r"\[c:([^\]]+)\]", lambda m: f"<a href='#claim-{_e(m.group(1))}'>[{_e(m.group(1))}]</a>" if m.group(1) in claim_ids
                  else f"[{_e(m.group(1))}]", s)


def board_html(rows: list[dict], dims: list[str]) -> str:
    if not rows:
        return _page("greenlight board", "<h1>greenlight</h1><p class=sub>The board is empty. Add an idea with /greenlight:idea.</p>")
    trs = []
    for i, r in enumerate(rows, 1):
        d = r.get("dims") or {}
        dots = "".join(f"<span title='{_e(k)}'><span class='dot {d.get(k, 'grey')}'></span></span>" for k in dims)
        v = r["verdict"]
        trs.append(f"<tr><td class=num>{i}</td><td><b>{_e(r['slug'])}</b><div class=mut>{_e(r['scale'])}</div></td>"
                   f"<td><span class='badge b-{_e(v)}'>{_e(v)}</span></td><td>{_e(r.get('confidence', '-'))}</td>"
                   f"<td class=num>{_e(r.get('nogo', '-'))} / {_e(r.get('watch', '-'))} / {_e(r.get('unknown', '-'))}</td>"
                   f"<td class=num>{_e(r['weeks']) if r['weeks'] is not None else '-'}</td><td>{dots}</td></tr>")
    body = ("<h1>greenlight board</h1><p class=sub>Ranked by verdict class, then fewer failed gates, then fewer weeks to first customer. "
            "Nothing here is a blended score. Dots, in order: " + ", ".join(_e(k) for k in dims) + ".</p><div class='card tabular'><table><tr><th>#</th><th>idea</th><th>verdict</th><th>confidence</th>"
            "<th>no-go / watch / unknown</th><th>weeks to first customer</th><th>dimensions</th></tr>"
            + "".join(trs) + "</table></div>")
    return _page("greenlight board", body)


def report_html(card: dict, groups: dict, dims: list[str], claims: list[dict], verdict_md: Optional[str], analyses: dict, date: str = "") -> str:
    cids = {c["id"] for c in claims}
    g, rc = card["gates"], card["receipts"]
    head = (f"<h1>{_e(card['idea'])}</h1><p class=sub>{_e(card['scale'])} · {_e(card['geo'])} · {_e(date)}</p>"
            f"<div class='card'><div class=verdict><span class='badge b-{_e(card['verdict'])}'>{_e(card['verdict'])}</span>"
            f"<span>confidence <b>{_e(card['confidence'])}</b></span>"
            f"<span class=mut>gates {g['GO']} GO · {g['WATCH']} WATCH · {g['NOGO']} NO-GO · {g['UNKNOWN']} unknown</span></div>"
            f"<p class=why>{_e('; '.join(card['reasons']))}</p>"
            f"<p class=mut>Receipts: {rc['verified']} verified by code · {rc['agent_read']} agent-read · {rc['rejected']} rejected · "
            f"{rc['unfetchable']} unfetchable · {rc['estimates']} estimated rows · {len(card['source_domains'])} independent source domains</p></div>")
    dimhtml = "<div class='card dims'>" + "".join(f"<span><span class='dot {card['dimensions'][k]}'></span>{_e(k)}</span>" for k in dims) + "</div>"
    tbl = []
    for gid, title in groups.items():
        rows = [r for r in card["rows"] if r["kind"] == "gate" and r["group"] == gid]
        if not rows:
            continue
        tbl.append(f"<tr><th colspan=6>{_e(title)}</th></tr>")
        for r in rows:
            chips = "".join(f"<a class=chip href='#claim-{_e(c)}'>{_e(c)}</a>" for c in r["claims"][:4])
            tag = f" <span class=chip>{_e(r['tag'])}</span>" if r["tag"] and r["tag"] != "RISK" else ""
            note = (f"<details><summary class=mut>how this was judged</summary><div class=mut>{_e(r['note'])}</div></details>" if r["note"] else "")
            tbl.append(f"<tr><td style='min-width:260px'>{_e(r['label'])}{tag}<div class=mut style='font-size:12px'>{_e(r.get('why', ''))}</div>{note}</td><td class=num>{_e(_val(r['value'], r['unit']))}</td>"
                       f"<td class=num>{_e(r['bar'])}</td><td class='r-{_e(r['result'])}'>{_e({'NOGO': 'NO-GO', 'UNKNOWN': '?'}.get(r['result'], r['result']))}</td>"
                       f"<td>{_e(r['grade'])}</td><td>{_e(r['strength'] or '')} {chips}</td></tr>")
    gates = ("<h2>Gates</h2><div class='card tabular'><table><tr><th>gate</th><th>value</th><th>bar</th><th>result</th><th>grade</th><th>strength · receipts</th></tr>"
             + "".join(tbl) + "</table></div>")
    prof = [r for r in card["rows"] if r["kind"] == "profile" and r["result"] != "UNKNOWN"]
    prof_html = ""
    if prof:
        prof_html = ("<h2>Factor profile</h2><div class='card tabular'><table><tr><th>factor</th><th>dimension</th><th>value</th><th>result</th><th>grade</th></tr>"
                     + "".join(f"<tr><td>{_e(r['label'])}</td><td>{_e(r['dimension'])}</td><td>{_e(r['value'])}</td>"
                               f"<td class='r-{_e(r['result'])}'>{_e(r['result'])}</td><td>{_e(r['grade'])}</td></tr>" for r in prof) + "</table></div>")
    vhtml = f"<h2>Verdict</h2><div class=card>{_md(verdict_md, cids)}</div>" if verdict_md else ""
    ahtml = "".join(f"<div class=noprint><h2>Analysis — {_e(role)}</h2><div class=card>{_md(md, cids)}</div></div>" for role, md in analyses.items())
    chtml = []
    for c in claims:
        st = (c.get("check") or {}).get("status", "-")
        chtml.append(f"<div class=card id='claim-{_e(c['id'])}'><b>{_e(c['id'])}</b> <span class=chip>{_e(st)}</span>"
                     f"<span class=chip>{_e(c.get('strength', ''))}</span><span class=chip>support: {_e(c.get('support', 'unchecked'))}</span>"
                     f"<div class=mut>value claimed: {_e(c.get('value'))} · {_e(', '.join(f'{k}: {v}' for k, v in (c.get('about') or {}).items() if v))}</div>"
                     f"<blockquote>{_e(c.get('quote'))}</blockquote><a href='{_e(c.get('url'))}' rel=noopener>{_e(c.get('url'))}</a></div>")
    receipts = "<div class=noprint><h2>Receipts</h2>" + "".join(chtml) + "</div>" if claims else ""
    return _page(f"greenlight — {card['idea']}", head + dimhtml + gates + prof_html + vhtml + ahtml + receipts)
