import concurrent.futures
import datetime
import json
import os
import sys
import urllib.parse
import urllib.request

TICKERS = {
    "indices": {
        "NIFTY": "^NSEI",
        "SENSEX": "^BSESN",
        "BANKNIFTY": "^NSEBANK",
        "FINNIFTY": "NIFTY_FIN_SERVICE.NS",
        "MIDCAP150": "NIFTYMIDCAP150.NS",
        "VIX": "^INDIAVIX",
        "NIFTYIT": "^CNXIT",
        "NIFTYAUTO": "^CNXAUTO",
        "NIFTYPHARMA": "^CNXPHARMA",
    },
    "stocks": {
        # Large / Mid / Small NSE Equities (57)
        "RELIANCE": "RELIANCE.NS", "HDFCBANK": "HDFCBANK.NS", "ICICIBANK": "ICICIBANK.NS",
        "SBIN": "SBIN.NS", "KOTAKBANK": "KOTAKBANK.NS", "AXISBANK": "AXISBANK.NS",
        "TCS": "TCS.NS", "INFY": "INFY.NS", "HCLTECH": "HCLTECH.NS",
        "WIPRO": "WIPRO.NS", "TECHM": "TECHM.NS",
        "HAL": "HAL.NS", "BEL": "BEL.NS", "MAZDOCK": "MAZDOCK.NS",
        "BDL": "BDL.NS", "ZENTEC": "ZENTEC.NS",
        "NTPC": "NTPC.NS", "POWERGRID": "POWERGRID.NS", "TATAPOWER": "TATAPOWER.NS",
        "ONGC": "ONGC.NS", "BPCL": "BPCL.NS", "COALINDIA": "COALINDIA.NS",
        "WAAREEENER": "WAAREEENER.NS",
        "BAJFINANCE": "BAJFINANCE.NS", "SHRIRAMFIN": "SHRIRAMFIN.NS", "JIOFIN": "JIOFIN.NS",
        "LT": "LT.NS", "RVNL": "RVNL.NS", "ULTRACEMCO": "ULTRACEMCO.NS",
        # Note: Tata Motors Passenger Vehicles retained ISIN INE155A01022 as TMPV.NS post-demerger
        "TATAMOTORS": "TMPV.NS", "M_M": "M&M.NS", "MARUTI": "MARUTI.NS",
        "SUNPHARMA": "SUNPHARMA.NS", "CIPLA": "CIPLA.NS", "DRREDDY": "DRREDDY.NS",
        "ITC": "ITC.NS", "HINDUNILVR": "HINDUNILVR.NS", "TITAN": "TITAN.NS",
        "DMART": "DMART.NS", "HINDALCO": "HINDALCO.NS", "TATASTEEL": "TATASTEEL.NS",
        "BHARTIARTL": "BHARTIARTL.NS", "ETERNAL": "ETERNAL.NS", "TRENT": "TRENT.NS",
        "INDIGO": "INDIGO.NS", "DLF": "DLF.NS", "DIXON": "DIXON.NS",
        "COFORGE": "COFORGE.NS", "KPITTECH": "KPITTECH.NS",
        "BSE": "BSE.NS", "CDSL": "CDSL.NS", "MCX": "MCX.NS",
        "RATEGAIN": "RATEGAIN.NS", "SIGNATURE": "SIGNATURE.NS", "IEX": "IEX.NS",
        "YESBANK": "YESBANK.NS", "PAYTM": "PAYTM.NS",
        # India ETFs (9)
        "NIFTYBEES": "NIFTYBEES.NS", "BANKBEES": "BANKBEES.NS", "JUNIORBEES": "JUNIORBEES.NS",
        "MID150BEES": "MID150BEES.NS", "GOLDBEES": "GOLDBEES.NS", "SILVERBEES": "SILVERBEES.NS",
        "ITBEES": "ITBEES.NS", "MON100": "MON100.NS", "LIQUIDBEES": "LIQUIDBEES.NS",
        # US Tech (6)
        "AAPL": "AAPL", "NVDA": "NVDA", "MSFT": "MSFT",
        "GOOGL": "GOOGL", "AMZN": "AMZN", "TSLA": "TSLA",
    },
    "commodities": {
        "GOLD": "GC=F",
        "SILVER": "SI=F",
        "BRENT": "BZ=F",
        "CRUDEOIL": "CL=F",
    },
    "fx": {
        "USDINR": "INR=X",
        "EURINR": "EURINR=X",
        "GBPINR": "GBPINR=X",
    },
    "world": {
        "SPX": "^GSPC",
        "NDX": "^NDX",
        "NIKKEI": "^N225",
        "FTSE100": "^FTSE",
        "HSI": "^HSI",
    },
}


def fetch_quote(ysym):
    enc = urllib.parse.quote(ysym, safe="")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{enc}?interval=1d&range=5d"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode("utf-8"))
    res = data["chart"]["result"][0]
    meta = res["meta"]
    price = float(meta["regularMarketPrice"])
    if price <= 0:
        raise ValueError("Invalid non-positive price")
    raw_closes = (res.get("indicators", {}).get("quote", [{}])[0].get("close") or [])
    closes = [float(x) for x in raw_closes if x is not None and float(x) > 0]
    if len(closes) >= 2:
        prev = closes[-2]
    else:
        prev = float(meta.get("previousClose") or meta.get("chartPreviousClose") or price)
    chg = round(((price - prev) / prev) * 100.0, 2) if prev else 0.0
    return {"price": round(price, 2), "chgPct": chg}


def main():
    try:
        fx = fetch_quote("INR=X")["price"]
    except Exception:
        fx = 93.71

    now_ist = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
    ist_str = now_ist.strftime("%d %b, %I:%M %p IST")

    out = {
        "source": "Subhartha GitHub Actions (93 Tickers)",
        "usdinr": fx,
        "updated_ist": ist_str,
        "indices": {},
        "stocks": {},
        "commodities": {},
        "fx": {},
        "world": {},
    }

    jobs = [
        (group, key, ysym)
        for group, mapping in TICKERS.items()
        for key, ysym in mapping.items()
    ]

    ok_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        fut_map = {pool.submit(fetch_quote, ysym): (group, key, ysym) for group, key, ysym in jobs}
        for fut in concurrent.futures.as_completed(fut_map):
            group, key, ysym = fut_map[fut]
            try:
                q = fut.result()
                if group == "commodities":
                    p = q["price"]
                    # Convert COMEX USD/troy oz -> approx MCX INR (incl. ~9.2% duty/GST buffer)
                    if key == "GOLD":
                        q["price"] = round(((p / 31.1035) * 10.0) * fx * 1.092, 2)
                    elif key == "SILVER":
                        q["price"] = round(((p / 31.1035) * 1000.0) * fx * 1.092, 2)
                    # BRENT & CRUDEOIL remain in USD/barrel to match Subhartha's '$' cards
                out[group][key] = q
                ok_count += 1
            except Exception as exc:
                print(f"Skip {group}:{key} ({ysym}) -> {exc}")

    if ok_count == 0:
        print("ERROR: Zero quotes fetched — keeping previous live-market.json intact.")
        sys.exit(1)

    os.makedirs("data", exist_ok=True)
    tmp_path = "data/live-market.json.tmp"
    final_path = "data/live-market.json"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    os.replace(tmp_path, final_path)
    print(f"Updated {final_path}: {ok_count}/{len(jobs)} live tickers at {ist_str}")


if __name__ == "__main__":
    main()
