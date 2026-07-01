from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class OrderCreate(BaseModel):
    strategy_id: int  # 关联的策略 ID
    symbol: str = Field(max_length=20)
    side: str = Field(max_length=10)  # 买入/卖出
    price: float
    number: float  # 委托数量
    grid_index: Optional[int] = None  # 第几层网格
    client_order_id: Optional[str] = Field(None, max_length=64)
    parent_order_id: Optional[int] = None


class OrderUpdate(BaseModel):
    order_id: int
    status: Optional[str] = None  # NEW / PARTIALLY_FILLED / FILLED / CANCELED
    filled_number: Optional[float] = None
    client_order_id: Optional[str] = None
    price: Optional[float] = None  # 允许修改价格（如果交易所支持）
    number: Optional[float] = None  # 允许修改数量
    trade_price: Optional[float] = None  # 成交价格
    trade_fee: Optional[float] = None  # 成交手续费

    symbol: Optional[str] = None
    side: Optional[str] = None
    grid_index: Optional[int] = None
    parent_order_id: Optional[int] = None


class OrderOut(BaseModel):
    id: int
    strategy_id: int
    symbol: str
    side: str
    price: float
    number: float
    filled_number: float
    status: str
    grid_index: Optional[int]
    client_order_id: Optional[str]
    parent_order_id: Optional[int]
    trade_price: Optional[float] = None
    trade_fee: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BuyOut(BaseModel):
    id: int
    order_id: Optional[int]  # 关联的订单ID
    strategy_id: int
    symbol: str
    price: float
    total_quantity: float
    total_fee: float
    sold_quantity: float
    is_sold: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
