from app.loger import logger
from trader.utils.precision import floor_to_step, format_price_5dp


# TODO 需要获取成交价格，成交时间，手续费
# TODO 买入卖出各需要添加单独间隔字段，下跌xx买入，上涨xx卖出
# TODO 部分成交需要处理
# TODO 前端显示持仓，买入卖出成交

class GridExecutor:

    def __init__(self, strategy, client, api, precision):
        self.s = strategy
        self.client = client
        self.api = api
        self.precision = precision

        self.symbol = strategy["symbol"]
        self.params = strategy["params"]

        self.orders = {}
        logger.info(f"初始化网格执行器 symbol={self.symbol} params={self.params}")

    # ======================
    # 初始化网格（核心）
    # ======================
    def init_grid(self):
        """初始化网格：先尝试从数据库未卖出的买入记录中挂卖单，否则走原有挂买单逻辑"""
        # 只有当本地还没有任何订单记录时才取消（可能是全新的启动）
        if not self.orders:
            self._cancel_all_open_orders()

        # 获取未卖出的买入记录
        buys = self.api.get_buy_records(strategy_id=self.s["id"], is_sold=False)
        if buys:
            logger.info(f"检测到 {len(buys)} 条未完全卖出的买入记录，将根据它们挂出卖单")
            for buy in buys:
                remaining_qty = buy["total_quantity"] - buy["sold_quantity"]
                if remaining_qty <= 0:
                    continue
                sell_price = buy["price"] + self.params["grid_spacing"]
                # 确保价格精度并下单
                self.place_order("SELL", sell_price, remaining_qty)
        else:
            # 没有未卖出买入，走原有挂买单逻辑
            self._init_buy_grid()

    def _init_buy_grid(self):
        """原有的初始化网格（挂买单）逻辑"""
        p = self.params
        start_price = p["init_price"]
        spacing = p["grid_spacing"]
        lower = p["lower_price"]
        count = p["grid_count"]
        qty = p["init_qty"]

        logger.info(
            f"开始初始化网格: symbol={self.symbol}, start_price={start_price}, spacing={spacing}, lower={lower}, count={count}, qty={qty}")

        price = start_price
        placed = 0
        for i in range(count):
            if price < lower:
                logger.info(f"价格 {price} 已低于下限 {lower}，停止挂单")
                break
            logger.debug(f"准备挂买单: 层级={i + 1}, 价格={price}, 数量={qty}")
            self.place_order("BUY", price, qty)
            placed += 1
            price -= spacing

        logger.info(f"网格初始化完成，共挂出 {placed} 笔买单")

    # ======================
    # 下单（完全固定 qty）
    # ======================
    def place_order(self, side, price, qty):
        p = self.precision[self.symbol]
        ps = p["price_step"]
        qs = p["qty_step"]

        price = floor_to_step(price, ps)
        qty = floor_to_step(qty, qs)
        price = format_price_5dp(price)

        if qty <= 0:
            logger.warning(f"下单数量为0，跳过下单: side={side}, price={price}, qty={qty}")
            return

        logger.info(f"开始下单: side={side}, price={price}, qty={qty}, symbol={self.symbol}")

        try:
            order = self.client.new_order(
                symbol=self.symbol,
                side=side,
                type="LIMIT",
                timeInForce="GTC",
                price=format(price, ".8f"),
                quantity=format(qty, ".8f")
            )
            oid = order["orderId"]
            logger.info(f"下单成功: 订单ID={oid}, side={side}, price={price}, qty={qty}, 原始返回={order}")

            self.orders[oid] = {
                "side": side,
                "price": price,
                "qty": qty,
                "status": "NEW"
            }

            data = {
                "strategy_id": self.s["id"],
                "symbol": self.symbol,
                "side": side,
                "price": price,
                "number": qty,
                "client_order_id": str(oid),
            }
            self.api.create_order(data)
            logger.debug(f"本地数据库记录订单: {data}")

        except Exception as e:
            logger.error(f"下单失败: side={side}, price={price}, qty={qty}, error={e}", exc_info=True)

    # ======================
    # 轮询订单
    # ======================
    def check_orders(self):
        for oid, o in list(self.orders.items()):
            try:
                res = self.client.get_order(
                    symbol=self.symbol,
                    orderId=oid
                )
                status = res["status"]
                if status == o["status"]:
                    continue

                # 状态发生变化
                logger.info(f"订单状态变化: orderId={oid}, 旧状态={o['status']}, 新状态={status}, 订单详情={res}")

                old = o["status"]
                o["status"] = status
                price = o["price"]
                qty = o["qty"]
                side = o["side"]

                fee_data = self.calc_fee(price, qty, side)

                data = {
                    "order_id": oid,
                    "status": status,
                    "trade_price": price,  # TODO 先用委托价测试
                    "trade_fee": format_price_5dp(fee_data['fee_usdt']),
                    "filled_number": qty
                }

                self.api.update_order_status(data)

                if status == "FILLED" and old != "FILLED":
                    logger.info(
                        f"订单成交: orderId={oid}, filled_qty={res.get('executedQty')}, avg_price={res.get('cummulativeQuoteQty')}")
                    self.on_filled(res)
                    del self.orders[oid]
                    logger.debug(f"成交后删除本地订单记录: {oid}")

                elif status in ("CANCELED", "EXPIRED"):
                    logger.info(f"订单已取消或过期: orderId={oid}, status={status}")
                    del self.orders[oid]

            except Exception as e:
                logger.error(f"轮询订单失败: orderId={oid}, error={e}", exc_info=True)

    # ======================
    # 成交补单（核心循环）
    # ======================
    def on_filled(self, order):
        side = order["side"]
        price = float(order["price"])
        qty = float(order["executedQty"])
        spacing = self.params.get("grid_spacing", 0.01)

        logger.info(f"处理成交补单: 原订单 side={side}, price={price}, qty={qty}, spacing={spacing}")

        if side == "BUY":
            new_price = price + spacing
            logger.info(f"买单成交，补卖单: new_price={new_price}, qty={qty}")
            self.place_order("SELL", new_price, qty)
        else:
            new_price = price - spacing
            logger.info(f"卖单成交，补买单: new_price={new_price}, qty={qty}")
            self.place_order("BUY", new_price, qty)

    def calc_fee(self, price: float, qty: float, side: str, fee_rate: float = 0.001):
        """
        计算币安现货手续费（默认0.1%）

        返回：
            fee_amount_usdt: USDT计价手续费
            fee_asset: 如果是SELL，会换算成币
        """

        notional = price * qty  # 成交额

        fee_usdt = notional * fee_rate

        if side == "BUY":
            # BUY：手续费通常扣USDT
            return {
                "fee_usdt": fee_usdt,
                "fee_asset": 0.0,
                "fee_asset_symbol": "USDT"
            }

        else:
            # SELL：手续费扣币（DOGE）
            fee_asset = qty * fee_rate
            return {
                "fee_usdt": fee_usdt,
                "fee_asset": fee_asset,
                "fee_asset_symbol": "DOGE"
            }

    def _cancel_all_open_orders(self):
        """取消该策略下所有未成交订单，并更新数据库状态"""
        try:
            self.client.cancel_open_orders(self.symbol)
            # 更新内存和数据库中的订单状态
            for oid in list(self.orders.keys()):
                self.api.update_order_status({
                    "order_id": str(oid),
                    "status": "CANCELED"
                })
                del self.orders[oid]
            logger.info(f"已取消并标记 {self.symbol} 所有未成交订单")
        except Exception as e:
            logger.error(f"取消订单失败: {e}")

    def cancel_all_orders(self, symbol):
        # 调用交易所撤单接口
        self.client.cancel_open_orders(symbol)

        for oid, o in list(self.orders.items()):
            try:
                self.api.update_order_status({
                    "order_id": str(oid),
                    "status": "CANCELED"
                })
                del self.orders[oid]
                logger.info(f"订单 {oid} 已撤销并更新数据库")
            except Exception as e:
                logger.error(f"更新订单 {oid} 状态失败: {e}")
