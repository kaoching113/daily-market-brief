#!/usr/bin/env python3
import json
import sys
from datetime import datetime, timezone, timedelta
from market_data import ITEMS, hourly_candles_by_day, local_day, yahoo_fetch

def last_close_before_market_day(symbol, meta):
    data = yahoo_fetch(symbol, {"range": "10d", "interval": "1d"})
    result = data["chart"]["result"][0]
    market_day = local_day(meta["regularMarketTime"], meta)
    closes = result["indicators"]["quote"][0].get("close", [])
    daily = {local_day(ts, meta): c for ts, c in zip(result.get("timestamp", []), closes)
             if c is not None and local_day(ts, meta) < market_day}
    try:
        hourly = {d: k[3] for d, k in hourly_candles_by_day(symbol).items() if d < market_day}
    except Exception as e:
        print(f"{symbol}: 小時K抓取失敗，無法確認日K是否缺資料 ({e})", file=sys.stderr)
        hourly = {}
    if not hourly or (daily and max(daily) >= max(hourly)):
        return daily[max(daily)] if daily else None

    # 日K缺了前一交易日（2026-12-24 發生過）：改用小時K的最後價。
    # 小時K不含收盤集合競價，會有幾點誤差；若 Yahoo 的昨收與它相近、
    # 又不是更早某天的收盤，就是正式收盤價，優先採用。
    close = hourly[max(hourly)]
    official = meta.get("previousClose") or meta.get("chartPreviousClose")
    if official and abs(official / close - 1) < 0.003 \
            and all(abs(official - c) > 0.1 for c in daily.values()):
        close = official
    print(f"{symbol}: 日K缺 {max(hourly)}，昨收改用備援值 {close:.2f}", file=sys.stderr)
    return close

def fetch_one(symbol):
    data = yahoo_fetch(symbol)
    meta = data["chart"]["result"][0]["meta"]
    price = meta["regularMarketPrice"]
    prev = meta.get("previousClose") or meta.get("chartPreviousClose")
    # Yahoo 的現貨指數前收盤可能落後一個交易日（如 ^TWII、^HSI），改以日K為準
    if meta.get("instrumentType") == "INDEX":
        try:
            prev = last_close_before_market_day(symbol, meta) or prev
        except Exception:
            pass
    change = price - prev if prev else None
    pct = (change / prev * 100) if prev else None
    return {
        "price": price,
        "previousClose": prev,
        "change": change,
        "changePercent": pct,
        "currency": meta.get("currency"),
    }

def main():
    results = []
    for item in ITEMS:
        try:
            q = fetch_one(item["symbol"])
            results.append({**item, **q})
        except Exception as e:
            results.append({**item, "error": str(e)})

    tz = timezone(timedelta(hours=8))
    out = {
        "updatedAt": datetime.now(tz).strftime("%Y-%m-%d %H:%M"),
        "items": results,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
