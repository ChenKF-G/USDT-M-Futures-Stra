import requests
from binance.spot import Spot


class SpotClient:
    def __init__(self, api_key, api_secret, base_url=None, proxies=None):
        self.api_key = api_key
        self.base_url = base_url or "https://api.binance.com"

        self.session = requests.Session()
        self.session.headers.update({
            "X-MBX-APIKEY": api_key
        })

        if proxies:
            self.session.proxies.update(proxies)

        self.client = Spot(
            api_key=api_key,
            api_secret=api_secret,
            base_url=self.base_url,
            proxies=proxies
        )

    def new_listen_key(self):
        url = self.base_url + "/api/v3/userDataStream"

        res = self.session.post(url)

        if res.status_code != 200:
            print("listenKey error:", res.text)
            raise Exception("获取 listenKey 失败")

        return res.json()["listenKey"]

    def keepalive_listen_key(self, listen_key):
        url = self.base_url + "/api/v3/userDataStream"

        res = self.session.put(url, params={"listenKey": listen_key})

        if res.status_code != 200:
            print("keepalive error:", res.text)

    def get_order(self, symbol, orderId):
        return self.client.get_order(symbol=symbol, orderId=orderId)

    def new_order(self, **kwargs):
        return self.client.new_order(**kwargs)

    def cancel_open_orders(self, symbol):
        return self.client.cancel_open_orders(symbol=symbol)

    def get_open_orders(self, symbol):
        return self.client.get_open_orders(symbol=symbol)

    def exchange_info(self):
        return self.client.exchange_info()
