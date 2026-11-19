"""Fixtures: synthetic known-good evidence in which every row's value genuinely traces to its claims. Offline."""
from engine import factors as F

REG = F.load()
IDEA = {"slug": "t", "scale": "L1", "geo": "EU27", "price_eur_per_year": 5000}


def claim(cid, url, factor=None, strength="talk", value="1", status="VERIFIED", support="unchecked", fatal=False, **kw):
    c = {"id": cid, "url": url, "factor": factor, "strength": strength, "quote": "q", "value": value,
         "check": {"status": status}, "support": support, "fatal": fatal}
    c.update(kw)
    return c


def _src(cid, factor=None, value="1", strength="talk", host=None):
    return claim(cid, f"https://site-{cid}.com/p", factor, strength, value)


GOOD_CLAIMS = (
    [_src(f"v{i}", "buyer_voices") for i in range(6)]
    + [_src(f"n{i}", "first_customers_named") for i in range(10)]
    + [_src(f"cp{i}", "direct_competitors") for i in range(3)]
    + [_src("pay1", None, "12000", "money", host="pricing.vendor"), _src("why1", "why_now_triggers", "2027", "intent", "eurlex"),
       _src("why2", "why_now_triggers", "2026", "intent", "gazette"),
       _src("q1", None, "4200"), _src("f1", None, "5"), _src("l1", None, "1200"), _src("l2", None, "200"),
       _src("c1", None, "7"), _src("m1", None, "82"), _src("r1", None, "180000"), _src("k1", None, "1500"),
       _src("b1", None, "6000"), _src("w1", None, "6"), _src("legal1", None, "6")]
)


def good_entries():
    return {
        "paying_today": {"value": 2.4, "claims": ["pay1"], "math": [{"expr": "12000/5000", "result": 2.4}]},
        "qualified_buyers": {"value": 4200, "claims": ["q1"]},
        "weeks_to_first_customer": {"value": 5, "claims": ["f1"]},
        "ltv_cac": {"value": 6.0, "claims": ["l1", "l2"], "math": [{"expr": "1200/200", "result": 6}]},
        "cac_payback_months": {"value": 7, "claims": ["c1"]},
        "gross_margin_pct": {"value": 82, "claims": ["m1"]},
        "revenue_year3": {"value": 180000, "claims": ["r1"]},
        "mvp_cash_eur": {"value": 1500, "claims": ["k1"]},
        "cash_to_breakeven_eur": {"value": 6000, "claims": ["b1"]},
        "mvp_weeks": {"value": 6, "claims": ["w1"]},
        "incumbent_bundles": {"value": None, "note": "searched 6 incumbents; none ships it"},
        "redteam_open_fatals": {"value": None, "note": "no fatal criticism with verified proof"},
        "legal_class": {"value": "limited", "claims": ["legal1"]},
        "customers_vs_buyers": {"value": 0.02, "grade": "computed"},
        "runway_vs_first_revenue": {"value": 4.0, "grade": "computed"},
    }
