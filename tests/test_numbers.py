import pytest
from engine.numbers import extract_numbers, claim_number, matches


def vals(text):
    return [n.values for n in extract_numbers(text)]


@pytest.mark.parametrize("text,expected", [
    ("founded in 2021", 2021.0),
    ("MVP cost €5000", 5000.0),
    ("1500 customers", 1500.0),
    ("13400000 developers", 13400000.0),
    ("5,000 customers", 5000.0),
    ("€143k threshold", 143000.0),
    ("65 cities", 65.0),
    ("SAM is €33M", 33e6),
    ("growth of 12.5 % per year", 12.5),
    ("13,4 Millionen", 13.4e6),
    ("13,400,000 users", 13.4e6),
    ("1.2 billion", 1.2e9),
    ("$23,000", 23000.0),
    ("EUR 1.2 billion", 1.2e9),
])
def test_first_candidate(text, expected):
    n = claim_number(text)
    assert n is not None
    assert any(abs(v - expected) < 1e-6 for v in n.values), (text, n.values)


def test_year_not_truncated():
    assert extract_numbers("Founded in 2021 by others")[0].value == 2021.0


def test_decorated_beats_year():
    n = claim_number("SAM is €33M in 2024")
    assert n.value == 33e6 and n.currency == "EUR"


def test_ambiguous_thousands_has_both_readings():
    n = extract_numbers("1.200 stadiums")[0]
    assert 1200.0 in n.values and 1.2 in n.values


def test_plain_space_not_thousands():
    got = [n.value for n in extract_numbers("in 2021 300 people")]
    assert got == [2021.0, 300.0]


def test_no_match_inside_words():
    assert extract_numbers("covid19 and abc123def") == []


# --- false positives found in review (must NOT match) ---
def test_small_integer_needs_exact():
    assert matches(claim_number("65 cities"), extract_numbers("There are 63 museums")[0]) is None


def test_currency_claim_rejects_bare_integer():
    assert matches(claim_number("ARPU €25/yr"), extract_numbers("Komoot has 25 employees")[0]) is None


def test_percent_vs_bare():
    assert matches(claim_number("churn 5%"), extract_numbers("5 customers churned")[0]) is None


# --- true positives ---
def test_eu_decimal_page():
    assert matches(claim_number("Bundesliga 13.4M"), extract_numbers("13,4 Millionen")[0]) == "exact"


def test_thousands_page():
    assert matches(claim_number("13.4M attendance"), extract_numbers("13,412,000")[0]) in ("exact", "fuzzy")


def test_k_vs_full():
    assert matches(claim_number("$23k ACV"), extract_numbers("$23,000")[0]) == "exact"


def test_page_omits_currency_with_magnitude():
    assert matches(claim_number("MVP cost €350k"), extract_numbers("cost was 350k")[0]) == "exact"


@pytest.mark.parametrize("text,expected", [
    ("Estimated value excluding VAT : 210 000,00 EUR", 210000.0),
    ("1 250 000 EUR", 1250000.0),
    ("12 345,67 €", 12345.67),
    ("EUR 60 000,00", 60000.0),
])
def test_space_grouped_european_numbers(text, expected):
    assert any(abs(v - expected) < 1e-6 for n in extract_numbers(text) for v in n.values), [n.values for n in extract_numbers(text)]


def test_claim_value_with_space_grouping():
    assert 210000.0 in claim_number("210 000").values
    assert matches(claim_number("210 000"), extract_numbers("Estimated value 210 000,00 EUR")[0]) == "exact"


def test_space_grouping_does_not_fuse_years_and_counts():
    assert [n.value for n in extract_numbers("in 2021 300 people left")] == [2021.0, 300.0]
    assert [n.value for n in extract_numbers("Q3 2025 250 employees")] == [2025.0, 250.0]
