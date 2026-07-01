from tortoise import models, fields


class Strategy(models.Model):
    id = fields.IntField(pk=True)

    symbol = fields.CharField(max_length=20, index=True, description='币对(USDT/DOGE)')
    strategy_type = fields.CharField(max_length=20 ,description='策略种类')

    params = fields.JSONField(description='网格参数：间距、层数等')

    status = fields.CharField(max_length=20, default="stopped")  # active / stopped

    created_at = fields.DatetimeField(auto_now_add=True, description='创建时间')
    updated_at = fields.DatetimeField(auto_now=True, description='修改时间')

    # 反向关联
    orders: fields.ReverseRelation["Order"]

    class Meta:
        table = "strategies"