#!/usr/bin/env python3
import json
import sys
from market_data import SYMBOLS, hourly_candles_by_day, is_missing, local_day, yahoo_fetch

def fetch_history(symbol, range_="6mo", interval="1d"):
    data = yahoo_fetch(symbol, {"range": range_, "interval": interval})
    result = data["chart"]["result"][0]
    timestamps = result["timestamp"]
    quote = result["indicators"]["quote"][0]
    candles = []
    hourly = {}
    # 日K偶爾缺最近幾天（或給 0），用小時K補上；補不到就不畫那一根
    recent = [p for k in ("open", "high", "low", "close") for p in quote[k][-5:]]
    if is_missing(*recent):
        try:
            hourly = hourly_candles_by_day(symbol)
        except Exception as e:
            print(f"{symbol}: 小時K抓取失敗，缺的K線未補 ({e})", file=sys.stderr)
    for i, t in enumerate(timestamps):
        o, h, l, c = quote["open"][i], quote["high"][i], quote["low"][i], quote["close"][i]
        if is_missing(o, h, l, c):
            filled = hourly.get(local_day(t, result["meta"]))
            if not filled:
                continue
            o, h, l, c = filled
        candles.append({"t": t, "o": round(o, 4), "h": round(h, 4), "l": round(l, 4), "c": round(c, 4)})
    return candles

def main():
    out = {}
    for symbol in SYMBOLS:
        try:
            out[symbol] = fetch_history(symbol)
        except Exception as e:
            out[symbol] = []
    print(json.dumps(out, ensure_ascii=False))

if __name__ == "__main__":
    main()
