"""The chart of accounts the demo posts into, and the rule that picks an expense account."""

ACCOUNTS = {
    "5000": "Purchases - general",
    "5100": "IT equipment",
    "5200": "Packaging",
    "5300": "Paper and printing",
    "5400": "Freight in",
    "1300": "VAT input (recoverable)",
    "2000": "Accounts payable",
}

DEFAULT_EXPENSE = "5000"
VAT_INPUT = "1300"
PAYABLE = "2000"
STANDARD_VAT_RATE = 14.0
VAT_RATE_TOLERANCE = 0.5


def account_name(code: str) -> str:
    return ACCOUNTS.get(code, f"Account {code}")
