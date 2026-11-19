"""Idea-level scoring. Everything here is deterministic: given claims (with check results), factor
entries and a scale, it produces the same scorecard every time. No model is consulted."""
from __future__ import annotations

from collections import Counter
from typing import Any, Optional

import re

from .factors import Registry, bands_for, bar_text, match_band, math_ok
from .numbers import extract_numbers, rel_delta
from .verify import registrable

STRENGTH_RANK = {"talk": 1, "intent": 2, "money": 3}
RESULT_TXT = {"GO": "GO", "WATCH": "WATCH", "NOGO": "NO-GO", "UNKNOWN": "?"}
GRADE_RANK = {"verified": 4, "founder-stated": 4, "computed": 4, "agent-read": 3, "estimate": 2, "unknown": 0}


# ---------- claims ----------

def claim_grade(c: dict) -> str:
    """verified | agent-read | unverified. The blind support check can only downgrade."""
    status = (c.get("check") or {}).get("status")
    support = c.get("support", "unchecked")
    if status == "VERIFIED":
        return "verified" if support in ("confirmed", "unchecked") else "unverified"
    if status == "UNFETCHABLE" and c.get("agent_read") and support == "confirmed":
        return "agent-read"
    return "unverified"


def index_claims(claims: list[dict]) -> dict:
    return {c["id"]: c for c in claims if c.get("id")}


# ---------- one factor ----------

UNIT_CONSTANTS = {1.0, 12.0, 52.0, 100.0, 1000.0, 365.0, 30.0, 4.33}


def _claim_numbers(ids, cidx) -> list:
    out = []
    for i in ids:
        c = cidx.get(i)
        if c and claim_grade(c) in ("verified", "agent-read"):
            for n in extract_numbers(re.sub(r"\s+", " ", str(c.get("value", "")))):
                out.extend(n.values)
    return out


def _near(x: float, pool, tol: float = 0.01) -> bool:
    for k in pool:
        for kk in (k, k * 100, k / 100):
            if kk == x or (kk and rel_delta(x, kk) <= tol):
                return True
    return False


def traced_to_claims(entry: dict, cidx: dict, idea: Optional[dict] = None) -> bool:
    """A row's value is 'verified' only if it IS a number from an attached verified claim, or is the result of recomputable
    arithmetic whose every operand is a claim number, a planned price/target, an earlier math result, or a unit constant.
    Attaching a verified claim to an unrelated value does not make the value verified."""
    try:
        v = float(entry["value"])
    except (TypeError, ValueError):
        return False
    pool = _claim_numbers(entry.get("claims") or [], cidx)
    if _near(v, pool):
        return True
    ops_ok = set(UNIT_CONSTANTS)
    for k in ("price_eur_per_year", "target_revenue_eur"):
        if idea and idea.get(k):
            ops_ok.add(float(idea[k]))
    results = []
    last = None
    for m in entry.get("math") or []:
        try:
            expr, res = m["expr"], float(m["result"])
        except (KeyError, TypeError, ValueError):
            return False
        for n in extract_numbers(expr):
            if not any(_near(x, pool) or x in ops_ok or any(rel_delta(x, r) <= 0.01 for r in results) for x in n.values):
                return False
        results.append(res)
        last = res
    return last is not None and rel_delta(v, last) <= 0.01


def entry_grade(f: dict, entry: Optional[dict], cidx: dict, idea: Optional[dict] = None) -> str:
    if not entry or entry.get("value") is None:
        return "unknown"
    if entry.get("experiment"):
        return "verified" if entry.get("proof") else "founder-stated"
    if f["assessor"] == "founder":
        return "founder-stated"
    if entry.get("grade") in GRADE_RANK and f["assessor"] == "computed" and not entry.get("claims") and not entry.get("assumptions"):
        return entry["grade"]
    if f.get("count_claims") and not entry.get("assumptions"):
        return "verified" if entry.get("claims") else "computed"
    if entry.get("assumptions"):
        return "estimate"
    ids = entry.get("claims") or []
    grades = [claim_grade(cidx[i]) for i in ids if i in cidx]
    if not ids or not grades:
        return "estimate"
    numeric = _isnum(entry.get("value"))
    if numeric and not traced_to_claims(entry, cidx, idea):
        return "estimate"          # value not shown to come from the attached evidence
    if not numeric:
        return "estimate" if f.get("kind") == "gate" else ("agent-read" if all(g in ("verified", "agent-read") for g in grades) else "estimate")
    if all(g == "verified" for g in grades):
        return "verified"
    if all(g in ("verified", "agent-read") for g in grades):
        return "agent-read"
    return "estimate"


def _isnum(x) -> bool:
    try:
        float(x)
        return True
    except (TypeError, ValueError):
        return False


def best_strength(entry: Optional[dict], cidx: dict) -> Optional[str]:
    best = (entry or {}).get("strength") if (entry or {}).get("experiment") else None
    for i in (entry or {}).get("claims") or []:
        c = cidx.get(i)
        if c and claim_grade(c) in ("verified", "agent-read"):
            s = c.get("strength", "talk")
            if best is None or STRENGTH_RANK.get(s, 0) > STRENGTH_RANK.get(best, 0):
                best = s
    return best


def evaluate_factor(f: dict, scale: str, entry: Optional[dict], cidx: dict, claims_by_factor: dict, idea: Optional[dict] = None) -> dict:
    row = {"id": f["id"], "label": f["label"], "group": f.get("group"), "dimension": f["dimension"],
           "kind": f["kind"], "assessor": f["assessor"], "unit": f.get("unit"), "bar": bar_text(f, scale), "why": f.get("why", ""),
           "value": None, "grade": "unknown", "result": "UNKNOWN", "tag": None, "strength": None,
           "claims": [], "capped": False, "note": ""}
    # computed count of distinct evidence sources for count_claims factors
    if f.get("count_claims"):
        good = [c for c in claims_by_factor.get(f["id"], []) if claim_grade(c) in ("verified", "agent-read")
                and (f["count_claims"] != "fatal" or c.get("fatal"))]
        n = len({c.get("url") for c in good})
        if n or entry is not None or claims_by_factor.get(f["id"]):   # tagged claims exist: measured, even if none verified
            entry = dict(entry or {})
            entry["value"] = n
            entry["claims"] = [c["id"] for c in good]
            if n:
                entry.pop("assumptions", None)
            else:
                entry["grade"] = "computed"
    value = (entry or {}).get("value")
    row["claims"] = list((entry or {}).get("claims") or [])
    row["note"] = (entry or {}).get("note", "")
    if value is None:
        return row
    row["value"] = value
    grade = entry_grade(f, entry, cidx, idea)
    row["grade"] = grade
    row["strength"] = best_strength(entry, cidx)
    # arithmetic must recompute
    for m in (entry or {}).get("math") or []:
        if not math_ok(m.get("expr", ""), float(m.get("result", "nan"))):
            row.update(result="UNKNOWN", note=f"arithmetic does not recompute: {m.get('expr')}", grade="unknown")
            return row
    band = match_band(bands_for(f, scale), value)
    if band is None:
        row["result"] = "UNKNOWN"
        return row
    res, tag = band["res"], band.get("tag")
    # strength requirement (demand gates cannot reach GO on talk alone)
    need = f.get("requires_strength")
    if need and res == "GO" and STRENGTH_RANK.get(row["strength"] or "", 0) < STRENGTH_RANK[need]:
        res, tag, row["capped"] = "WATCH", "RISK", True
        row["note"] = (row["note"] + f" needs {need}-strength evidence").strip()
    # grade caps: estimates cannot approve or kill
    if f["assessor"] != "founder" and grade in ("estimate", "agent-read", "founder-stated"):
        if res == "GO":
            res, tag, row["capped"] = "WATCH", None, True
        if tag == "FATAL":
            tag, row["capped"] = "BLOCKER", True
    # agent-judged qualitative factors can only raise a WATCH; they never approve or block
    if f["kind"] == "profile" and f["assessor"] == "agent":
        if res == "NOGO":
            res = "WATCH"
        if tag in ("FATAL", "BLOCKER"):
            tag = "RISK"
    row["result"], row["tag"] = res, tag
    return row


# ---------- the idea ----------

def evaluate(idea: dict, reg: Registry, factors_json: dict, claims: list[dict], profile: Optional[dict] = None) -> dict:
    scale = idea.get("scale", "L1")
    cidx = index_claims(claims)
    by_factor: dict[str, list] = {}
    for c in claims:
        if c.get("factor"):
            by_factor.setdefault(c["factor"], []).append(c)
    rows = [evaluate_factor(f, scale, factors_json.get(f["id"]), cidx, by_factor, idea) for f in reg.applicable(scale)]
    rows_by_id = {r["id"]: r for r in rows}

    # derived evidence-strength profile factor
    strengths = [STRENGTH_RANK.get(c.get("strength", "talk"), 1) for c in claims if claim_grade(c) in ("verified", "agent-read")]
    if "best_evidence_strength" in rows_by_id:
        top = max(strengths) if strengths else 0
        name = {0: "none", 1: "talk", 2: "intent", 3: "money"}[top]
        r = rows_by_id["best_evidence_strength"]
        band = match_band(bands_for(reg.factors["best_evidence_strength"], scale), name)
        r.update(value=name, grade="computed", result=band["res"], tag=band.get("tag"))

    gates = [r for r in rows if r["kind"] == "gate"]
    tags = Counter(r["tag"] for r in rows if r["tag"] and r["result"] != "UNKNOWN")
    res_count = Counter(r["result"] for r in gates)

    # evidence bookkeeping
    graded = [claim_grade(c) for c in claims]
    domains = {registrable(c["url"]) for c in claims if c.get("url") and claim_grade(c) in ("verified", "agent-read")}
    money_claims = [c for c in claims if c.get("strength") == "money" and claim_grade(c) in ("verified", "agent-read")]
    receipts = {"verified": graded.count("verified"), "agent_read": graded.count("agent-read"),
                "rejected": sum(1 for c in claims if (c.get("check") or {}).get("status") in
                                ("QUOTE_NOT_FOUND", "NUMBER_NOT_IN_QUOTE", "QUOTE_TOO_LONG", "ENTITY_NOT_NEAR")),
                "unfetchable": sum(1 for c in claims if (c.get("check") or {}).get("status") == "UNFETCHABLE"),
                "estimates": sum(1 for r in rows if r["grade"] == "estimate"),
                "checkable": sum(1 for c in claims if (c.get("check") or {}).get("status") in ("VERIFIED", "UNFETCHABLE")),
                "reviewed": sum(1 for c in claims if (c.get("check") or {}).get("status") in ("VERIFIED", "UNFETCHABLE") and c.get("support", "unchecked") != "unchecked")}

    required = [rows_by_id[i] for i in reg.required if i in rows_by_id]
    unknown_required = [r["id"] for r in required if r["result"] == "UNKNOWN"]
    unknown_share = (res_count["UNKNOWN"] / len(gates)) if gates else 1.0

    reasons: list[str] = []
    fatal = [r for r in rows if r["tag"] == "FATAL" and r["result"] == "NOGO"]
    blockers, risks, adv = tags["BLOCKER"], tags["RISK"], tags["ADVANTAGE"]
    if fatal:
        verdict = "NO-GO"
        reasons.append("FATAL: " + ", ".join(f"{r['label']} = {r['value']}" for r in fatal))
    elif blockers >= 2:
        verdict = "PIVOT"
        reasons.append(f"{blockers} BLOCKERs")
    elif risks >= 4 and adv < 2:
        verdict = "PIVOT"
        reasons.append(f"{risks} RISKs with only {adv} ADVANTAGE")
    elif unknown_required or unknown_share > 0.25:
        verdict = "DEFER"
        if unknown_required:
            reasons.append("required gates unknown: " + ", ".join(unknown_required))
        if unknown_share > 0.25:
            reasons.append(f"{res_count['UNKNOWN']} of {len(gates)} gates unknown")
    else:
        required_all_go = all(r["result"] == "GO" for r in required)
        if adv >= 2 and blockers <= 1 and required_all_go:
            verdict = "GO"
            reasons.append(f"{adv} ADVANTAGE, {blockers} BLOCKER, all required gates GO")
            if not money_claims:
                verdict = "DEFER"
                reasons.append("capped: no verified evidence that money already changes hands")
            elif len(domains) < 3:
                verdict = "DEFER"
                reasons.append(f"capped: evidence comes from {len(domains)} independent source domain(s); need 3")
        elif blockers >= 1:
            verdict = "PIVOT"
            reasons.append("1 BLOCKER")
        else:
            verdict = "DEFER"
            not_go = [r["label"] for r in required if r["result"] != "GO"]
            reasons.append("upside not yet shown by evidence" + (": " + ", ".join(not_go) if not_go else ""))

    # confidence is about how much of the scorecard rests on checkable evidence
    solid = sum(1 for r in gates if r["grade"] in ("verified", "founder-stated", "computed"))
    agent_read = sum(1 for r in gates if r["grade"] == "agent-read")
    v_share = solid / len(gates) if gates else 0.0
    if v_share >= 0.7 and not unknown_required and agent_read / max(len(gates), 1) < 0.3:
        conf = "high"
    elif v_share >= 0.4:
        conf = "med"
    else:
        conf = "low"
    if agent_read / max(len(gates), 1) > 0.5 and conf == "high":
        conf = "med"

    dims = {}
    for d in reg.dimensions:
        rs = [r for r in rows if r["dimension"] == d]
        known = [r for r in rs if r["result"] != "UNKNOWN"]
        if not known:
            dims[d] = "grey"
        elif any(r["result"] == "NOGO" for r in known):
            dims[d] = "red"
        elif any(r["result"] == "WATCH" for r in known):
            dims[d] = "amber"
        else:
            dims[d] = "green"

    return {"idea": idea.get("slug"), "scale": scale, "geo": idea.get("geo", "EU27"), "verdict": verdict,
            "confidence": conf, "reasons": reasons, "tags": {k: tags.get(k, 0) for k in ("FATAL", "BLOCKER", "RISK", "ADVANTAGE")},
            "gates": {"GO": res_count["GO"], "WATCH": res_count["WATCH"], "NOGO": res_count["NOGO"], "UNKNOWN": res_count["UNKNOWN"]},
            "receipts": receipts, "source_domains": sorted(domains), "dimensions": dims,
            "factors_assessed": sum(1 for r in rows if r["result"] != "UNKNOWN"), "factors_total": len(rows),
            "rows": rows}
