from fastapi import APIRouter, HTTPException
from app.models.strategy import Strategy
from app.schemas.common import ResponseModel
from app.schemas.strategy import StrategyCreate, StrategyOut, GridParams, StrategyUpdate

router = APIRouter()


def enrich_params(params_dict: dict) -> GridParams:
    if not params_dict:
        return None
    # 如果 init_price 为 None 且 lower_price 存在，则用 lower_price 填充
    if params_dict.get("init_price") is None and params_dict.get("lower_price") is not None:
        params_dict = params_dict.copy()  # 避免修改原字典
        params_dict["init_price"] = params_dict["lower_price"]
    return GridParams(**params_dict)


# 创建策略（POST）
@router.post("/strategies", response_model=ResponseModel[StrategyOut])
async def create_strategy(data: StrategyCreate):
    params_dict = data.params.model_dump() if data.params else None
    strategy = await Strategy.create(
        symbol=data.symbol,
        strategy_type=data.strategy_type,
        params=params_dict
    )

    # 处理返回的 params（自动补全 init_price）
    params_obj = enrich_params(strategy.params)
    result = StrategyOut(
        id=strategy.id,
        symbol=strategy.symbol,
        strategy_type=strategy.strategy_type,
        params=params_obj,
        status=strategy.status
    )
    return ResponseModel(data=result)


# 查询所有策略（GET）
@router.get("/strategies", response_model=ResponseModel[list[StrategyOut]])
async def list_strategy():
    strategies = await Strategy.all()
    result = []
    for s in strategies:
        params_obj = enrich_params(s.params)
        result.append(
            StrategyOut(
                id=s.id,
                symbol=s.symbol,
                strategy_type=s.strategy_type,
                params=params_obj,
                status=s.status
            )
        )
    return ResponseModel(data=result)


# 更新策略（POST） —— 支持部分字段更新
@router.post("/strategies/{id}/update", response_model=ResponseModel[StrategyOut])
async def update_strategy(id: int, data: StrategyUpdate):
    strategy = await Strategy.get_or_none(id=id)
    if not strategy:
        raise HTTPException(status_code=404, detail="策略不存在")

    update_data = data.model_dump(exclude_unset=True)
    # 直接更新数据库（params 已经是 dict）
    await strategy.update_from_dict(update_data).save()
    await strategy.refresh_from_db()

    params_obj = enrich_params(strategy.params)
    result = StrategyOut(
        id=strategy.id,
        symbol=strategy.symbol,
        strategy_type=strategy.strategy_type,
        params=params_obj,
        status=strategy.status
    )
    return ResponseModel(data=result)


# 删除策略（POST）
@router.post("/strategies/{id}/delete", response_model=ResponseModel)
async def delete_strategy(id: int):
    strategy = await Strategy.get_or_none(id=id)
    if not strategy:
        raise HTTPException(status_code=404, detail="策略不存在")
    await strategy.delete()
    return ResponseModel(data=None, message="删除成功")