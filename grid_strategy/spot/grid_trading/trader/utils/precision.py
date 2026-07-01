from decimal import Decimal, ROUND_DOWN


def floor_to_step(value, step):
    value = Decimal(str(value))
    step = Decimal(str(step))

    return float((value // step) * step)


def format_price_5dp(value):
    return float(
        Decimal(str(value)).quantize(
            Decimal("0.00001"),
            rounding=ROUND_DOWN
        )
    )


def format_price_qty(price, qty, price_step, qty_step):
    p = floor_to_step(price, price_step)
    q = floor_to_step(qty, qty_step)
    return p, q
