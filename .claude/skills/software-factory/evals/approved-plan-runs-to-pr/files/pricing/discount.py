def percent_off(total_cents: int, percent: int) -> int:
    """Return total after a whole-number percent discount, rounded down to the cent."""
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    return total_cents * (100 - percent) // 100
