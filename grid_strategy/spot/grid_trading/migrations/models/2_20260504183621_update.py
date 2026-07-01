from tortoise import BaseDBAsyncClient

RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
        ALTER TABLE `strategies` ALTER COLUMN `status` SET DEFAULT 'stopped';"""


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
        ALTER TABLE `strategies` ALTER COLUMN `status` SET DEFAULT '状态';"""


MODELS_STATE = (
    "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"
    "B3f7w8/QcHdFgd"
)
