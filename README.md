# USDT-M Futures Quantitative Trading

数字货币量化交易策略项目，基于 **Binance（币安）** 交易所，包含两大策略体系：

- **AI Indicator Strategy（AI 指标策略）** — 利用 AI 模型预测市场方向，辅助短线/中长线合约交易
- **Grid Strategy（网格策略）** — 经典的网格交易策略，覆盖**现货**（已完成）和**合约**（待开发）

---

## 项目结构

```
USDT-M-Futures-Stra/
├── aI_indicator_strategy/        # AI 指标策略（开发进度约 10%）
│   ├── spot/                     # 现货 AI 策略（未开始）
│   │   └── __init__.py
│   └── futures/                  # 合约 AI 策略（开发中）
│       ├── __init__.py           # 架构设计文档
│       ├── k线数据/               # K 线数据处理 & 模型训练模块
│       │   ├── mager_data.py     # 特征工程 & 标签生成
│       │   ├── model_training.py # LightGBM 模型训练 & 回测
│       │   └── data/             # 原始 K 线 CSV 数据（DOGEUSDT 1min）
│       └── orderbook_tick/       # 订单簿 / Tick 数据模块
│           ├── collector.py      # WebSocket 实时数据采集
│           └── replay_backtest.py # Tick 级回放回测
│
├── grid_strategy/                # 网格策略
│   ├── spot/                     # 现货网格策略（已完成）
│   │   ├── grid_frontend/        # 前端 — Vue 3 + Element Plus
│   │   │   └── src/
│   │   │       ├── views/strategy.vue  # 策略管理页面
│   │   │       ├── views/orders.vue    # 订单管理页面
│   │   │       └── api/                # Axios API 封装
│   │   └── grid_trading/         # 后端 — FastAPI + 交易引擎
│   │       ├── app/              # FastAPI REST API
│   │       │   ├── models/       # 数据模型（Strategy, Order, Buy, Sell, Position 等）
│   │       │   ├── schemas/      # Pydantic 请求/响应 Schema
│   │       │   ├── api/router/   # API 路由（策略 CRUD、订单查询）
│   │       │   └── core/         # 数据库配置（MySQL + Tortoise ORM）
│   │       ├── trader/           # 独立交易引擎进程
│   │       │   ├── engine/executor_polling.py  # 网格策略核心执行器
│   │       │   ├── engine/manager.py           # 策略同步 & 执行器管理
│   │       │   ├── exchange/spot_client.py     # 币安现货 API 客户端
│   │       │   └── main.py      # 引擎主循环入口
│   │       └── migrations/       # Aerich 数据库迁移文件
│   └── futures/                  # 合约网格策略（未开始）
│       └── __init__.py
│
├── requirements.txt              # Python 依赖
└── README.md                     # 本文件
```

---

## 一、AI Indicator Strategy（AI 指标策略）

**定位**：利用机器学习模型预测价格走势，辅助合约交易决策。目前主要围绕 **DOGEUSDT** 交易对进行数据采集、特征工程和模型训练。

### 当前开发进度：~10%

### 已实现功能

| 模块 | 说明 | 状态 |
|------|------|------|
| K 线数据采集 | 读取币安 1 分钟 K 线 CSV（2026年1~3月 DOGEUSDT） | ✅ 已完成 |
| 特征工程 | ~16 个技术指标特征（成交量、流动性、动量、强弱信号等） | ✅ 已完成 |
| 标签生成 | 三分类标签（未来 15 根 K 线涨/跌/横盘） | ✅ 已完成 |
| LightGBM 训练 | 800 棵树，滚动窗口 80/20 分割，已产出模型 `model_flow_v2.pkl` | ✅ 已完成 |
| 回测引擎 | 信号生成 → 过滤器（成交量异常+Z-score）→ 持仓 5 根 K 线 → 计算夏普/回撤 | ✅ 已完成 |
| WebSocket 实时采集 | 接入币安 `fstream`，实时采集 `aggTrade` + `depth5`，生成 Tick 级信号 | ✅ 已完成 |
| Tick 回放回测 | 对采集的 Tick 信号进行回放回测（持仓 10 秒） | ✅ 已完成 |

### 特征列表（模型训练使用）

`taker_buy_ratio`, `imbalance`, `buy_pressure`, `vol_spike`, `flow_momentum`, `imbalance_5`, `imbalance_10`, `imbalance_20`, `taker_ratio_5`, `taker_ratio_10`, `imbalance_diff`, `imbalance_acc`, `strong_buy`, `strong_sell`, `vol_zscore`, `price_momentum`

### 待实现功能

- [ ] 模型实时推理管线（加载 `.pkl` 模型进行实时预测）
- [ ] 币安 REST API 下单接口对接
- [ ] 风控系统（止盈止损、仓位管理、资金管理）
- [ ] 中长线策略框架
- [ ] 配置外部化（`.env` / `.yaml`）
- [ ] 现货 AI 策略

---

## 二、Grid Strategy — 现货网格策略（Grid Trading Spot）

**定位**：功能完整的现货网格交易系统，支持前端可视化控制参数、后端自动下单执行。

### 开发状态：✅ 已完成

### 技术栈

| 层级 | 技术 |
|------|------|
| 前端框架 | Vue 3 (Composition API + `<script setup>`) + TypeScript |
| UI 组件库 | Element Plus |
| 构建工具 | Vite |
| HTTP 客户端 | Axios |
| 后端框架 | FastAPI (Python) |
| ORM | Tortoise ORM（主）+ SQLAlchemy（遗留） |
| 数据库 | MySQL |
| 交易所 | Binance 现货 |

### 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│  浏览器 — Vue 3 前端 (Vite dev server :5173)                  │
│  ├─ 策略管理页面（新建/编辑/启动/暂停/删除策略）               │
│  ├─ 订单管理页面（筛选/分页/详情查看）                       │
│  └─ Axios HTTP 调用                                          │
└──────────────────────────────────┬──────────────────────────┘
                                   │ REST API
                                   ▼
┌─────────────────────────────────────────────────────────────┐
│  FastAPI 后端 (Uvicorn :8000)                                │
│  ├─ /strategy/*     策略 CRUD 接口                           │
│  ├─ /trades/*       订单/买入/卖出 CRUD 接口                 │
│  └─ Tortoise ORM ←→ MySQL (grid_trading)                    │
└──────────────────────────────────┬──────────────────────────┘
                                   │ 内部 HTTP 调用
                                   ▼
┌─────────────────────────────────────────────────────────────┐
│  交易引擎 (独立进程 — trader/main.py)                         │
│  ├─ Manager: 每 60s 同步策略列表，管理 GridExecutor 实例      │
│  └─ GridExecutor: 每 2s 轮询订单状态                         │
│       ├─ 初始化网格：从当前价向下挂多笔限价买单               │
│       ├─ 订单轮询：检查成交/取消状态                          │
│       └─ 成交补单：买单成交→挂卖单，卖单成交→挂买单           │
│             │                                                 │
│             └─ SpotClient → Binance Spot API                 │
│                    (https://api.binance.com)                  │
└─────────────────────────────────────────────────────────────┘
```

### API 接口一览

| 路由 | 方法 | 功能 |
|------|------|------|
| `/strategy/strategies` | GET | 获取所有策略 |
| `/strategy/strategies` | POST | 创建策略 |
| `/strategy/strategies/{id}/update` | POST | 更新策略 |
| `/strategy/strategies/{id}/delete` | POST | 删除策略 |
| `/trades/create_order` | POST | 创建委托订单 |
| `/trades/update_order` | POST | 更新订单状态（成交回调） |
| `/trades/orders` | GET | 查询订单列表（分页+筛选） |
| `/trades/orders/{order_id}` | GET | 查询单个订单 |
| `/trades/buy_records` | GET | 查询买入记录 |

### 网格策略核心逻辑

1. **初始化网格**：从 `init_price` 向下，以 `grid_spacing` 为间距，挂 `grid_count` 层限价买单
2. **状态恢复**：若数据库中有未卖出的买入记录，自动补挂卖单
3. **订单轮询**：每 2 秒检查活跃订单状态（通过交易所 API）
4. **成交补单**：买单成交 → 以买入价+间距挂卖单；卖单成交 → 以卖出价-间距挂买单（核心循环）
5. **利润核算**：每笔卖单关联对应的买单，计算买入成本、卖出收入、扣除双边手续费，记录已实现利润

### 前端功能

- **策略管理**：新建/编辑策略（交易对、网格间距、层数、总投资额、价格上下限等）、启动/暂停/删除
- **订单管理**：多条件筛选（策略ID、交易对、状态、方向、网格层数）、分页、详情弹窗

---

## 三、Grid Strategy — 合约网格策略（Grid Trading Futures）

### 开发状态：❌ 未开始

仅包含空的占位目录，需基于现货架构进行扩展，主要差异点：

- [ ] 合约 API 接入（`f-api.binance.com`，双向持仓/逐仓/全仓模式）
- [ ] 杠杆 / 保证金管理
- [ ] 资金费率处理
- [ ] 强平价格监控
- [ ] 合约专用的网格参数模型 & Schema

---

## 配置说明

> **注意**：当前项目中 API 密钥和数据库密码均为硬编码，存在安全风险，建议后续迁移至环境变量。

| 配置项 | 位置 | 当前值 |
|--------|------|--------|
| 数据库连接 | `grid_trading/app/core/config.py` | `mysql://root:123456@127.0.0.1:3306/grid_trading` |
| Binance API Key | `grid_trading/trader/main.py` | 硬编码 |
| 代理地址 | `trader/main.py` / `collector.py` | `http://127.0.0.1:7897` |

---

## 环境要求

- **Python** >= 3.10
- **Node.js** >= 18（前端构建）
- **MySQL** 8.0+（后端数据库）

### 安装 & 启动

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 启动后端 API（现货网格）
cd grid_strategy/spot/grid_trading
python run.py

# 启动交易引擎（独立终端）
python trader/main.py

# 启动前端（现货网格）
cd grid_strategy/spot/grid_frontend
npm install
npm run dev
```

---

## 路线图

- [x] 现货网格策略前后端（已完成）
- [ ] AI 指标策略数据管线 & 模型训练（进行中）
- [ ] AI 模型实时推理 & 实盘下单
- [ ] 合约网格策略
- [ ] 风控 & 资金管理系统
- [ ] 配置外部化（`.env`）
- [ ] 多交易对支持
- [ ] 回测可视化报告

