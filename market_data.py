#!/usr/bin/env python3
import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

ITEMS = [
    {"group": "股市指數", "name": "台灣加權指數", "symbol": "^TWII"},
    {"group": "股市指數", "name": "中國A50", "symbol": "XIN9.FGI"},
    {"group": "股市指數", "name": "小道瓊", "symbol": "YM=F"},
    {"group": "股市指數", "name": "小那斯達克", "symbol": "NQ=F"},
    {"group": "股市指數", "name": "德國DAX", "symbol": "^GDAXI"},
    {"group": "股市指數", "name": "恆生指數", "symbol": "^HSI"},
    {"group": "商品", "name": "黃金", "symbol": "GC=F"},
    {"group": "商品", "name": "輕原油", "symbol": "CL=F"},
    {"group": "匯率", "name": "美元", "symbol": "TWD=X"},
    {"group": "匯率", "name": "歐元", "symbol": "EURTWD=X"},
    {"group": "匯率", "name": "人民幣", "symbol": "CNYTWD=X"},
    {"group": "匯率", "name": "比特幣", "symbol": "BTC-USD"},
]

SYMBOLS = [item["symbol"] for item in ITEMS]

def yahoo_fetch(symbol, params=None):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}"
    if params:
        url += f"?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.load(resp)

def local_day(ts, meta):
    return datetime.fromtimestamp(ts, timezone(timedelta(seconds=meta["gmtoffset"]))).date()

def is_missing(*prices):
    """Yahoo 缺資料時會給 None，期貨清晨有時會給 0。"""
    return any(not p for p in prices)

def hourly_candles_by_day(symbol):
    """近 5 個交易日的小時K合併成日K {日期: (開, 高, 低, 收)}，供 Yahoo 日K缺資料時備援。"""
    result = yahoo_fetch(symbol, {"range": "5d", "interval": "1h"})["chart"]["result"][0]
    quote = result["indicators"]["quote"][0]
    days = {}
    for i, ts in enumerate(result.get("timestamp", [])):
        o, h, l, c = (quote[k][i] for k in ("open", "high", "low", "close"))
        if is_missing(o, h, l, c):
            continue
        day = local_day(ts, result["meta"])
        if day in days:
            o0, h0, l0, _ = days[day]
            days[day] = (o0, max(h0, h), min(l0, l), c)
        else:
            days[day] = (o, h, l, c)
    return days
