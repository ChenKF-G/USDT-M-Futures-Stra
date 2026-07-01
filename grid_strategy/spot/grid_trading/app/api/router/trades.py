from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from tortoise.exceptions import DoesNotExist
from tortoise.transactions import in_transaction

from app.api.api_help import update_position
from app.models import Order
from app.models.strategy import Strategy  # 用于验证外键
from app.models.trades import Sell, Fill, Buy
from app.schemas.common import ResponseModel
from app.schemas.trades import OrderOut, OrderCreate, OrderUpdate, BuyOut

router = APIRouter()


# 修改委托状态/字段
@router.post("/update_order", response_model=ResponseModel[OrderOut])
async def update_orders(data: OrderUpdate):
    async with in_transaction():
        try:
            order = await Order.get(client_order_id=data.order_id).select_related("strategy")
        except DoesNotExist:
            raise HTTPException(status_code=404, detail="委托不存在")

        # 记录旧状态
        old_status = order.status
        update_data = data.model_dump(exclude_unset=True)
        # 移除 order_id
        update_data.pop("order_id", None)

        # 更新订单基本信息
        await order.update_from_dict(update_data).save()
        await order.refresh_from_db()

        # 如果订单状态变为 FILLED 且之前不是 FILLED，处理成交逻辑
        if data.status == "FILLED" and old_status != "FILLED":
            # 获取成交价格、数量、手续费（优先使用传入值，否则从订单字段取）
            trade_price = data.trade_price or order.trade_price
            filled_number = data.filled_number or order.filled_number
            trade_fee = data.trade_fee or order.trade_fee

            # 1. 创建 Fill 记录
            await Fill.create(
                order=order,
                price=trade_price,
                number=filled_number,
                total_fee=trade_fee
            )

            # 2. 根据方向处理买入/卖出记录
            if order.side == "BUY":
                # 查找或创建 Buy 记录（同一订单只对应一条 Buy）
                buy, created = await Buy.get_or_create(
                    order=order,
                    defaults={
                        "strategy": order.strategy,
                        "symbol": order.symbol,
                        "price": trade_price,
                        "total_quantity": filled_number,
                        "total_fee": trade_fee,
                        "sold_quantity": 0,
                        "is_sold": False,
                    }
                )
                if not created:
                    # 更新已有 Buy 记录（累加数量、手续费，均价重算）
                    old_total = buy.total_quantity
                    old_fee = buy.total_fee
                    new_total = old_total + filled_number
                    new_fee = old_fee + trade_fee
                    # 加权平均价格
                    avg_price = (buy.price * old_total + trade_price * filled_number) / new_total
                    buy.price = avg_price
                    buy.total_quantity = new_total
                    buy.total_fee = new_fee
                    await buy.save()
                # 更新订单关联的 buy_id（可选，便于追溯）
                # order.buy = buy; await order.save()
            else:  # SELL
                # 卖单需要关联对应的买入记录
                # 通过 parent_order_id 找到买单的 Order，再找到其 Buy 记录
                if not order.parent_order_id:
                    raise HTTPException(status_code=400, detail="卖单缺少 parent_order_id，无法关联买入记录")

                # 查找买单 Order
                try:
                    buy_order = await Order.get(id=order.parent_order_id).select_related("strategy")
                except DoesNotExist:
                    raise HTTPException(status_code=404, detail="关联的买单不存在")

                # 查找该买单对应的 Buy 记录
                buy_record = await Buy.get(order=buy_order)
                if not buy_record:
                    raise HTTPException(status_code=404, detail="买入记录不存在")

                # 创建 Sell 记录
                # 计算利润：卖出金额 - 买入成本 - 买卖手续费
                # 买入成本 = (买入均价 * 卖出数量) * (买入手续费占比?) 简化：利润 = 卖出金额 - (买入均价 * 卖出数量) - 卖出手续费 - (买入总手续费 * (卖出数量/买入总数量))
                sell_amount = trade_price * filled_number
                buy_cost = buy_record.price * filled_number
                # 分摊买入手续费
                buy_fee_share = buy_record.total_fee * (filled_number / buy_record.total_quantity)
                profit = sell_amount - buy_cost - trade_fee - buy_fee_share

                sell_record = await Sell.create(
                    order=order,
                    strategy=order.strategy,
                    symbol=order.symbol,
                    price=trade_price,
                    quantity=filled_number,
                    fee=trade_fee,
                    profit=profit,
                    buy_order=buy_record
                )

                # 更新买入记录的已卖出数量
                buy_record.sold_quantity += filled_number
                if buy_record.sold_quantity >= buy_record.total_quantity - 1e-8:  # 浮点精度
                    buy_record.is_sold = True
                await buy_record.save()

            # 3. 更新持仓表 Position
            await update_position(order.strategy_id, order.symbol)

        # 构造返回结果
        result = OrderOut(
            id=order.id,
            strategy_id=order.strategy_id,
            symbol=order.symbol,
            side=order.side,
            price=order.price,
            number=order.number,
            filled_number=order.filled_number,
            status=order.status,
            grid_index=order.grid_index,
            client_order_id=order.client_order_id,
            parent_order_id=order.parent_order_id,
            created_at=order.created_at,
            updated_at=order.updated_at
        )
        return ResponseModel(data=result)


# 创建委托
@router.post("/create_order", response_model=ResponseModel[OrderOut])
async def create_order(data: OrderCreate):
    # 检查关联的策略是否存在
    try:
        strategy = await Strategy.get(id=data.strategy_id)
    except DoesNotExist:
        raise HTTPException(status_code=404, detail="策略不存在")

    # 创建订单，使用 strategy 外键对象
    order = await Order.create(
        strategy=strategy,  # 直接传入 Strategy 实例
        symbol=data.symbol,
        side=data.side,
        price=data.price,
        number=data.number,
        grid_index=data.grid_index,
        client_order_id=data.client_order_id,
        parent_order_id=data.parent_order_id,
        status="NEW",  # 默认为 NEW
        filled_number=0.0
    )

    # 刷新并返回
    await order.refresh_from_db()
    result = OrderOut(
        id=order.id,
        strategy_id=order.strategy_id,
        symbol=order.symbol,
        side=order.side,
        price=order.price,
        number=order.number,
        filled_number=order.filled_number,
        status=order.status,
        grid_index=order.grid_index,
        client_order_id=order.client_order_id,
        parent_order_id=order.parent_order_id,
        created_at=order.created_at,
        updated_at=order.updated_at
    )
    return ResponseModel(data=result)


# 获取单个委托
@router.get("/orders/{order_id}", response_model=ResponseModel[OrderOut])
async def get_order(order_id: int):
    try:
        order = await Order.get(id=order_id)
    except DoesNotExist:
        raise HTTPException(status_code=404, detail="委托不存在")
    return ResponseModel(data=OrderOut.model_validate(order))


# 获取所有委托（支持分页和过滤）
@router.get("/orders", response_model=ResponseModel[list[OrderOut]])
async def list_orders(
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=1000),
        strategy_id: Optional[int] = None,
        symbol: Optional[str] = None,
        status: Optional[str] = None,
        side: Optional[str] = None,
        grid_index: Optional[int] = None,
        parent_order_id: Optional[int] = None,
):
    queryset = Order.all()

    # 动态过滤
    if strategy_id is not None:
        queryset = queryset.filter(strategy_id=strategy_id)
    if symbol is not None:
        queryset = queryset.filter(symbol=symbol)
    if status is not None:
        queryset = queryset.filter(status=status)
    if side is not None:
        queryset = queryset.filter(side=side)
    if grid_index is not None:
        queryset = queryset.filter(grid_index=grid_index)
    if parent_order_id is not None:
        queryset = queryset.filter(parent_order_id=parent_order_id)

    orders = await queryset.offset(skip).limit(limit).order_by("-created_at")
    return ResponseModel(data=[OrderOut.model_validate(o) for o in orders])


@router.get("/buy_records", response_model=ResponseModel[list[BuyOut]])
async def list_buy_records(
        strategy_id: Optional[int] = None,
        symbol: Optional[str] = None,
        is_sold: Optional[bool] = False,  # 默认只返回未全部卖出的买入
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=1000),
):
    queryset = Buy.all()

    if strategy_id is not None:
        queryset = queryset.filter(strategy_id=strategy_id)
    if symbol is not None:
        queryset = queryset.filter(symbol=symbol)
    if is_sold is not None:
        queryset = queryset.filter(is_sold=is_sold)

    # 按创建时间倒序
    buys = await queryset.offset(skip).limit(limit).order_by("-created_at")

    # 转换为响应模型
    result = []
    for b in buys:
        result.append(BuyOut(
            id=b.id,
            order_id=b.order.id if b.order else None,
            strategy_id=b.strategy_id,
            symbol=b.symbol,
            price=b.price,
            total_quantity=b.total_quantity,
            total_fee=b.total_fee,
            sold_quantity=b.sold_quantity,
            is_sold=b.is_sold,
            created_at=b.created_at,
            updated_at=b.updated_at,
        ))
    return ResponseModel(data=result)
