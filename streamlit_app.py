import streamlit as st
import pandas as pd
from pathlib import Path
import os
import sys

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
    Config
)

# Set Page Config
st.set_page_config(
    page_title="Binance Futures Trading Bot",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #F0B90B 0%, #F8D347 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        color: #848E9C;
        font-size: 1.0rem;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background-color: #1E2329;
        border-radius: 8px;
        padding: 16px;
        border-left: 4px solid #F0B90B;
    }
    .stButton>button {
        border-radius: 6px;
        font-weight: 600;
    }
    .buy-btn button {
        background-color: #0ECB81 !important;
        color: white !important;
        border: none !important;
    }
    .sell-btn button {
        background-color: #F6465D !important;
        color: white !important;
        border: none !important;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-header">⚡ Binance Futures Trading Bot Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Automated USDT-M Futures Order Management, Risk Controls & Real-Time Logs</div>', unsafe_allow_html=True)

# Sidebar - Settings & Credentials
with st.sidebar:
    st.header("⚙️ Configuration")
    use_testnet = st.checkbox("Use Testnet", value=Config.USE_TESTNET)
    api_key = st.text_input("Binance API Key", value=Config.BINANCE_API_KEY, type="password")
    api_secret = st.text_input("Binance API Secret", value=Config.BINANCE_API_SECRET, type="password")
    
    st.divider()
    symbol_input = st.text_input("Trading Pair Symbol", value="BTCUSDT").upper()
    leverage_input = st.slider("Leverage Multiplier", min_value=1, max_value=125, value=5)
    
    st.caption("🔒 Secrets are loaded from .env or entered above.")

# Initialize Client and Service
client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret, use_testnet=use_testnet)
order_service = OrderService(client=client)

# Top Bar Metrics
col_m1, col_m2, col_m3, col_m4 = st.columns(4)

with col_m1:
    try:
        current_price = client.get_ticker_price(symbol_input)
        st.metric(f"Mark Price ({symbol_input})", f"${current_price:,.2f}")
    except Exception as e:
        st.metric(f"Mark Price ({symbol_input})", "Unavailable", delta_color="off")

with col_m2:
    try:
        balances = client.get_account_balance()
        usdt_bal = next((b for b in balances if b.get("asset") == "USDT"), {})
        total_bal = float(usdt_bal.get("balance", 0.0))
        st.metric("Futures USDT Balance", f"${total_bal:,.2f}")
    except Exception:
        st.metric("Futures USDT Balance", "$0.00 (API key required)")

with col_m3:
    st.metric("Network Mode", "Testnet" if use_testnet else "Mainnet")

with col_m4:
    st.metric("Active Leverage", f"{leverage_input}x")

st.divider()

# Core Tabs: Order Placement, Active Orders, Logs
tab_order, tab_active, tab_logs = st.tabs(["📝 Place Order", "📋 Active Orders", "📜 System Logs"])

with tab_order:
    st.subheader("Order Entry")
    order_type_sel = st.radio("Order Type", ["MARKET", "LIMIT", "STOP"], horizontal=True)

    c1, c2 = st.columns(2)
    with c1:
        side_sel = st.selectbox("Side", ["BUY", "SELL"])
        quantity_input = st.number_input("Quantity", min_value=0.001, value=0.01, step=0.001, format="%.3f")

    with c2:
        if order_type_sel in ["LIMIT", "STOP"]:
            price_input = st.number_input("Limit Price (USDT)", min_value=0.01, value=current_price if 'current_price' in locals() else 50000.0, step=10.0)
        else:
            price_input = None

        if order_type_sel == "STOP":
            stop_price_input = st.number_input("Stop Trigger Price (USDT)", min_value=0.01, value=current_price if 'current_price' in locals() else 49000.0, step=10.0)
        else:
            stop_price_input = None

    tif_sel = "GTC"
    if order_type_sel == "LIMIT":
        tif_sel = st.selectbox("Time In Force", ["GTC", "IOC", "FOK", "GTX"])

    st.write("")
    btn_col1, btn_col2 = st.columns([1, 4])
    with btn_col1:
        submit_btn = st.button("🚀 Submit Order", type="primary", use_container_width=True)

    if submit_btn:
        try:
            req = OrderRequest(
                symbol=symbol_input,
                side=OrderSide(side_sel),
                order_type=OrderType(order_type_sel),
                quantity=quantity_input,
                price=price_input,
                stop_price=stop_price_input,
                leverage=leverage_input,
                time_in_force=TimeInForce(tif_sel) if order_type_sel == "LIMIT" else TimeInForce.GTC
            )
            response = order_service.place_order(req)
            st.success(f"✅ Order Placed Successfully! Order ID: **{response.order_id}** | Status: **{response.status}**")
            st.json(response.raw_response)
        except ValidationError as e:
            st.error(f"❌ Input Validation Error: {e.message}")
        except BinanceAPIError as e:
            st.error(f"❌ Binance API Error [{e.code}]: {e.message}")
        except Exception as e:
            st.error(f"💥 Execution Error: {str(e)}")

with tab_active:
    st.subheader(f"Open Orders for {symbol_input}")
    if st.button("🔄 Refresh Open Orders"):
        st.rerun()

    try:
        open_orders = order_service.get_open_orders(symbol_input)
        if open_orders:
            df_orders = pd.DataFrame(open_orders)
            st.dataframe(df_orders[["orderId", "symbol", "side", "type", "price", "origQty", "status"]], use_container_width=True)
            
            c_cancel1, c_cancel2 = st.columns([2, 1])
            with c_cancel1:
                cancel_id = st.number_input("Order ID to Cancel", min_value=1, step=1)
            with c_cancel2:
                if st.button("Cancel Selected Order", type="secondary"):
                    res = order_service.cancel_order(symbol_input, int(cancel_id))
                    st.success(f"Cancelled order {cancel_id}")
                    st.rerun()
        else:
            st.info(f"No open orders found for {symbol_input}.")
    except Exception as e:
        st.warning(f"Could not fetch open orders: {str(e)}")

with tab_logs:
    st.subheader("Real-Time Application Logs")
    log_type = st.selectbox("Select Log File", ["bot.log", "market_order.log", "limit_order.log"])
    
    log_file_map = {
        "bot.log": BASE_DIR / "logs" / "bot.log",
        "market_order.log": BASE_DIR / "logs" / "market_order.log",
        "limit_order.log": BASE_DIR / "logs" / "limit_order.log",
    }
    
    log_path = log_file_map[log_type]
    if log_path.exists():
        content = log_path.read_text(encoding="utf-8")
        st.code(content if content else "Log file is empty.", language="text")
    else:
        st.info(f"Log file '{log_type}' does not exist yet.")
