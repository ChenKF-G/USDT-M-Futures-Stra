from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from tortoise.contrib.fastapi import register_tortoise

from app.api.router import strategy, trades
from app.core.db_config import TORTOISE_ORM

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发阶段先放开
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(strategy.router, prefix="/strategy", tags=["strategy"])
app.include_router(trades.router, prefix="/trades", tags=["trades"])

register_tortoise(
    app,
    config=TORTOISE_ORM,
    generate_schemas=False,
    add_exception_handlers=True,
)


@app.get("/")
def root():
    return {"msg": "ok"}

# @app.on_event("startup")
# async def print_routes():
#     for route in app.routes:
#         print(route.path, route.methods)
