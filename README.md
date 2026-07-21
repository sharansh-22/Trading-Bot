# Binance Futures Trading Bot ⚡

A modular, production-ready Python Binance USDT-M Futures trading bot framework featuring order placement (Market, Limit, Stop), strict parameter validation, structured logging, a command-line interface (CLI), and a modern Streamlit web dashboard UI.

---

## 📁 Project Structure

```
Trading Bot/
│
├── bot/
│   ├── __init__.py           # Package initialization & exports
│   ├── client.py             # Binance Futures REST API client wrapper (HMAC-SHA256)
│   ├── orders.py             # High-level order service (Market/Limit/Stop orders)
│   ├── validators.py         # Symbol, quantity, price & leverage validation
│   ├── exceptions.py         # Custom exception hierarchy
│   ├── config.py             # Configuration & environment variable manager
│   ├── logging_config.py     # Logging setup (routes to bot.log, market_order.log, limit_order.log)
│   ├── utils.py              # Math precision & helper utilities
│   └── models.py             # Dataclasses & Enums (OrderRequest, OrderResponse)
│
├── logs/
│   ├── market_order.log      # Execution logs dedicated to Market orders
│   ├── limit_order.log       # Execution logs dedicated to Limit orders
│   └── bot.log               # General bot operation and error logs
│
├── streamlit_app.py          # Streamlit Web Dashboard UI
├── cli.py                    # Command Line Interface (argparse CLI)
├── .env                      # Local environment configuration
├── .env.example              # Environment variables template
├── environment.yml           # Conda environment specification
├── requirements.txt          # Project dependencies
├── README.md                 # Complete documentation
└── screenshots/
       ├── market.png         # Screenshot / diagram of Market order execution
       └── limit.png          # Screenshot / diagram of Limit order execution
```

---

## 🚀 Quick Start

### 1. Installation & Environment Setup

#### Option A: Using Conda (Recommended)
```bash
conda env create -f environment.yml
conda activate trading_bot
```

#### Option B: Using Pip
```bash
pip install -r requirements.txt
```

### 2. Configuration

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

## 💻 CLI Usage (`cli.py`)

Check current mark price:
```bash
python cli.py ticker --symbol BTCUSDT
```

Fetch futures account balance:
```bash
python cli.py balance
```

Place a **Market Order**:
```bash
python cli.py market --symbol BTCUSDT --side BUY --quantity 0.01 --leverage 10
```

Place a **Limit Order**:
```bash
python cli.py limit --symbol BTCUSDT --side BUY --quantity 0.01 --price 55000 --leverage 5 --tif GTC
```

Place a **Stop Order**:
```bash
python cli.py stop --symbol BTCUSDT --side SELL --quantity 0.01 --stop-price 50000 --leverage 5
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

## 🌐 Streamlit Dashboard UI (`streamlit_app.py`)

Run the Streamlit interactive web dashboard:
```bash
streamlit run streamlit_app.py
```

Features:
- Real-time mark price ticker and account balance metrics.
- Interactive tabbed interface to place Market, Limit, and Stop orders.
- Open orders management with one-click cancellation.
- Built-in log viewer tab to inspect `bot.log`, `market_order.log`, and `limit_order.log` in real time.

---

## 📜 Logging Architecture

All order placement events are logged with precise timestamps and formatted for easy monitoring:
- **`logs/bot.log`**: General system startup, connectivity checks, errors.
- **`logs/market_order.log`**: Dedicated logs for every Market order request & response.
- **`logs/limit_order.log`**: Dedicated logs for every Limit order request & response.

---

## 📸 Screenshots

| Market Order Flow | Limit Order Flow |
|---|---|
| ![Market Order](screenshots/market.png) | ![Limit Order](screenshots/limit.png) |
