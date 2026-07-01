from typing import Optional

from pydantic import BaseModel, Field, field_validator


# 网格参数结构（核心）
class GridParams(BaseModel):
    grid_spacing: Optional[float] = Field(default=None, description="网格间距")
    grid_count: Optional[int] = Field(default=None, description="网格层数")
    upper_price: Optional[float] = None
    lower_price: Optional[float] = None
    investment: Optional[float] = None
    init_qty: Optional[float] = None  # 初始化数量
    init_price: Optional[float] = None  # 初始化价格（若空则使用 lower_price）

    # 参数校验
    @field_validator("grid_spacing")
    @classmethod
    def check_spacing(cls, v):
        if v is not None and v <= 0:
            raise ValueError("grid_spacing 必须大于0")
        return v


# 返回结构
class StrategyOut(BaseModel):
    id: int
    symbol: str
    strategy_type: str
    params: Optional[GridParams]
    status: str

    model_config = {
        "from_attributes": True
    }


# 创建请求
class StrategyCreate(BaseModel):
    symbol: str
    strategy_type: str
    params: Optional[GridParams] = None


class StrategyUpdate(BaseModel):
    symbol: Optional[str] = None
    strategy_type: Optional[str] = None
    params: Optional[GridParams] = None
    status: Optional[str] = None
