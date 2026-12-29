"""Money helpers. Every amount inside the app is an integer number of piastres."""
import re

_CLEAN = re.compile(r"[^\d,.\-]")


class MoneyError(ValueError):
    pass


def to_cents(value) -> int:
    """'1,274.00' -> 127400. Raises MoneyError on anything that is not a number."""
    if value is None:
        raise MoneyError("empty amount")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(round(value * 100))
    text = _CLEAN.sub("", str(value)).replace(",", "")
    if text in ("", "-", "."):
        raise MoneyError(f"not an amount: {value!r}")
    if text.count(".") > 1:  # 1.274.00 or 1.274.000: the last group decides
        head, _, tail = text.rpartition(".")
        if len(tail) == 3:
            text = head.replace(".", "") + tail        # 1.274.000 -> 1274000
        else:
            text = head.replace(".", "") + "." + tail  # 1.274.00 -> 1274.00
    try:
        return int(round(float(text) * 100))
    except ValueError as exc:  # pragma: no cover - defensive
        raise MoneyError(f"not an amount: {value!r}") from exc


def fmt(cents) -> str:
    """127400 -> '1,274.00'. None becomes '0.00' so a table cell is never blank."""
    cents = int(cents or 0)
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100:,}.{cents % 100:02d}"


def rate_of(vat_cents: int, net_cents: int) -> float:
    if not net_cents:
        return 0.0
    return round(100.0 * vat_cents / net_cents, 2)
