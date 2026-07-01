import requests


class APIClient:
    def __init__(self, base="http://127.0.0.1:8000"):
        self.base = base

    def get_strategies(self):
        return requests.get(f"{self.base}/strategy/strategies").json()["data"]

    def create_order(self, data):
        return requests.post(f"{self.base}/trades/create_order", json=data)

    def update_order_status(self, data):
        return requests.post(
            f"{self.base}/trades/update_order",
            json=data
        )

    def get_buy_records(self, strategy_id=None, symbol=None, is_sold=False, skip=0, limit=100):
        params = {
            "skip": skip,
            "limit": limit,
        }
        if strategy_id is not None:
            params["strategy_id"] = strategy_id
        if symbol is not None:
            params["symbol"] = symbol
        if is_sold is not None:
            params["is_sold"] = is_sold
        resp = requests.get(f"{self.base}/trades/buy_records", params=params)
        return resp.json().get("data", [])
