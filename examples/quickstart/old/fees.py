# Fees, the way the old codebase computed them: float money, no types,
# no docstrings. It runs under Python 3, which is what makes it a
# usable baseline for differential testing. Genuine Python 2 syntax
# cannot run under Python 3 at all; the scanner, not the test runner,
# is what catches that.


def fee(amount):
    return round(float(amount) * 0.025, 2)


def total_with_fee(amount):
    return round(float(amount) + fee(amount), 2)


def round_money(amount):
    return round(float(amount), 2)
