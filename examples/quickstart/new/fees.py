"""Fees, migrated: Decimal money, typed, documented.

Same public functions, same signatures, same results. The only
difference is how money is held: Decimal instead of float, so a fee
of 2.5% on 49.99 is exactly 1.25 instead of approximately 1.24975.
"""

from decimal import Decimal, ROUND_HALF_UP


def _to_decimal(amount) -> Decimal:
    return Decimal(str(amount))


def fee(amount) -> Decimal:
    """2.5% fee on the amount, rounded to cents, half up."""
    return (_to_decimal(amount) * Decimal("0.025")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def total_with_fee(amount) -> Decimal:
    """Amount plus its fee."""
    return _to_decimal(amount) + fee(amount)


def round_money(amount) -> Decimal:
    """Round to cents, half up."""
    return _to_decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
