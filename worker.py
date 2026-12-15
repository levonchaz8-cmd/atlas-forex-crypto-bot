import json
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parent
STATE_FILE = ROOT / "data" / "state.json"
ASSETS = {"EUR/USD":"EURUSD=X","GBP/USD":"GBPUSD=X","USD/JPY":"JPY=X",
          "BTC/USD":"BTC-USD","ETH/USD":"ETH-USD","SOL/USD":"SOL-USD"}
START_CASH, ALLOCATION, MAX_POSITIONS = 10000.0, 0.02, 3

def utcnow():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

def load_state():
    if STATE_FILE.exists():
        try: return json.loads(STATE_FILE.read_text())
        except Exception: pass
    return {"meta":{}, "account":{"cash":START_CASH,"equity":START_CASH},
            "prices":{}, "signals":{}, "positions":{}, "trades":[]}

def get_data(ticker):
    d = yf.download(ticker, period="90d", interval="1h", auto_adjust=True, progress=False)
    if d is None or d.empty: return pd.DataFrame()
    if isinstance(d.columns, pd.MultiIndex): d.columns = d.columns.get_level_values(0)
    d.columns = [str(c).title() for c in d.columns]
    return d.dropna(subset=["Close","High","Low"])

def analyze(d):
    x = d.copy()
    c, h, l = x["Close"].astype(float), x["High"].astype(float), x["Low"].astype(float)
    x["ema20"], x["ema50"] = c.ewm(span=20,adjust=False).mean(), c.ewm(span=50,adjust=False).mean()
    delta = c.diff()
    gain, loss = delta.clip(lower=0).rolling(14).mean(), -delta.clip(upper=0).rolling(14).mean()
    x["rsi"] = 100 - 100/(1 + gain/loss.replace(0,float("nan")))
    pc = c.shift(1)
    tr = pd.concat([h-l,(h-pc).abs(),(l-pc).abs()],axis=1).max(axis=1)
    x["atr"] = tr.rolling(14).mean()
    return x

def add_trade(s, asset, action, price, units, pnl, reason):
    s["trades"].append({"time_utc":utcnow(),"asset":asset,"action":action,
        "price":round(float(price),8),"units":round(float(units),8),
        "realized_pnl":round(float(pnl),2),"reason":reason})
    s["trades"] = s["trades"][-500:]

def close_trade(s, asset, price, reason):
    p = s["positions"].pop(asset)
    proceeds = p["units"] * price
    pnl = proceeds - p["cost"]
    s["account"]["cash"] += proceeds
    add_trade(s,asset,"CLOSE",price,p["units"],pnl,reason)

def main():
    s, scan_time, errors, atrs = load_state(), utcnow(), [], {}
    for asset,ticker in ASSETS.items():
        try:
            d = get_data(ticker)
            if len(d) < 55:
                s["signals"][asset] = {"signal":"WAIT","rsi":None,"reason":"Not enough hourly data."}
                continue
            x = analyze(d)
            r = x.iloc[-1]
            price, atr, rsi = float(r["Close"]), float(r["atr"]), float(r["rsi"])
            if pd.isna(atr) or pd.isna(rsi) or atr <= 0:
                s["signals"][asset] = {"signal":"WAIT","rsi":None,"reason":"Indicators not ready."}
                continue
            signal = "WAIT"
            reason = "Trend and momentum conditions do not align."
            if r["ema20"] > r["ema50"] and 50 <= rsi <= 68:
                signal, reason = "BUY", "EMA20 above EMA50 and RSI confirms upward momentum."
            elif r["ema20"] < r["ema50"] and 32 <= rsi <= 50:
                signal, reason = "SELL", "EMA20 below EMA50 and RSI confirms downward momentum."
            s["prices"][asset] = {"close":round(price,8),"timestamp_utc":str(x.index[-1])}
            s["signals"][asset] = {"signal":signal,"rsi":round(rsi,2),"reason":reason}
            atrs[asset] = atr
            if asset in s["positions"]:
                p = s["positions"][asset]
                if price <= p["stop_loss"]: close_trade(s,asset,price,"Stop-loss checked at hourly scan")
                elif price >= p["take_profit"]: close_trade(s,asset,price,"Take-profit checked at hourly scan")
                elif signal == "SELL": close_trade(s,asset,price,"Strategy SELL signal")
        except Exception as e:
            errors.append(f"{asset}: {type(e).__name__}: {e}")
            s["signals"][asset] = {"signal":"WAIT","rsi":None,"reason":"Data error; no trade made."}

    for asset in ASSETS:
        if len(s["positions"]) >= MAX_POSITIONS: break
        if asset in s["positions"] or s["signals"].get(asset,{}).get("signal") != "BUY": continue
        price, atr = s["prices"].get(asset,{}).get("close"), atrs.get(asset)
        if not price or not atr: continue
        cash = float(s["account"]["cash"])
        budget = min(cash*ALLOCATION,cash)
        if budget < 1: continue
        units = budget/price
        stop, target = price-2*atr, price+3*atr
        if stop <= 0: continue
        s["account"]["cash"] -= budget
        s["positions"][asset] = {"entry_price":price,"units":units,"cost":budget,
            "stop_loss":round(stop,8),"take_profit":round(target,8),"opened_utc":scan_time}
        add_trade(s,asset,"PAPER BUY",price,units,0,"Hourly strategy BUY signal")

    equity = float(s["account"]["cash"])
    for asset,p in s["positions"].items():
        equity += p["units"]*float(s["prices"].get(asset,{}).get("close",p["entry_price"]))
    s["account"]["equity"] = round(equity,2)
    s["meta"] = {"last_run_utc":scan_time,"status":"completed_with_warnings" if errors else "completed",
                 "schedule":"hourly","warnings":errors}
    STATE_FILE.parent.mkdir(parents=True,exist_ok=True)
    STATE_FILE.write_text(json.dumps(s,indent=2)+"\n")
    print(json.dumps(s["meta"],indent=2))

if __name__ == "__main__": main()
