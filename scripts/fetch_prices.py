import json, os, urllib.request, datetime

TICKERS = {
  "indices": {"NIFTY":"^NSEI","SENSEX":"^BSESN","BANKNIFTY":"^NSEBANK","MIDCAP":"^NSEMDCP50","VIX":"^INDIAVIX"},
  "stocks": {"RELIANCE":"RELIANCE.NS","HDFCBANK":"HDFCBANK.NS","ICICIBANK":"ICICIBANK.NS","SBIN":"SBIN.NS","TCS":"TCS.NS","INFY":"INFY.NS","HAL":"HAL.NS","BEL":"BEL.NS","NTPC":"NTPC.NS","TATAMOTORS":"TATAMOTORS.NS","BAJFINANCE":"BAJFINANCE.NS","LT":"LT.NS","ITC":"ITC.NS","SUNPHARMA":"SUNPHARMA.NS","BHARTIARTL":"BHARTIARTL.NS","ZOMATO":"ZOMATO.NS","TRENT":"TRENT.NS","NIFTYBEES":"NIFTYBEES.NS","GOLDBEES":"GOLDBEES.NS","SILVERBEES":"SILVERBEES.NS"},
  "commodities": {"GOLD":"GC=F","SILVER":"SI=F","CRUDEOIL":"CL=F","NATURALGAS":"NG=F"},
  "world": {"SPX":"^GSPC","NDX":"^NDX","DJI":"^DJI","NIKKEI":"^N225","FTSE100":"^FTSE","DAX":"^GDAXI","HSI":"^HSI"}
}

def fetch_quote(symbol):
  url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=2d"
  req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
  with urllib.request.urlopen(req, timeout=12) as r:
    meta = json.loads(r.read().decode())["chart"]["result"][0]["meta"]
    price = float(meta["regularMarketPrice"])
    prev = float(meta.get("chartPreviousClose") or price)
    chg = round(((price - prev) / prev) * 100, 2) if prev else 0.0
    return {"price": round(price, 2), "chgPct": chg}

out = {
  "source": "Subhartha GitHub Actions (Yahoo/NSE)",
  "updated_ist": (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).strftime("%d %b %Y, %I:%M %p IST"),
  "indices": {}, "stocks": {}, "commodities": {}, "world": {}
}

for group, mapping in TICKERS.items():
  for k, ysym in mapping.items():
    try:
      out[group][k] = fetch_quote(ysym)
    except Exception as e:
      print("Skip", k, e)

os.makedirs("data", exist_ok=True)
with open("data/live-market.json", "w") as f:
  json.dump(out, f, indent=2)
print("Saved data/live-market.json successfully")
