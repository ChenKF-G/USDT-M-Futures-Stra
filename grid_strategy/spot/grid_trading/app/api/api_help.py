from app.models.trades import Position, Buy, Sell


async def update_position(strategy_id: int, symbol: str):
    """根据策略和交易对，重新计算并更新持仓表"""
    # 计算总买入数量、总成本、总手续费
    buys = await Buy.filter(strategy_id=strategy_id, symbol=symbol).all()
    total_buy_qty = sum(b.total_quantity for b in buys)
    total_buy_cost = sum(b.price * b.total_quantity for b in buys)
    total_buy_fee = sum(b.total_fee for b in buys)

    # 计算总卖出数量、总卖出收入、总卖出手续费、总利润
    sells = await Sell.filter(strategy_id=strategy_id, symbol=symbol).all()
    total_sell_qty = sum(s.quantity for s in sells)
    total_sell_amount = sum(s.price * s.quantity for s in sells)
    total_sell_fee = sum(s.fee for s in sells)
    total_realized_profit = sum(s.profit for s in sells)

    # 当前持仓数量
    position_qty = total_buy_qty - total_sell_qty
    # 总成本（含手续费）
    total_cost = total_buy_cost + total_buy_fee
    # 当前持仓成本（按平均计算）
    if position_qty > 0:
        avg_cost = (total_buy_cost + total_buy_fee) / total_buy_qty  # 简化：平均成本包含所有买入手续费
        unrealized_profit = 0  # 需要 current_price 才能计算，暂时为0，可后续更新
    else:
        avg_cost = 0
        unrealized_profit = 0

    # 更新或创建 Position 记录
    position, _ = await Position.update_or_create(
        strategy_id=strategy_id,
        symbol=symbol,
        defaults={
            "total_quantity": position_qty,
            "total_cost": total_cost,
            "total_profit": total_realized_profit + unrealized_profit,
            "realized_profit": total_realized_profit,
            "unrealized_profit": unrealized_profit,
            "total_fee": total_buy_fee + total_sell_fee,
            "avg_cost_price": avg_cost,
            "current_price": 0,  # 可后续通过外部更新
        }
    )
    position.total_quantity = position_qty
    position.total_cost = total_cost
    position.realized_profit = total_realized_profit
    position.total_fee = total_buy_fee + total_sell_fee
    position.avg_cost_price = avg_cost
    position.total_profit = total_realized_profit + unrealized_profit
    await position.save()
