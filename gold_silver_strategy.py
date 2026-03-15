def gold_silver_ratio(gold, silver) -> str:
    if silver <= 0:
        raise ValueError("silver price must be greater than 0")

    ratio = gold / silver

    if ratio > 80:
        return "BUY_SILVER"

    elif ratio < 65:
        return "BUY_GOLD"

    return "HOLD"
