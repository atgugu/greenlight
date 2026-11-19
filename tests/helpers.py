"""Fixtures: a synthetic 'known-good' and 'known-bad' evidence set, entirely offline."""
from engine import factors as F

REG = F.load()


def claim(cid, url, factor, strength="talk", status="VERIFIED", support="unchecked", **kw):
    c = {"id": cid, "url": url, "factor": factor, "strength": strength, "quote": "q", "value": "1",
         "check": {"status": status}, "support": support}
    c.update(kw)
    return c


GOOD_CLAIMS = (
    [claim(f"v{i}", f"https://site{i}.example.com/p", "buyer_voices", "talk") for i in range(6)]
    + [claim("pay1", "https://pricing.vendor.com/plans", "paying_today", "money"),
       claim("why1", "https://eur-lex.europa.eu/x", "why_now_triggers", "intent"),
       claim("why2", "https://www.bundesanzeiger.de/y", "why_now_triggers", "intent")]
)


def good_entries():
    e = {
        "paying_today": {"value": 2.4, "claims": ["pay1"]},
        "qualified_buyers": {"value": 4200, "claims": ["v0"]},
        "first_customers_named": {"value": 12, "claims": ["v1"]},
        "weeks_to_first_customer": {"value": 5, "claims": ["v2"]},
        "ltv_cac": {"value": 6.0, "claims": ["v3"], "math": [{"expr": "1200/200", "result": 6}]},
        "cac_payback_months": {"value": 7, "claims": ["v3"]},
        "gross_margin_pct": {"value": 82, "claims": ["v4"]},
        "revenue_year3": {"value": 180000, "claims": ["v5"]},
        "mvp_cash_eur": {"value": 1500, "claims": ["v4"]},
        "cash_to_breakeven_eur": {"value": 6000, "claims": ["v5"]},
        "mvp_weeks": {"value": 6, "claims": ["v5"]},
        "direct_competitors": {"value": 3, "claims": ["v0"]},
        "incumbent_bundles": {"value": 0, "claims": ["v0"]},
        "legal_class": {"value": "limited", "claims": ["why1"]},
        "redteam_open_fatals": {"value": 0, "claims": ["v1"]},
        "customers_vs_buyers": {"value": 0.02, "claims": ["v0"]},
        "runway_vs_first_revenue": {"value": 4.0, "grade": "computed"},
    }
    return e


IDEA = {"slug": "t", "scale": "L1", "geo": "EU27"}
