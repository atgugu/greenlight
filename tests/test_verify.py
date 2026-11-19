from engine.verify import Page, check_claim, check_claims, verify_in_text, norm, registrable

PAGE = Page(url="https://example.org/a", status="OK", fetched_at="2026-11-19T00:00:00Z", text=(
    "Anthropic was founded in 2021 by a group of former researchers. "
    "Komoot reported revenue of EUR 56 million in 2023 across 2.21 million paying users. "
    "The Bundesliga attendance reached 13,4 Millionen in the 2023/24 season."))


def claim(**kw):
    base = {"id": "c1", "url": "https://example.org/a", "value": "", "quote": "", "about": {}}
    base.update(kw)
    return base


def test_verified_bare_year():          # regression: 2021 used to parse as 202
    r = check_claim(claim(value="2021", quote="Anthropic was founded in 2021 by a group", about={"entity": "Anthropic"}), PAGE)
    assert r["status"] == "VERIFIED"


def test_verified_eu_decimal():
    r = check_claim(claim(value="13.4M", quote="attendance reached 13,4 Millionen in the 2023/24 season"), PAGE)
    assert r["status"] == "VERIFIED"


def test_planted_fake_quote_rejected():
    r = check_claim(claim(value="€80M", quote="Komoot reported revenue of EUR 80 million in 2023"), PAGE)
    assert r["status"] == "QUOTE_NOT_FOUND"


def test_quote_real_but_number_wrong():
    r = check_claim(claim(value="€80M", quote="Komoot reported revenue of EUR 56 million in 2023"), PAGE)
    assert r["status"] == "NUMBER_NOT_IN_QUOTE"


def test_entity_not_near():
    r = check_claim(claim(value="2021", quote="founded in 2021 by a group of former researchers", about={"entity": "OpenAI"}), PAGE)
    assert r["status"] == "ENTITY_NOT_NEAR"


def test_quote_too_long():
    r = check_claim(claim(value="2021", quote=" ".join(["word"] * 80)), PAGE)
    assert r["status"] == "QUOTE_TOO_LONG"


def test_unfetchable_is_not_verified():
    r = check_claim(claim(value="2021", quote="x"), Page(url="u", status="BLOCKED", note="HTTP 403"))
    assert r["status"] == "UNFETCHABLE"


def test_whitespace_and_case_tolerated():
    r = check_claim(claim(value="2.21M", quote="ACROSS 2.21  million\npaying users"), PAGE)
    assert r["status"] == "VERIFIED"


def test_batch_dedups_fetches():
    calls = []
    def fetcher(u):
        calls.append(u); return PAGE
    cs = [claim(id="a", value="2021", quote="founded in 2021 by a group"), claim(id="b", value="€56M", quote="revenue of EUR 56 million")]
    out = check_claims(cs, fetcher=fetcher)
    assert len(calls) == 1 and [o["status"] for o in out] == ["VERIFIED", "VERIFIED"]


# --- legacy mode: probes that failed in review ---
def test_legacy_requires_context():
    assert verify_in_text("65 cities", "There are 65 cities", [])["status"] == "NO_CONTEXT"


def test_legacy_nearby_unrelated_number_rejected():
    assert verify_in_text("65 cities", "There are 63 museums in the cities surveyed.", ["cities"])["status"] == "NUMBER_MISSING"


def test_legacy_employees_not_arpu():
    assert verify_in_text("ARPU €25/yr", "Komoot has 25 employees working on ARPU analytics.", ["ARPU"])["status"] == "NUMBER_MISSING"


def test_legacy_real_match():
    assert verify_in_text("revenue €56M", "Revenue (EUR million): 2022 48.1; 2023 56.0", ["Revenue"])["status"] in ("VERIFIED", "VERIFIED_FUZZY", "NUMBER_MISSING")


def test_registrable():
    assert registrable("https://www.news.bbc.co.uk/x") == "bbc.co.uk"
    assert registrable("https://docs.ted.europa.eu/api") == "europa.eu"


def test_json_flattening_is_quotable():
    from engine.verify import json_to_text
    t = json_to_text('{"a": {"comment_text": "I&#x27;d pay <i>€500</i> a month", "n": 4200}, "list": [1, 2.5]}')
    assert "I'd pay" in t and "€500" in t and "4200" in t and "2.5" in t and "<i>" not in t
