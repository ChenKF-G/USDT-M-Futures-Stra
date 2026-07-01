import json
import threading
import time
from datetime import datetime

import pandas as pd
from websocket import WebSocketApp

symbol = "dogeusdt"  # 改为 doge


class DataStore:
    def __init__(self):
        self.trades = []
        self.orderbook = {"bid": None, "ask": None}


data_store = DataStore()


# =========================
# 数据记录函数
# =========================
def save_record(trade_imb, book_imb, signal, price):
    record = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f"),
        "price": price,
        "trade_imb": trade_imb,
        "book_imb": book_imb,
        "signal": signal
    }

    df = pd.DataFrame([record])
    df.to_csv("tick_log.csv", mode="a", header=not pd.io.common.file_exists("tick_log.csv"), index=False)


# =========================
# 处理成交
# =========================
def handle_trade(msg):
    data = msg["data"]

    trade = {
        "time": data["T"],
        "price": float(data["p"]),
        "qty": float(data["q"]),
        "is_buyer_maker": data["m"]
    }

    data_store.trades.append(trade)

    if len(data_store.trades) > 1000:
        data_store.trades = data_store.trades[-500:]


# =========================
# 处理盘口
# =========================
def handle_depth(msg):
    data = msg["data"]

    if len(data["b"]) == 0 or len(data["a"]) == 0:
        return

    bid_price = float(data["b"][0][0])
    bid_vol = float(data["b"][0][1])
    ask_price = float(data["a"][0][0])
    ask_vol = float(data["a"][0][1])

    data_store.orderbook["bid"] = (bid_price, bid_vol)
    data_store.orderbook["ask"] = (ask_price, ask_vol)


# =========================
# WS回调
# =========================
def on_message(ws, message):
    msg = json.loads(message)
    stream = msg.get("stream", "")

    if "aggTrade" in stream:
        handle_trade(msg)
    elif "depth" in stream:
        handle_depth(msg)


def on_open(ws):
    print("✅ WebSocket 已连接")

    # 👇 清空旧数据（关键）
    data_store.trades = []
    data_store.orderbook = {"bid": None, "ask": None}


def on_error(ws, error):
    print("❌ WebSocket 错误:", error)


def on_close(ws, close_status_code, close_msg):
    print("🔌 WebSocket 关闭:", close_status_code, close_msg)


# =========================
# 启动WS
# =========================
def start_ws():
    url = "wss://fstream.binance.com/stream?streams=dogeusdt@aggTrade/dogeusdt@depth5@100ms"

    def run():
        while True:
            try:
                print("🚀 正在连接 WS...")

                ws = WebSocketApp(
                    url,
                    on_message=on_message,
                    on_open=on_open,
                    on_error=on_error,
                    on_close=on_close
                )

                ws.run_forever(
                    http_proxy_host="127.0.0.1",
                    http_proxy_port=7897,
                    proxy_type="http",
                    ping_interval=20,   # 👈 心跳
                    ping_timeout=10
                )

                # 无代理时直接用：
                # ws.run_forever()

            except Exception as e:
                print("❌ WS异常:", e)

            print("🔁 5秒后重连...")
            time.sleep(5)

    threading.Thread(target=run, daemon=True).start()



# =========================
# 特征 + 记录
# =========================
def compute_and_log():
    last_signal_time = 0
    cooldown = 5

    while True:
        trades = data_store.trades
        ob = data_store.orderbook

        if len(trades) < 50 or ob["bid"] is None:
            time.sleep(1)
            continue

        df = pd.DataFrame(trades[-100:])

        buy_vol = df[~df["is_buyer_maker"]]["qty"].sum()
        sell_vol = df[df["is_buyer_maker"]]["qty"].sum()
        trade_imb = (buy_vol - sell_vol) / (buy_vol + sell_vol + 1e-9)

        df_short = df.tail(20)
        df_mid = df.tail(50)

        imb_short = (
                            df_short[~df_short["is_buyer_maker"]]["qty"].sum()
                            - df_short[df_short["is_buyer_maker"]]["qty"].sum()
                    ) / (df_short["qty"].sum() + 1e-9)

        imb_mid = (
                          df_mid[~df_mid["is_buyer_maker"]]["qty"].sum()
                          - df_mid[df_mid["is_buyer_maker"]]["qty"].sum()
                  ) / (df_mid["qty"].sum() + 1e-9)

        bid_vol = ob["bid"][1]
        ask_vol = ob["ask"][1]
        book_imb = (bid_vol - ask_vol) / (bid_vol + ask_vol + 1e-9)

        signal = 0
        if imb_short > 0.25 and imb_mid > 0.15 and book_imb > 0:
            signal = 1
        elif imb_short < -0.25 and imb_mid < -0.15 and book_imb < 0:
            signal = -1

        now = time.time()
        if signal != 0 and (now - last_signal_time > cooldown):
            bid = ob["bid"][0]
            ask = ob["ask"][0]
            price = round((bid + ask) / 2, 6)
            print(f"🔥 Signal={signal} price={price}")

            save_record(trade_imb, book_imb, signal, price)

            last_signal_time = now

        time.sleep(1)


# =========================
# 启动
# =========================
threading.Thread(target=start_ws, daemon=True).start()
threading.Thread(target=compute_and_log, daemon=True).start()

while True:
    time.sleep(10)