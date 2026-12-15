import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timezone

st.set_page_config(page_title="Atlas Paper Trading", page_icon="📈", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
[data-testid="stMetric"] {background: #111827; border: 1px solid #263244; padding: 14px; border-radius: 12px;}
</style>
""", unsafe_allow_html=True)

st.title("ATLAS | Forex & Crypto Paper Trading")
st.caption("DEMO ENVIRONMENT · Simulated orders only · Not connected to a broker")
st.warning("This starter app uses public Yahoo Finance market data where available. Quotes can be delayed, missing, or unavailable. All trades are virtual; no real orders or deposits are possible.")

ASSETS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "JPY=X",
    "BTC/USD": "BTC-USD",
    "ETH/USD": "ETH-USD",
    "SOL/USD": "SOL-USD",
}

if "cash" not in st.session_state:
    st.session_state.cash = 10000.0
if "positions" not in st.session_state:
    st.session_state.positions = {}
if "trades" not in st.session_state:
    st.session_state.trades = []
if "last_signal" not in st.session_state:
    st.session_state.last_signal = {}

def get_history(symbol, period="3mo", interval="1d"):
    try:
        data = yf.download(symbol, period=period, interval=interval, auto_adjust=True, progress=False)
        if data is None or data.empty:
            return pd.DataFrame()
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)
        data = data.rename(columns=str.title)
        if "Close" not in data.columns:
            return pd.DataFrame()
        return data.dropna(subset=["Close"])
    except Exception:
        return pd.DataFrame()

def add_indicators(df):
    out = df.copy()
    close = out["Close"].astype(float)
    out["EMA20"] = close.ewm(span=20, adjust=False).mean()
    out["EMA50"] = close.ewm(span=50, adjust=False).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = -delta.clip(upper=0).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    out["RSI14"] = 100 - (100 / (1 + rs))
    return out

def signal_for(df):
    if len(df) < 55:
        return "WAIT", "Not enough history for the selected indicators."
    last = df.iloc[-1]
    rsi = last["RSI14"]
    if pd.isna(rsi):
        return "WAIT", "Indicators are still warming up."
    if last["EMA20"] > last["EMA50"] and 50 <= rsi <= 68:
        return "BUY", "EMA20 is above EMA50 and RSI confirms positive momentum."
    if last["EMA20"] < last["EMA50"] and 32 <= rsi <= 50:
        return "SELL", "EMA20 is below EMA50 and RSI confirms negative momentum."
    return "WAIT", "The trend and momentum conditions do not align."

def portfolio_value(prices):
    value = st.session_state.cash
    for name, pos in st.session_state.positions.items():
        value += pos["units"] * prices.get(name, pos["entry"])
    return value

def close_position(name, price, reason="Manual close"):
    pos = st.session_state.positions.pop(name, None)
    if not pos:
        return
    proceeds = pos["units"] * price
    pnl = proceeds - pos["cost"]
    st.session_state.cash += proceeds
    st.session_state.trades.append({
        "Time (UTC)": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "Asset": name, "Action": "CLOSE", "Price": price,
        "Units": pos["units"], "P/L": pnl, "Reason": reason
    })

with st.sidebar:
    st.header("Bot controls")
    selected_assets = st.multiselect("Markets to monitor", list(ASSETS.keys()), default=["EUR/USD", "BTC/USD", "ETH/USD"])
    st.selectbox("Chart timeframe", ["1 day", "1 hour"], index=0, key="tf")
    st.caption("Hourly history may be limited by the public data source.")
    st.divider()
    auto_mode = st.toggle("Automatic paper trading", value=False)
    allocation_pct = st.slider("Virtual allocation per trade (%)", 1, 10, 2)
    st.caption("The bot uses a small virtual allocation per position. This is a learning simulation, not a recommended real-world risk setting.")
    refresh = st.button("Refresh market data", use_container_width=True)

period = "3mo" if st.session_state.tf == "1 day" else "30d"
interval = "1d" if st.session_state.tf == "1 day" else "1h"

if "market_cache" not in st.session_state or refresh:
    st.session_state.market_cache = {}
    for name in selected_assets:
        st.session_state.market_cache[name] = add_indicators(get_history(ASSETS[name], period, interval))
else:
    # Fetch newly selected markets once.
    for name in selected_assets:
        if name not in st.session_state.market_cache:
            st.session_state.market_cache[name] = add_indicators(get_history(ASSETS[name], period, interval))

prices, signals, explanations = {}, {}, {}
for name in selected_assets:
    df = st.session_state.market_cache.get(name, pd.DataFrame())
    if not df.empty:
        prices[name] = float(df["Close"].iloc[-1])
        signals[name], explanations[name] = signal_for(df)

# Automatic paper orders are evaluated on each refresh, not continuously in the background.
if auto_mode and refresh:
    for name in selected_assets:
        if name not in prices:
            continue
        sig = signals.get(name, "WAIT")
        price = prices[name]
        if sig == "BUY" and name not in st.session_state.positions:
            budget = min(st.session_state.cash * allocation_pct / 100, st.session_state.cash)
            if budget > 0:
                units = budget / price
                st.session_state.cash -= budget
                st.session_state.positions[name] = {"units": units, "entry": price, "cost": budget}
                st.session_state.trades.append({
                    "Time (UTC)": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                    "Asset": name, "Action": "PAPER BUY", "Price": price,
                    "Units": units, "P/L": 0.0, "Reason": explanations[name]
                })
        elif sig == "SELL" and name in st.session_state.positions:
            close_position(name, price, "Strategy SELL signal")

equity = portfolio_value(prices)
open_pnl = sum(pos["units"] * prices.get(name, pos["entry"]) - pos["cost"]
               for name, pos in st.session_state.positions.items())

m1, m2, m3, m4 = st.columns(4)
m1.metric("Virtual equity", f"${equity:,.2f}")
m2.metric("Available cash", f"${st.session_state.cash:,.2f}")
m3.metric("Open positions", str(len(st.session_state.positions)))
m4.metric("Unrealized P/L", f"${open_pnl:,.2f}")

st.subheader("Market scanner")
if not selected_assets:
    st.info("Choose at least one market in the sidebar.")
else:
    rows = []
    for name in selected_assets:
        if name not in prices:
            rows.append({"Market": name, "Latest price": "Unavailable", "Signal": "—", "RSI (14)": "—", "Reason": "No data returned by the public data source."})
        else:
            df = st.session_state.market_cache[name]
            rows.append({
                "Market": name, "Latest price": f"{prices[name]:,.5f}",
                "Signal": signals[name], "RSI (14)": f"{df['RSI14'].iloc[-1]:.1f}" if pd.notna(df["RSI14"].iloc[-1]) else "—",
                "Reason": explanations[name]
            })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

st.subheader("Price charts")
available = [n for n in selected_assets if n in st.session_state.market_cache and not st.session_state.market_cache[n].empty]
if available:
    chart_asset = st.selectbox("Choose a market", available)
    chart_df = st.session_state.market_cache[chart_asset]
    st.line_chart(chart_df[["Close", "EMA20", "EMA50"]].tail(100), use_container_width=True)
else:
    st.info("No chart data is available yet. Try refreshing or selecting another market.")

st.subheader("Open paper positions")
if st.session_state.positions:
    pos_rows = []
    for name, pos in st.session_state.positions.items():
        mark = prices.get(name, pos["entry"])
        pos_rows.append({"Market": name, "Entry": pos["entry"], "Latest": mark, "Units": pos["units"],
                         "Unrealized P/L": pos["units"] * mark - pos["cost"]})
    st.dataframe(pd.DataFrame(pos_rows), use_container_width=True, hide_index=True)
    close_name = st.selectbox("Close a simulated position", list(st.session_state.positions.keys()))
    if st.button("Close selected position"):
        close_position(close_name, prices.get(close_name, st.session_state.positions[close_name]["entry"]))
        st.rerun()
else:
    st.caption("No open simulated positions.")

st.subheader("Paper trade history")
if st.session_state.trades:
    st.dataframe(pd.DataFrame(st.session_state.trades).iloc[::-1], use_container_width=True, hide_index=True)
else:
    st.caption("No simulated trades yet. Turn on automatic paper trading and refresh market data to test the strategy.")

with st.expander("How this starter bot works"):
    st.markdown("""
    - **Market data:** Yahoo Finance via `yfinance`; data availability and delay are outside this app's control.
    - **Indicators:** 20-period and 50-period exponential moving averages (EMA), plus 14-period RSI.
    - **Entry rule:** BUY when EMA20 is above EMA50 and RSI is between 50 and 68.
    - **Exit rule:** Close a simulated position when the signal becomes SELL.
    - **Execution:** Only virtual balances and simulated positions are used.
    - **Limitations:** This is an educational starter strategy, not a proven profitable system. It does not include realistic spreads, slippage, commissions, taxes, or persistent cloud storage. Session data can reset when the app restarts.
    """)
st.caption("Atlas Paper Trading · Educational software · No real-money execution")
