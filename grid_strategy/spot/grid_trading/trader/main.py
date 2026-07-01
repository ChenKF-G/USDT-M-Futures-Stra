import time

from api_client import APIClient
from app.loger import logger
from engine.manager import Manager
from exchange.spot_client import SpotClient

# API密钥
API_KEY = '3axe2IyUbJos1WgJPU4qhUHCAlMR6l6JdvCnxDbOfJG4fGV3QAxwA0pMenXrGsIV'

# 密钥
API_SECRET = 'S9DVsK2A95SKqtzWAWPPgAr3wzEyOQhCRReXGacWxg2GoERK35pTeRzmL1CrGRTA'

# api地址
BASE_URL = 'https://api.binance.com'

# 代理
PROXIES = {
        "http": "http://127.0.0.1:7897",
        "https": "http://127.0.0.1:7897"
    }


def build_precision(spot: SpotClient):
    info = spot.exchange_info()
    out = {}
    for s in info["symbols"]:
        sym = s["symbol"]
        price_step = None
        qty_step = None
        for f in s["filters"]:
            if f["filterType"] == "PRICE_FILTER":
                price_step = float(f["tickSize"])
            if f["filterType"] == "LOT_SIZE":
                qty_step = float(f["stepSize"])
        if price_step and qty_step:
            out[sym] = {
                "price_step": price_step,
                "qty_step": qty_step,
                "fmt": lambda p, q, ps, qs: (
                    float(int(p / ps) * ps), float(int(q / qs) * qs)
                )
            }
    return out


def main():
    logger.info(f"策略启动...")

    spot = SpotClient(API_KEY, API_SECRET, BASE_URL, PROXIES)
    api = APIClient()

    precision = build_precision(spot)
    mgr = Manager(api, spot, precision)

    last_sync = 0

    logger.info(f"策略启动完成")

    while True:
        try:
            now = time.time()

            if now - last_sync > 60.0:
                mgr.sync_strategies()
                last_sync = now

            mgr.run_once()

        except Exception as e:
            print("error:", e)

        time.sleep(2)


if __name__ == "__main__":
    main()
