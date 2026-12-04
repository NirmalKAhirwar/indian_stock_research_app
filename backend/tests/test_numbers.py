from datetime import date

from stocklab.numbers import clean_label, normalize_label, parse_number, parse_period


def test_parse_indian_number_formats():
    assert parse_number("₹ 9,03,555") == 903555.0
    assert parse_number("2,500.50") == 2500.5
    assert parse_number("+16%") == 16.0
    assert parse_number("(123)") == -123.0
    assert parse_number("1,234 Cr") == 1234.0
    assert parse_number("12.5 lakh") == 12.5


def test_parse_placeholders_are_none():
    for value in ["", "-", "—", "N/A", "xx", None]:
        assert parse_number(value) is None


def test_parse_period():
    assert parse_period("Mar 2025") == date(2025, 3, 31)
    assert parse_period("Sep 2026") == date(2026, 9, 30)
    assert parse_period("TTM") is None


def test_label_helpers():
    assert clean_label("Sales +") == "Sales"
    assert normalize_label("  OPM % ") == "opm %"
