MAX_DISCOUNT_PERCENT = 100


def total_after_discount(cents: int, percent: int) -> int:
    if type(cents) is not int or cents < 0:
        raise ValueError('Invalid subtotal')
    if type(percent) is not int or not 0 <= percent <= MAX_DISCOUNT_PERCENT:
        raise ValueError('Invalid discount')
    return (cents * (100 - percent) + 50) // 100
