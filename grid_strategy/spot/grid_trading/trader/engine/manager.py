from app.loger import logger
from trader.engine.executor_polling import GridExecutor
import logging

class Manager:

    def __init__(self, api, client, precision):
        self.api = api
        self.client = client
        self.precision = precision
        self.executors = {}

    def sync_strategies(self):
        strategies = self.api.get_strategies()

        for s in strategies:
            sid = s["id"]

            if s["status"] == "active":
                if sid not in self.executors:
                    ex = GridExecutor(s, self.client, self.api, self.precision)
                    ex.init_grid()
                    self.executors[sid] = ex

            else:
                if sid in self.executors:
                    logger.info(f'全部撤单：{s["symbol"]}')

                    ex = self.executors[sid]
                    ex.cancel_all_orders(s["symbol"])

                    del self.executors[sid]

    def run_once(self):
        for ex in self.executors.values():
            ex.check_orders()
