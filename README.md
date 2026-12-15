# Atlas Forex & Crypto Paper Trading Bot

A browser-based Streamlit starter app for learning about market analysis and simulated trading.

## Included
- Forex: EUR/USD, GBP/USD, USD/JPY
- Crypto: BTC/USD, ETH/USD, SOL/USD
- EMA20, EMA50 and RSI14 indicators
- BUY / SELL / WAIT signals
- Optional automatic paper trading
- Virtual balance, positions and trade history

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Run `python -m pip install -r requirements.txt`
4. Run `streamlit run app.py`
5. Open the local address Streamlit prints (usually http://localhost:8501).

## Deploy to Streamlit Community Cloud
1. Create a GitHub repository and upload `app.py` and `requirements.txt`.
2. Sign in to Streamlit Community Cloud with GitHub.
3. Create an app, choose the repository, branch, and `app.py`.
4. Deploy. The resulting app URL can be opened in a browser.

## Important limitations
- This is paper trading only. It does not connect to brokers or place real orders.
- Public Yahoo Finance data can be delayed, incomplete, or unavailable.
- Automatic paper orders are evaluated when you press **Refresh market data**; this starter does not run a persistent background scheduler.
- Session state and trade history may reset when the cloud app restarts.
- The strategy is educational and is not a recommendation or guarantee of performance.
