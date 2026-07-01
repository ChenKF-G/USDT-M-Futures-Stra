import pandas as pd
import numpy as np

DATA_PATH = "tick_log.csv"
HOLD_SECONDS = 10
FEE = 0.0005

df = pd.read_csv(DATA_PATH)

df["time"] = pd.to_datetime(df["time"])
df = df.sort_values("time").reset_index(drop=True)

# =========================
# 构造未来收益
# =========================
future_prices = []

for i in range(len(df)):
    t0 = df.loc[i, "time"]
    future = df[df["time"] > t0 + pd.Timedelta(seconds=HOLD_SECONDS)]

    if len(future) == 0:
        future_prices.append(np.nan)
    else:
        future_prices.append(future.iloc[0]["price"])

df["future_price"] = future_prices
df["ret"] = df["future_price"] / df["price"] - 1

df = df.dropna()

# =========================
# 策略收益
# =========================
df["strategy_ret"] = df["signal"] * df["ret"] - FEE

# =========================
# 统计
# =========================
cum = (1 + df["strategy_ret"]).cumprod()

print("\n===== Tick回放回测 =====")
print(f"收益: {cum.iloc[-1] - 1:.4f}")
print(f"夏普: {df['strategy_ret'].mean() / (df['strategy_ret'].std()+1e-9) * np.sqrt(365*24*60):.4f}")
print(f"最大回撤: {(cum / cum.cummax() - 1).min():.4f}")
print(f"交易次数: {len(df)}")