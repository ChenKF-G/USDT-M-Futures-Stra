import pandas as pd
import numpy as np
import lightgbm as lgb
from sklearn.preprocessing import StandardScaler
import joblib

# =========================
# 参数
# =========================
DATA_PATH = "processed_data.csv"
TEST_RATIO = 0.2
TRADE_COST = 0.0005
HOLD_BARS = 5

PRED_TH = 0.002   # 交易阈值

# =========================
# 特征工程（强化版）
# =========================
def add_features(df):
    df = df.copy()

    df["return"] = df["close"].pct_change()

    # ===== order flow =====
    df["taker_buy_ratio"] = df["taker_buy_volume"] / (df["volume"] + 1e-9)

    df["imbalance"] = (
        df["taker_buy_volume"] - (df["volume"] - df["taker_buy_volume"])
    ) / (df["volume"] + 1e-9)

    df["buy_pressure"] = df["taker_buy_ratio"].rolling(5).mean()

    df["vol_spike"] = df["volume"] / df["volume"].rolling(20).mean()

    df["flow_momentum"] = df["imbalance"] * df["return"]

    # ===== 强化特征 =====
    df["imbalance_5"] = df["imbalance"].rolling(5).mean()
    df["imbalance_10"] = df["imbalance"].rolling(10).mean()
    df["imbalance_20"] = df["imbalance"].rolling(20).mean()

    df["taker_ratio_5"] = df["taker_buy_ratio"].rolling(5).mean()
    df["taker_ratio_10"] = df["taker_buy_ratio"].rolling(10).mean()

    df["imbalance_diff"] = df["imbalance"].diff()
    df["imbalance_acc"] = df["imbalance_diff"].diff()

    df["strong_buy"] = (df["taker_buy_ratio"] > 0.6).astype(int)
    df["strong_sell"] = (df["taker_buy_ratio"] < 0.4).astype(int)

    df["vol_zscore"] = (df["volume"] - df["volume"].rolling(20).mean()) / (
        df["volume"].rolling(20).std() + 1e-9
    )

    df["price_momentum"] = df["close"].pct_change(5)

    # ===== 标签（回归）=====
    future_ret = df["close"].shift(-HOLD_BARS) / df["close"] - 1
    df["target"] = future_ret

    df = df.dropna().reset_index(drop=True)

    return df


# =========================
# 回测（强化版）
# =========================
def backtest(df, features, model, scaler):
    df = df.copy()

    X = scaler.transform(df[features])
    df["pred"] = model.predict(X)

    # ===== 信号 =====
    df["signal"] = 0
    df.loc[df["pred"] > PRED_TH, "signal"] = 1
    df.loc[df["pred"] < -PRED_TH, "signal"] = -1

    # ===== 过滤（关键）=====
    df["filter"] = (
        (df["vol_spike"] > 1.2) &
        (df["vol_zscore"].abs() > 0.5)
    )

    position = np.zeros(len(df))
    hold = 0

    for i in range(len(df)):
        if hold > 0:
            position[i] = position[i-1]
            hold -= 1
            continue

        if df["signal"].iloc[i] != 0 and df["filter"].iloc[i]:
            position[i] = df["signal"].iloc[i]
            hold = HOLD_BARS

    df["position"] = position

    df["ret"] = df["close"].pct_change().shift(-1)
    df["strategy_ret"] = df["position"] * df["ret"]

    df["trade"] = df["position"].diff().abs()
    df["strategy_ret"] -= df["trade"] * TRADE_COST

    df = df.dropna()

    cum = (1 + df["strategy_ret"]).cumprod()

    print("\n===== 回测结果（强化版） =====")
    print(f"收益: {cum.iloc[-1] - 1:.4f}")
    print(f"夏普: {df['strategy_ret'].mean() / (df['strategy_ret'].std()+1e-9) * np.sqrt(365):.4f}")
    print(f"最大回撤: {(cum / cum.cummax() - 1).min():.4f}")
    print(f"交易次数: {df['trade'].sum()}")


# =========================
# 主程序
# =========================
def main():
    df = pd.read_csv(DATA_PATH)

    if "taker_buy_volume" not in df.columns:
        raise ValueError("缺少 taker_buy_volume")

    df = add_features(df)

    features = [
        "taker_buy_ratio","imbalance","buy_pressure","vol_spike","flow_momentum",
        "imbalance_5","imbalance_10","imbalance_20",
        "taker_ratio_5","taker_ratio_10",
        "imbalance_diff","imbalance_acc",
        "strong_buy","strong_sell",
        "vol_zscore","price_momentum"
    ]

    # 防炸检查
    missing = [f for f in features if f not in df.columns]
    if missing:
        raise ValueError(f"缺失特征: {missing}")

    split = int(len(df)*(1-TEST_RATIO))
    train = df.iloc[:split]
    test = df.iloc[split:]

    X_train = train[features]
    y_train = train["target"]

    X_test = test[features]

    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_test = scaler.transform(X_test)

    model = lgb.LGBMRegressor(
        n_estimators=800,
        learning_rate=0.03,
        max_depth=6,
        num_leaves=31
    )

    model.fit(X_train, y_train)

    backtest(test, features, model, scaler)

    joblib.dump(model, "model_flow_v2.pkl")
    joblib.dump(scaler, "scaler_flow_v2.pkl")


if __name__ == "__main__":
    main()