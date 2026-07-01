from tortoise import BaseDBAsyncClient

RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
        ALTER TABLE `orders` ADD `trade_price` DOUBLE NOT NULL COMMENT '成交价格' DEFAULT 0;
        ALTER TABLE `orders` ADD `trade_fee` DOUBLE NOT NULL COMMENT '成交手续费' DEFAULT 0;"""


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
        ALTER TABLE `orders` DROP COLUMN `trade_price`;
        ALTER TABLE `orders` DROP COLUMN `trade_fee`;"""


MODELS_STATE = (
    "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"
)
