import pytest

from app.money import MoneyError, fmt, rate_of, to_cents


@pytest.mark.parametrize("text,cents", [
    ("1,274.00", 127400), ("9100", 910000), ("9 100", 910000), ("0.05", 5),
    ("1.274.000", 127400000), ("-25.50", -2550), ("EGP 3,400.00", 340000),
])
def test_to_cents_reads_what_invoices_print(text, cents):
    assert to_cents(text) == cents


@pytest.mark.parametrize("bad", ["", "-", None, "abc"])
def test_to_cents_refuses_rubbish(bad):
    with pytest.raises(MoneyError):
        to_cents(bad)


def test_fmt_is_always_two_decimals():
    assert fmt(127400) == "1,274.00"
    assert fmt(5) == "0.05"
    assert fmt(None) == "0.00"
    assert fmt(-2550) == "-25.50"


def test_rate_of():
    assert rate_of(127400, 910000) == 14.0
    assert rate_of(0, 0) == 0.0
