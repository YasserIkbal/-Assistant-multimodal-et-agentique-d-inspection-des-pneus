from datetime import date

from pneudoc.vlm.tire import is_partial_dot, parse_dot, parse_size, tire_age_years


def test_dot_week_year():
    d = parse_dot("DOT 8B3K 3023")
    assert (d["week"], d["year"]) == (30, 2023)


def test_invalid_week_rejected():
    assert parse_dot("DOT 8B3K 6023") is None


def test_partial_dot():
    assert is_partial_dot("DOT 8B3K 30??")


def test_size_passenger_and_heavy():
    assert parse_size("205/55 R16 91V")["family"] == "A"
    assert parse_size("13.6 R24 140A8")["family"] == "B"


def test_age():
    assert tire_age_years(30, 2023, date(2026, 11, 27)) == 3.3
