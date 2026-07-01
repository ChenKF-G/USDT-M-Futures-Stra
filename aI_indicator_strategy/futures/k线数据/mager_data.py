import pandas as pd
import numpy as np
import glob


# ==============================
# 1. 读取 & 合并 CSV
# ==============================

def load_data(path):
    files = glob.glob(path + "/*.csv")
    df_list = []
    for f in files:
        # 第一行作为列名（如果文件没有列名，则使用 header=None，这里假设有）
        df = pd.read_csv(f, header=0)
        # 强制使用统一的列名（顺序要与文件实际列顺序一致）
        df.columns = [
            "open_time", "open", "high", "low", "close", "volume",
            "close_time", "quote_volume", "num_trades",
            "taker_buy_volume",
            "taker_buy_quote_volume",
            "ignore"
        ]
        df_list.append(df)
    df = pd.concat(df_list, ignore_index=True)
    return df


# ==============================
# 2. 数据清洗
# ==============================

def clean_data(df):
    df = df.copy()

    # ---------- 处理 open_time ----------
    # 检查 open_time 列的类型
    if not pd.api.types.is_datetime64_any_dtype(df["open_time"]):
        # 尝试转换为数值（如果是字符串数字）
        df["open_time"] = pd.to_numeric(df["open_time"], errors="coerce")
        # 删除转换失败的行（open_time 为 NaN）
        df = df.dropna(subset=["open_time"])
        # 转换为 datetime（单位：毫秒）
        df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
    # 如果已经是 datetime，则不需要转换

    # 数值转换
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 删除含有 NaN 的价格行
    df = df.dropna(subset=["open", "high", "low", "close", "volume"])

    # 排序 & 去重
    df = df.sort_values("open_time")
    df = df.drop_duplicates("open_time")

    # 删除价格为 0 的异常
    df = df[df["close"] > 0]

    for col in ["open", "high", "low", "close", "volume", "taker_buy_volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["open", "high", "low", "close", "volume", "taker_buy_volume"])

    return df


# ==============================
# 3. 特征工程
# ==============================

def add_features(df):
    df = df.copy()
    # 收益率
    df["return"] = df["close"].pct_change()
    # 波动范围
    df["range"] = (df["high"] - df["low"]) / df["close"]
    # 成交量
    df["vol_ma"] = df["volume"].rolling(20).mean()
    df["vol_ratio"] = df["volume"] / df["vol_ma"]
    # 均线趋势
    df["ma5"] = df["close"].rolling(5).mean()
    df["ma20"] = df["close"].rolling(20).mean()
    df["trend"] = df["ma5"] / df["ma20"] - 1
    # K线结构
    df["body"] = (df["close"] - df["open"]) / df["open"]
    df["upper_shadow"] = (
                                 df["high"] - df[["open", "close"]].max(axis=1)
                         ) / df["close"]
    df["lower_shadow"] = (
                                 df[["open", "close"]].min(axis=1) - df["low"]
                         ) / df["close"]

    # ===== order flow =====
    df["taker_buy_ratio"] = df["taker_buy_volume"] / (df["volume"] + 1e-9)

    df["imbalance"] = (
                              df["taker_buy_volume"] - (df["volume"] - df["taker_buy_volume"])
                      ) / (df["volume"] + 1e-9)

    df["buy_pressure"] = df["taker_buy_ratio"].rolling(5).mean()

    df["vol_spike"] = df["volume"] / df["volume"].rolling(20).mean()

    df["flow_momentum"] = df["imbalance"] * df["return"]

    # ===== 多窗口 order flow =====
    df["imbalance_5"] = df["imbalance"].rolling(5).mean()
    df["imbalance_10"] = df["imbalance"].rolling(10).mean()
    df["imbalance_20"] = df["imbalance"].rolling(20).mean()

    df["taker_ratio_5"] = df["taker_buy_ratio"].rolling(5).mean()
    df["taker_ratio_10"] = df["taker_buy_ratio"].rolling(10).mean()

    # ===== 动量（非常关键）=====
    df["imbalance_diff"] = df["imbalance"].diff()
    df["imbalance_acc"] = df["imbalance_diff"].diff()

    # ===== 强信号标记 =====
    df["strong_buy"] = (df["taker_buy_ratio"] > 0.6).astype(int)
    df["strong_sell"] = (df["taker_buy_ratio"] < 0.4).astype(int)

    # ===== 成交量结构 =====
    df["vol_zscore"] = (df["volume"] - df["volume"].rolling(20).mean()) / (
            df["volume"].rolling(20).std() + 1e-9
    )

    # ===== 价格确认（避免假信号）=====
    df["price_momentum"] = df["close"].pct_change(5)

    return df


# ==============================
# 4. 标签生成
# ==============================

def add_labels(df, horizon=15):
    df = df.copy()
    df["future_close"] = df["close"].shift(-horizon)
    df["target"] = 0
    # 上涨
    df.loc[df["future_close"] > df["close"] * 1.002, "target"] = 1
    # 下跌
    df.loc[df["future_close"] < df["close"] * 0.998, "target"] = -1
    return df


# ==============================
# 5. 最终处理（训练用数据）
# ==============================

def prepare_dataset(path):
    print("Loading CSV...")
    df = load_data(path)
    print("Cleaning data...")
    df = clean_data(df)
    print("Adding features...")
    df = add_features(df)
    df = clip_outliers(df)
    print("Adding labels...")
    df = add_labels(df, horizon=15)
    print("Dropping NaN...")
    df = df.dropna()
    print("Done. Data size:", len(df))

    if "taker_buy_volume" not in df.columns:
        raise ValueError("taker_buy_volume 丢了，数据有问题！")

    return df


# ==============================
# 6. 新增：输出数据统计信息（打印 + 保存到文件）
# ==============================

def output_stats(df, output_file="data_stats.txt"):
    """
    输出数据集的统计信息：
        - target 各类别数量
        - 数据集总行数
        - 各数值列的统计描述（describe）
    同时打印到控制台，并保存到文本文件。
    """
    with open(output_file, "w", encoding="utf-8") as f:
        # 写入 target 类别分布
        print("\n=== Target value_counts ===")
        print(df["target"].value_counts())
        f.write("=== Target value_counts ===\n")
        f.write(df["target"].value_counts().to_string())
        f.write("\n\n")

        # 写入数据集大小
        print("\n=== Dataset length ===")
        print(len(df))
        f.write("=== Dataset length ===\n")
        f.write(str(len(df)))
        f.write("\n\n")

        # 写入描述性统计
        print("\n=== Data describe ===")
        print(df.describe())
        f.write("=== Data describe ===\n")
        f.write(df.describe().to_string())
        f.write("\n")

    print(f"\n统计信息已保存到文件: {output_file}")


def clip_outliers(df):
    df = df.copy()

    cols = [
        "return", "range", "vol_ratio",
        "body", "upper_shadow", "lower_shadow"
    ]

    for col in cols:
        lower = df[col].quantile(0.01)
        upper = df[col].quantile(0.99)

        df[col] = df[col].clip(lower, upper)

    return df


# ==============================
# 主程序
# ==============================

if __name__ == "__main__":
    path = "data"  # 👉 改成你的CSV目录

    df = prepare_dataset(path)

    # 保存处理后的数据
    df.to_csv("processed_data.csv", index=False)
    print("处理后的数据已保存到 processed_data.csv")

    # 👇 新增：调用统计输出方法
    output_stats(df, output_file="data_stats.txt")
