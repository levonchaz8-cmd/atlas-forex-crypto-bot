import streamlit as st
import pandas as pd
import requests

st.set_page_config(page_title="ATLAS V2 | Paper Trading", page_icon="📈", layout="wide")
st.title("ATLAS V2 | Forex & Crypto Paper Trading")
st.caption("HOURLY CLOUD WORKER · SIMULATED TRADING ONLY · NO BROKER CONNECTION")
st.warning("Educational simulation only. No real orders are placed. Hourly jobs can be delayed and market data may be incomplete.")

STATE_URL = "https://raw.githubusercontent.com/levonchaz8-cmd/atlas-forex-crypto-bot/main/data/state.json"

@st.cache_data(ttl=60)
def load_state():
    r = requests.get(STATE_URL, timeout=15)
    r.raise_for_status()
    return r.json()

with st.sidebar:
    st.header("System controls")
    st.info("The cloud worker scans once per hour. It runs independently of this dashboard.")
    if st.button("Refresh dashboard"):
        st.cache_data.clear()
        st.rerun()
    st.caption("Pause/resume the worker from GitHub → Actions → Hourly paper trader.")

try:
    state = load_state()
except Exception as e:
    st.error("Could not load data/state.json. Make sure the file exists in your public GitHub repository.")
    st.caption(str(e))
    st.stop()

meta, account = state.get("meta", {}), state.get("account", {})
prices, signals = state.get("prices", {}), state.get("signals", {})
positions, trades = state.get("positions", {}), state.get("trades", [])

c1,c2,c3,c4 = st.columns(4)
c1.metric("Virtual equity", f"${float(account.get('equity', 10000)):,.2f}")
c2.metric("Available cash", f"${float(account.get('cash', 10000)):,.2f}")
c3.metric("Open positions", str(len(positions)))
c4.metric("Closed trades", str(sum(t.get("action") == "CLOSE" for t in trades)))
st.caption(f"Last scan (UTC): {meta.get('last_run_utc') or 'Not run yet'} · Status: {meta.get('status','unknown')}")

st.subheader("Market scanner")
rows = []
for asset, sig in signals.items():
    p = prices.get(asset, {})
    rows.append({"Market":asset, "Latest price":p.get("close","—"), "Signal":sig.get("signal","—"),
                 "RSI (14)":sig.get("rsi","—"), "Reason":sig.get("reason","—"),
                 "Market data time (UTC)":p.get("timestamp_utc","—")})
if rows:
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
else:
    st.info("No scan recorded yet. In GitHub Actions, run the workflow manually once.")

st.subheader("Open simulated positions")
prows = []
for asset, pos in positions.items():
    mark = float(prices.get(asset, {}).get("close", pos["entry_price"]))
    units, entry = float(pos["units"]), float(pos["entry_price"])
    prows.append({"Market":asset, "Entry":entry, "Latest":mark, "Units":units,
                  "Stop-loss":pos["stop_loss"], "Take-profit":pos["take_profit"],
                  "Unrealized P/L":(mark-entry)*units})
if prows:
    st.dataframe(pd.DataFrame(prows), use_container_width=True, hide_index=True)
else:
    st.caption("No open simulated positions.")

st.subheader("Paper trade history")
if trades:
    st.dataframe(pd.DataFrame(trades[::-1]), use_container_width=True, hide_index=True)
else:
    st.caption("No simulated trades recorded yet.")

with st.expander("How the hourly worker operates"):
    st.markdown("""
    - Hourly GitHub Actions scan; GitHub may delay scheduled jobs.
    - Yahoo Finance public hourly data where available.
    - EMA20, EMA50, RSI14 and ATR14 strategy indicators.
    - Simulated long-only positions; SELL closes an existing position.
    - 2% virtual allocation per position; maximum three open positions.
    - Stop-loss at 2 ATR and take-profit at 3 ATR, checked only at each hourly scan.
    - No broker connection, real-money orders, credentials, deposits or withdrawals.
    - Strategy is educational, not validated as profitable; spreads, slippage, fees and price gaps are not fully modeled.
    """)
st.caption("ATLAS V2 · Paper trading only")
