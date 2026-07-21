# Binance Futures Algorithmic Trading Terminal ⚡

An institutional-grade, production-ready Python Binance USDT-M Futures trading bot framework featuring a professional Rich Terminal CLI, 22-point validation pipeline, structured log streams, and pre-trade risk controls.

---

## 📁 Project Structure

```
Trading Bot/
│
├── bot/
│   ├── __init__.py           # Package exports & clean imports
│   ├── client.py             # Binance Futures REST API client wrapper (HMAC-SHA256)
│   ├── orders.py             # High-level OrderService (Market, Limit, Stop orders)
│   ├── validators.py         # 22-point validation pipeline (step size, tick size, min/max qty, balance)
│   ├── exceptions.py         # Custom exception hierarchy
│   ├── config.py             # Environment configuration & masked secret security
│   ├── logging_config.py     # Log streams (bot.log, market_order.log, limit_order.log)
│   ├── utils.py              # Math step/tick rounding & JSON helpers
│   └── models.py             # Dataclasses & Enums (OrderRequest, OrderResponse)
│
├── logs/
│   ├── market_order.log      # Execution logs dedicated to Market orders
│   ├── limit_order.log       # Execution logs dedicated to Limit orders
│   └── bot.log               # General bot operation and error logs
│
├── cli.py                    # Professional Rich Terminal Interface (Interactive & Non-Interactive)
├── .env                      # Local environment configuration
├── .env.example              # Environment variables template
├── environment.yml           # Conda environment specification
├── requirements.txt          # Project dependencies
├── README.md                 # Complete documentation
└── screenshots/
       ├── market.png         # Visual diagram of Market order execution
       └── limit.png          # Visual diagram of Limit order execution
```

---

## 🚀 Quick Start & Installation

### 1. Environment Setup

```bash
conda env create -f environment.yml
conda activate trading_bot
```

### 2. API Credentials Configuration

Copy `.env.example` to `.env` and fill in your Binance API credentials:
```bash
cp .env.example .env
```
Edit `.env`:
```env
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
USE_TESTNET=true
DEFAULT_SYMBOL=BTCUSDT
DEFAULT_LEVERAGE=5
```

---

## 💻 Professional CLI Usage (`cli.py`)

### 🕹️ 1. Interactive Terminal Menu Mode
Launch the interactive terminal menu by running `cli.py` without arguments:
```bash
python cli.py
```
Or explicitly:
```bash
python cli.py interactive
```

Menu Options:
1. 📈 **Fetch Mark Price** (`ticker`)
2. 💰 **View Futures Account Balances** (`balance`)
3. 🚀 **Place Market Order** (`market`)
4. 🎯 **Place Limit Order** (`limit`)
5. 📋 **View Active Open Orders** (`open-orders`)
6. ❌ **Cancel Open Order** (`cancel`)
7. 🔍 **Inspect Exchange Trading Rules** (`rules`)
8. 📜 **View System Logs** (`logs`)
9. 🚪 **Exit Terminal**

---

### ⚡ 2. Non-Interactive Command Line Mode

Check mark price:
```bash
python cli.py ticker --symbol BTCUSDT
```

Fetch futures account balance:
```bash
python cli.py balance
```

Inspect symbol exchange rules (minQty, stepSize, tickSize, minNotional):
```bash
python cli.py rules --symbol BTCUSDT
```

Place a **Market Order**:
```bash
python cli.py market --symbol BTCUSDT --side BUY --quantity 0.01 --leverage 5
```

Place a **Limit Order**:
```bash
python cli.py limit --symbol BTCUSDT --side BUY --quantity 0.01 --price 55000 --leverage 5 --tif GTC
```

View **Open Orders**:
```bash
python cli.py open-orders --symbol BTCUSDT
```

Cancel an **Order**:
```bash
python cli.py cancel --symbol BTCUSDT --order-id 12345678
```

---

## 🛡️ 22-Point Validation Pipeline

1. **Startup & Security Check**: Pre-flight validation of API credentials with masked secrets (`BkIg*************`).
2. **CLI Argument Check**: Friendly missing required argument error output.
3. **Symbol Validation**: Uppercase alphanumeric format check & exchange pair existence check (`Unknown trading pair.`).
4. **Side & Type Validation**: Allowed values `BUY`/`SELL`, `MARKET`/`LIMIT`.
5. **Quantity & Price Validation**: Positive numeric check.
6. **Quantity Precision (`stepSize`)**: Checked against exchange rules via `Decimal` arithmetic (`Quantity precision exceeds exchange rules.`).
7. **Price Precision (`tickSize`)**: Checked against exchange rules (`Price precision invalid. Tick size = 0.10`).
8. **Min/Max Quantity Bounds**: Validates quantity against exchange bounds (`Quantity below minimum.` / `Quantity exceeds exchange limit.`).
9. **Pre-Trade Balance Check**: Calculates order margin requirements and checks available USDT balance (`Insufficient balance.`).
10. **Exception Handling**: Clean Rich panels displayed without raw tracebacks.
