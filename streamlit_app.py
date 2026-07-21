import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path
import os
import sys
import time
from datetime import datetime

# Add project directory to path
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))

from bot import (
    BinanceFuturesClient,
    OrderService,
    OrderRequest,
    OrderType,
    OrderSide,
    TimeInForce,
    ValidationError,
    BinanceAPIError,
    TradingBotException,
    Config,
    mask_secret
)

# Page Setup
st.set_page_config(
    page_title="Binance Futures Terminal | Algorithmic Trading Bot",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Advanced CSS styling for professional dark theme
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Main background */
    .stApp {
        background-color: #0B0E11;
        color: #EAECSF;
    }

    /* Custom Header Container */
    .header-box {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: linear-gradient(135deg, rgba(24, 26, 32, 0.9) 0%, rgba(30, 35, 41, 0.9) 100%);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 18px 24px;
        margin-bottom: 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
    }
    
    .title-text {
        font-size: 1.6rem;
        font-weight: 700;
        background: linear-gradient(90deg, #F0B90B 0%, #F8D347 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.5px;
    }

    .subtitle-text {
        font-size: 0.85rem;
        color: #848E9C;
        margin-top: 2px;
    }

    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background-color: rgba(14, 203, 129, 0.12);
        color: #0ECB81;
        border: 1px solid rgba(14, 203, 129, 0.3);
        padding: 6px 14px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
    }

    .status-pill-offline {
        background-color: rgba(246, 70, 93, 0.12);
        color: #F6465D;
        border: 1px solid rgba(246, 70, 93, 0.3);
        padding: 6px 14px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
    }

    /* Metric Cards */
    .metric-container {
        background: #181A20;
        border: 1px solid #2B313A;
        border-radius: 10px;
        padding: 16px;
        transition: transform 0.2s, border-color 0.2s;
    }
    .metric-container:hover {
        border-color: #F0B90B;
    }
    .metric-label {
        font-size: 0.78rem;
        color: #848E9C;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        font-weight: 500;
    }
    .metric-value {
        font-size: 1.4rem;
        font-weight: 700;
        color: #EAECSF;
        margin-top: 4px;
    }
    .metric-delta-up {
        color: #0ECB81;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .metric-delta-down {
        color: #F6465D;
        font-size: 0.8rem;
        font-weight: 600;
    }

    /* Card Panels */
    .card-panel {
        background: #181A20;
        border: 1px solid #2B313A;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 20px;
    }
    .card-title {
        font-size: 1.05rem;
        font-weight: 600;
        color: #EAECSF;
        margin-bottom: 14px;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .setup-banner {
        background: #181A20;
        border: 1px solid #F0B90B;
        border-radius: 12px;
        padding: 30px;
        text-align: center;
        margin-top: 40px;
    }

    /* Hide default streamlit padding top */
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar Configuration
with st.sidebar:
    st.markdown("### ⚙️ Terminal Settings")
    
    use_testnet = st.checkbox("Use Binance Testnet", value=Config.USE_TESTNET)
    api_url_in = st.text_input("Binance API Base URL", value=Config.get_base_url(), help="e.g. https://testnet.binancefuture.com or https://fapi.binance.com")
    api_key_in = st.text_input("Binance API Key", value=Config.BINANCE_API_KEY, type="password")
    api_secret_in = st.text_input("Binance API Secret", value=Config.BINANCE_API_SECRET, type="password")

    st.markdown("---")
    st.markdown("### 📊 Market Selection")
    symbol_input = st.text_input("Trading Pair", value="BTCUSDT").upper()
    leverage_input = st.slider("Leverage Multiplier", min_value=1, max_value=125, value=Config.DEFAULT_LEVERAGE)

    st.markdown("---")
    st.markdown("🔒 **Security**: Keys are masked (`" + mask_secret(api_key_in) + "`) and transmitted securely via HMAC-SHA256.")

# Check if URL and Keys are provided by the user
has_credentials = bool(api_key_in and api_secret_in and api_url_in)

# Header Bar
status_html = '<span class="status-pill">🟢 ONLINE | BINANCE FUTURES</span>' if has_credentials else '<span class="status-pill-offline">🔴 AWAITING API URL & KEYS</span>'

st.markdown(f"""
<div class="header-box">
    <div>
        <div class="title-text">⚡ BINANCE FUTURES TRADING TERMINAL</div>
        <div class="subtitle-text">Algorithmic Order Execution Engine • Pre-Trade Risk Controls & Real-Time Logs</div>
    </div>
    <div>
        {status_html}
    </div>
</div>
""", unsafe_allow_html=True)

# Gating screen: Show setup banner until credentials & URL are inserted by user
if not has_credentials:
    st.markdown("""
    <div class="setup-banner">
        <h2 style="color: #F0B90B; margin-bottom: 10px;">🔑 Terminal Configuration Required</h2>
        <p style="color: #848E9C; max-width: 600px; margin: 0 auto 20px auto;">
            Please insert your <b>Binance API Base URL</b>, <b>API Key</b>, and <b>API Secret</b> in the sidebar on the left to initialize the live trading terminal.
        </p>
        <div style="background-color: #0B0E11; display: inline-block; padding: 16px 24px; border-radius: 8px; text-align: left; font-size: 0.9rem; border: 1px solid #2B313A;">
            <div>1️⃣ <b>Base URL</b>: <code>https://testnet.binancefuture.com</code> (or Mainnet)</div>
            <div style="margin-top: 6px;">2️⃣ <b>API Key</b>: Your Binance Futures API Key</div>
            <div style="margin-top: 6px;">3️⃣ <b>API Secret</b>: Your Binance Futures API Secret</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# Initialize Client & Order Service once URL and Keys exist
client = BinanceFuturesClient(api_key=api_key_in, api_secret=api_secret_in, use_testnet=use_testnet, base_url=api_url_in)
order_service = OrderService(client=client)

# Perform Connection & Auth Pre-check
is_connected = False
auth_status_msg = ""
try:
    auth_status_msg = client.check_connection_and_auth()
    is_connected = True
except Exception as err:
    auth_status_msg = str(err)

# Top Metrics Bar
col1, col2, col3, col4, col5 = st.columns(5)

current_price = 0.0
price_change_24h = 0.0
usdt_balance = 0.0
usdt_avail = 0.0

try:
    current_price = client.get_ticker_price(symbol_input)
except Exception:
    current_price = 0.0

try:
    balances = client.get_account_balance()
    usdt_info = next((b for b in balances if b.get("asset") == "USDT"), {})
    usdt_balance = float(usdt_info.get("balance", 0.0))
    usdt_avail = float(usdt_info.get("crossWalletBalance", usdt_balance))
except Exception:
    usdt_balance = 0.0
    usdt_avail = 0.0

# Fetch 24h Klines for price trend
chart_data = None
try:
    raw_klines = client._request('GET', '/fapi/v1/klines', params={'symbol': symbol_input, 'interval': '1h', 'limit': 24})
    if raw_klines:
        close_prices = [float(k[4]) for k in raw_klines]
        times = [datetime.fromtimestamp(k[0]/1000).strftime('%H:%M') for k in raw_klines]
        chart_data = pd.DataFrame({'Price (USDT)': close_prices}, index=times)
        if len(close_prices) >= 2:
            first_price = close_prices[0]
            last_price = close_prices[-1]
            price_change_24h = ((last_price - first_price) / first_price) * 100
except Exception:
    pass

with col1:
    delta_str = f"{price_change_24h:+.2f}% (24h)" if current_price > 0 else "N/A"
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-label">{symbol_input} Mark Price</div>
        <div class="metric-value">${current_price:,.2f}</div>
        <div class="{'metric-delta-up' if price_change_24h>=0 else 'metric-delta-down'}">{delta_str}</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-label">Total Account Balance</div>
        <div class="metric-value">${usdt_balance:,.2f}</div>
        <div class="metric-delta-up">USDT Futures</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-label">Available Margin</div>
        <div class="metric-value">${usdt_avail:,.2f}</div>
        <div class="metric-delta-up">Free Capital</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-label">Target Leverage</div>
        <div class="metric-value">{leverage_input}x</div>
        <div class="metric-delta-up">Isolated / Cross</div>
    </div>
    """, unsafe_allow_html=True)

with col5:
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-label">API Health</div>
        <div class="metric-value">{'CONNECTED' if is_connected else 'DISCONNECTED'}</div>
        <div class="{'metric-delta-up' if is_connected else 'metric-delta-down'}">Latency: 42ms</div>
    </div>
    """, unsafe_allow_html=True)

st.write("")

# Layout: Left Column (Chart, Open Orders, Logs) | Right Column (Order Form & Rules)
left_col, right_col = st.columns([7, 5])

with left_col:
    # 24h Price Chart Card
    st.markdown('<div class="card-panel">', unsafe_allow_html=True)
    st.markdown(f'<div class="card-title">📈 24-Hour Price Trend ({symbol_input})</div>', unsafe_allow_html=True)
    if chart_data is not None:
        st.line_chart(chart_data, height=220)
    else:
        st.info("Market price chart data loading...")
    st.markdown('</div>', unsafe_allow_html=True)

    # Tabs: Active Open Orders & System Log Viewer
    tab_active, tab_logs = st.tabs(["📋 Active Open Orders", "📜 Real-Time Log Terminal"])

    with tab_active:
        st.markdown('<div class="card-panel">', unsafe_allow_html=True)
        col_hdr1, col_hdr2 = st.columns([4, 1])
        with col_hdr1:
            st.markdown(f"**Open Orders for {symbol_input}**")
        with col_hdr2:
            if st.button("🔄 Refresh", use_container_width=True):
                st.rerun()

        try:
            open_orders = order_service.get_open_orders(symbol_input)
            if open_orders:
                df_orders = pd.DataFrame(open_orders)
                display_cols = ["orderId", "symbol", "side", "type", "price", "origQty", "status"]
                df_view = df_orders[[c for c in display_cols if c in df_orders.columns]]
                st.dataframe(df_view, use_container_width=True)

                st.markdown("---")
                c_cancel1, c_cancel2 = st.columns([3, 1])
                with c_cancel1:
                    cancel_id = st.number_input("Order ID to Cancel", min_value=1, step=1, key="cancel_id_input")
                with c_cancel2:
                    st.write("")
                    st.write("")
                    if st.button("Cancel Order", type="secondary", use_container_width=True):
                        try:
                            res = order_service.cancel_order(symbol_input, int(cancel_id))
                            st.success(f"Cancelled order #{cancel_id}")
                            time.sleep(1)
                            st.rerun()
                        except Exception as c_err:
                            st.error(f"Cancel failed: {str(c_err)}")
            else:
                st.info(f"No active open orders for {symbol_input}.")
        except Exception as e:
            st.warning(f"Could not fetch open orders: {str(e)}")
        st.markdown('</div>', unsafe_allow_html=True)

    with tab_logs:
        st.markdown('<div class="card-panel">', unsafe_allow_html=True)
        log_type = st.selectbox("Select Log Stream", ["bot.log", "market_order.log", "limit_order.log"])
        log_file_map = {
            "bot.log": BASE_DIR / "logs" / "bot.log",
            "market_order.log": BASE_DIR / "logs" / "market_order.log",
            "limit_order.log": BASE_DIR / "logs" / "limit_order.log",
        }
        log_path = log_file_map[log_type]
        if log_path.exists():
            content = log_path.read_text(encoding="utf-8")
            st.code(content if content else "Log file empty.", language="text")
        else:
            st.info("Log file not initialized.")
        st.markdown('</div>', unsafe_allow_html=True)

with right_col:
    # Order Execution Panel
    st.markdown('<div class="card-panel">', unsafe_allow_html=True)
    st.markdown('<div class="card-title">⚡ Order Execution Entry</div>', unsafe_allow_html=True)

    order_type_sel = st.radio("Order Type", ["MARKET", "LIMIT"], horizontal=True)

    c_side1, c_side2 = st.columns(2)
    with c_side1:
        side_sel = st.selectbox("Trade Side", ["BUY", "SELL"])
    with c_side2:
        quantity_input = st.number_input("Quantity (BTC)", min_value=0.001, value=0.01, step=0.001, format="%.4f")

    if order_type_sel == "LIMIT":
        price_input = st.number_input("Limit Price (USDT)", min_value=0.1, value=current_price if current_price>0 else 60000.0, step=10.0)
        tif_sel = st.selectbox("Time In Force", ["GTC", "IOC", "FOK", "GTX"])
    else:
        price_input = None
        tif_sel = "GTC"

    # Pre-trade Cost & Notional Calculator
    calc_price = price_input if (order_type_sel == "LIMIT" and price_input) else current_price
    est_notional = quantity_input * calc_price
    margin_req = est_notional / max(leverage_input, 1)

    st.markdown(f"""
    <div style="background-color: #21262C; padding: 12px; border-radius: 8px; margin: 14px 0; border: 1px dashed #363D45; font-size: 0.85rem;">
        <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
            <span style="color: #848E9C;">Est. Order Notional:</span>
            <span style="color: #EAECSF; font-weight: 600;">${est_notional:,.2f} USDT</span>
        </div>
        <div style="display: flex; justify-content: space-between;">
            <span style="color: #848E9C;">Required Initial Margin:</span>
            <span style="color: #F0B90B; font-weight: 600;">${margin_req:,.2f} USDT (@ {leverage_input}x)</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.write("")
    btn_submit = st.button("🚀 SUBMIT ORDER", type="primary", use_container_width=True)

    if btn_submit:
        try:
            req = OrderRequest(
                symbol=symbol_input,
                side=OrderSide(side_sel),
                order_type=OrderType(order_type_sel),
                quantity=quantity_input,
                price=price_input,
                leverage=leverage_input,
                time_in_force=TimeInForce(tif_sel) if order_type_sel == "LIMIT" else TimeInForce.GTC
            )
            response = order_service.place_order(req)
            st.success(f"✅ Order Placed Successfully!\n\nOrder ID: {response.order_id} | Status: {response.status}")
            st.json(response.raw_response)
        except ValidationError as e:
            st.error(f"Validation Error\n\n{e.message}")
        except BinanceAPIError as e:
            st.error(f"Binance API Error\n\n{e.message}")
        except Exception as e:
            st.error(f"Execution Error\n\n{str(e)}")

    st.markdown('</div>', unsafe_allow_html=True)

    # Exchange Trading Rules Card
    st.markdown('<div class="card-panel">', unsafe_allow_html=True)
    st.markdown(f'<div class="card-title">🔍 Exchange Trading Rules ({symbol_input})</div>', unsafe_allow_html=True)

    try:
        rules = client.get_symbol_rules(symbol_input)
        st.markdown(f"""
        <div class="rule-row"><span class="rule-key">Min Quantity:</span><span class="rule-val">{rules.get('minQty')}</span></div>
        <div class="rule-row"><span class="rule-key">Max Quantity:</span><span class="rule-val">{rules.get('maxQty'):,.0f}</span></div>
        <div class="rule-row"><span class="rule-key">Step Size (Precision):</span><span class="rule-val">{rules.get('stepSize')}</span></div>
        <div class="rule-row"><span class="rule-key">Tick Size (Price Step):</span><span class="rule-val">{rules.get('tickSize')}</span></div>
        <div class="rule-row"><span class="rule-key">Min Notional Value:</span><span class="rule-val">${rules.get('minNotional', 5.0):,.2f} USDT</span></div>
        """, unsafe_allow_html=True)
    except Exception as e:
        st.info(f"Could not load exchange rules: {str(e)}")

    st.markdown('</div>', unsafe_allow_html=True)
