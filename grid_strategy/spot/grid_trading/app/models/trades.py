from tortoise import models, fields


class Order(models.Model):
    id = fields.IntField(pk=True)

    strategy = fields.ForeignKeyField(
        "models.Strategy",
        related_name="orders",
        on_delete=fields.CASCADE,
    )

    symbol = fields.CharField(max_length=20, index=True, description='币对')

    side = fields.CharField(max_length=10, description='买入/卖出')
    price = fields.FloatField(description='委托价格')
    number = fields.FloatField(description='委托数量')

    filled_number = fields.FloatField(default=0, description='成交数量')
    trade_price = fields.FloatField(default=0, description='成交价格')
    trade_fee = fields.FloatField(default=0, description='成交手续费')

    # NEW / PARTIALLY_FILLED / FILLED / CANCELED
    status = fields.CharField(
        max_length=20,
        default="NEW",
        description='委托状态'
    )

    grid_index = fields.IntField(null=True, description='第几层网格（关键）')

    client_order_id = fields.CharField(
        max_length=64,
        null=True,
        description='对应交易所ID'
    )

    parent_order_id = fields.IntField(null=True, description='网格配对单')

    created_at = fields.DatetimeField(auto_now_add=True, description='创建时间')
    updated_at = fields.DatetimeField(auto_now=True, description='修改时间')

    class Meta:
        table = "orders"
        indexes = [
            ("symbol", "status"),
        ]


class Fill(models.Model):
    id = fields.IntField(pk=True)

    order = fields.ForeignKeyField(
        "models.Order",
        related_name="fills",
        on_delete=fields.CASCADE
    )

    price = fields.FloatField(description='成交价格')
    number = fields.FloatField(description='成交数量')
    total_fee = fields.FloatField(default=0, description='总手续费')

    created_at = fields.DatetimeField(auto_now_add=True, description='创建时间')
    updated_at = fields.DatetimeField(auto_now=True, description='修改时间')

    class Meta:
        table = "fills"

class Buy(models.Model):
    id = fields.IntField(pk=True)
    order = fields.ForeignKeyField("models.Order", related_name="buy", null=True, on_delete=fields.SET_NULL)
    strategy = fields.ForeignKeyField("models.Strategy", related_name="buy")
    symbol = fields.CharField(max_length=20)
    price = fields.FloatField(description='买入均价')
    total_quantity = fields.FloatField(description='买入总数量')
    total_fee = fields.FloatField(default=0, description='买入手续费')
    sold_quantity = fields.FloatField(default=0, description='已卖出数量')
    is_sold = fields.BooleanField(default=False, description='是否全部卖出')
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "buy"


class Sell(models.Model):
    id = fields.IntField(pk=True)
    order = fields.ForeignKeyField("models.Order", related_name="sell", null=True, on_delete=fields.SET_NULL)
    strategy = fields.ForeignKeyField("models.Strategy", related_name="sell")
    symbol = fields.CharField(max_length=20)
    price = fields.FloatField(description='卖出均价')
    quantity = fields.FloatField(description='卖出数量')
    fee = fields.FloatField(default=0, description='卖出手续费')
    profit = fields.FloatField(default=0, description='利润')
    buy_trade = fields.ForeignKeyField("models.Buy", related_name="sell", null=True, on_delete=fields.SET_NULL)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "sell"


class Position(models.Model):
    id = fields.IntField(pk=True)
    strategy = fields.ForeignKeyField("models.Strategy", related_name="positions")
    symbol = fields.CharField(max_length=20)
    total_quantity = fields.FloatField(default=0, description='当前持仓数量')
    total_cost = fields.FloatField(default=0, description='总成本（含手续费）')
    total_profit = fields.FloatField(default=0, description='总利润（已实现+未实现）')
    realized_profit = fields.FloatField(default=0, description='已实现利润')
    unrealized_profit = fields.FloatField(default=0, description='未实现利润')
    total_fee = fields.FloatField(default=0, description='总手续费')
    avg_cost_price = fields.FloatField(default=0, description='平均成本价')
    current_price = fields.FloatField(default=0, description='最新价')
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "positions"
        unique_together = (("strategy", "symbol"),)