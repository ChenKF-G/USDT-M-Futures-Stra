from tortoise import BaseDBAsyncClient

RUN_IN_TRANSACTION = True


async def upgrade(db: BaseDBAsyncClient) -> str:
    return """
        CREATE TABLE IF NOT EXISTS `buy` (
    `id` INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
    `symbol` VARCHAR(20) NOT NULL,
    `price` DOUBLE NOT NULL COMMENT '买入均价',
    `total_quantity` DOUBLE NOT NULL COMMENT '买入总数量',
    `total_fee` DOUBLE NOT NULL COMMENT '买入手续费' DEFAULT 0,
    `sold_quantity` DOUBLE NOT NULL COMMENT '已卖出数量' DEFAULT 0,
    `is_sold` BOOL NOT NULL COMMENT '是否全部卖出' DEFAULT 0,
    `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `order_id` INT,
    `strategy_id` INT NOT NULL,
    CONSTRAINT `fk_buy_orders_0e8ab3c2` FOREIGN KEY (`order_id`) REFERENCES `orders` (`id`) ON DELETE SET NULL,
    CONSTRAINT `fk_buy_strategi_a0fb2821` FOREIGN KEY (`strategy_id`) REFERENCES `strategies` (`id`) ON DELETE CASCADE
) CHARACTER SET utf8mb4;
        CREATE TABLE IF NOT EXISTS `positions` (
    `id` INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
    `symbol` VARCHAR(20) NOT NULL,
    `total_quantity` DOUBLE NOT NULL COMMENT '当前持仓数量' DEFAULT 0,
    `total_cost` DOUBLE NOT NULL COMMENT '总成本（含手续费）' DEFAULT 0,
    `total_profit` DOUBLE NOT NULL COMMENT '总利润（已实现+未实现）' DEFAULT 0,
    `realized_profit` DOUBLE NOT NULL COMMENT '已实现利润' DEFAULT 0,
    `unrealized_profit` DOUBLE NOT NULL COMMENT '未实现利润' DEFAULT 0,
    `total_fee` DOUBLE NOT NULL COMMENT '总手续费' DEFAULT 0,
    `avg_cost_price` DOUBLE NOT NULL COMMENT '平均成本价' DEFAULT 0,
    `current_price` DOUBLE NOT NULL COMMENT '最新价' DEFAULT 0,
    `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `strategy_id` INT NOT NULL,
    UNIQUE KEY `uid_positions_strateg_8953e6` (`strategy_id`, `symbol`),
    CONSTRAINT `fk_position_strategi_394f7e6c` FOREIGN KEY (`strategy_id`) REFERENCES `strategies` (`id`) ON DELETE CASCADE
) CHARACTER SET utf8mb4;
        CREATE TABLE IF NOT EXISTS `sell` (
    `id` INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
    `symbol` VARCHAR(20) NOT NULL,
    `price` DOUBLE NOT NULL COMMENT '卖出均价',
    `quantity` DOUBLE NOT NULL COMMENT '卖出数量',
    `fee` DOUBLE NOT NULL COMMENT '卖出手续费' DEFAULT 0,
    `profit` DOUBLE NOT NULL COMMENT '利润' DEFAULT 0,
    `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    `buy_trade_id` INT,
    `order_id` INT,
    `strategy_id` INT NOT NULL,
    CONSTRAINT `fk_sell_buy_e14c7091` FOREIGN KEY (`buy_trade_id`) REFERENCES `buy` (`id`) ON DELETE SET NULL,
    CONSTRAINT `fk_sell_orders_9d97bc57` FOREIGN KEY (`order_id`) REFERENCES `orders` (`id`) ON DELETE SET NULL,
    CONSTRAINT `fk_sell_strategi_a3daf555` FOREIGN KEY (`strategy_id`) REFERENCES `strategies` (`id`) ON DELETE CASCADE
) CHARACTER SET utf8mb4;"""


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
        DROP TABLE IF EXISTS `sell`;
        DROP TABLE IF EXISTS `buy`;
        DROP TABLE IF EXISTS `positions`;"""


MODELS_STATE = (
    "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"
    "O03IK4Sa23+9vPwPir447w=="
)
