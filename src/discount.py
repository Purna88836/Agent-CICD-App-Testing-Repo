"""Discount validation for the synthetic CI/CD demo."""


def validate_discount(percent: int) -> int:
    """Return an allowed percentage or reject an out-of-range integer."""
    if type(percent) is not int:
        raise ValueError("Discount must be a whole-number percentage.")
    if not 0 <= percent <= 25:
        raise ValueError("Discount must be between 0 and 25 percent.")
    return percent

