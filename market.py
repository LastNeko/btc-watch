"""Cada amostra usa uma única bolsa e preços em USD."""

import json
import time
import math
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError


def get(url):
    for attempt in range(3):
        try:
            with urlopen(
                Request(
                    url,
                    headers={"User-Agent": "BTC-Watch/1", "Cache-Control": "no-cache"},
                ),
                timeout=8,
            ) as r:
                return json.load(r)
        except HTTPError as e:
            if e.code < 500 or e.headers.get("Retry-After"):
                raise
        except (OSError, ValueError):
            pass
        if attempt < 2:
            time.sleep(2**attempt)
    raise ConnectionError()


def require(condition):
    if not condition:
        raise ValueError()


def positive(x):
    n = float(x)
    require(not isinstance(x, bool) and math.isfinite(n) and n > 0)
    return n


def sample(source):
    if source == "Coinbase":
        base = "https://api.exchange.coinbase.com/products/BTC-USD/"
        ticker = get(base + "ticker")
        t = int(datetime.fromisoformat(ticker["time"]).timestamp())
        p = positive(ticker["price"])
        stats = get(base + "stats")
        lo, hi, yesterday = map(positive, [stats["low"], stats["high"], stats["open"]])
        rows = [
            (int(r[0]), r[1], r[2], r[4])
            for r in get(base + f"candles?granularity=60&start={t - 7500}&end={t}")
        ]
    else:

        def kr(path):
            data = get("https://api.kraken.com/0/public/" + path)
            require(not data["error"])
            return data["result"]["XXBTZUSD"]

        trade = kr("Trades?pair=XBTUSD&count=1")[-1]
        t, p = int(float(trade[2])), positive(trade[0])
        stats = kr("Ticker?pair=XBTUSD")
        lo, hi = positive(stats["l"][1]), positive(stats["h"][1])
        # A abertura diária da Kraken é à meia-noite. Buscar o fechamento histórico.
        bars = kr("OHLC?pair=XBTUSD&interval=5")
        yesterday = positive(
            next(r[4] for r in bars if int(r[0]) + 300 == t // 300 * 300 - 86400)
        )
        rows = [
            (int(r[0]), r[3], r[2], r[4]) for r in kr("OHLC?pair=XBTUSD&interval=1")
        ]
    require(-30 <= time.time() - t <= 120 and lo <= p <= hi)
    end = t // 60 * 60
    candles = {}
    for start, low, high, close in rows:
        if end - 7200 <= start < end:
            low, high, close = map(positive, (low, high, close))
            require(start % 60 == 0 and start not in candles and low <= close <= high)
            candles[start] = (low, high, close)
    require(end - 60 in candles)
    hour = candles[end - 3660][2]
    return dict(
        t=t,
        p=p,
        lo=lo,
        hi=hi,
        source=source,
        bars=candles,
        hour=round(100 * (p / hour - 1), 8),
        day=round(100 * (p / yesterday - 1), 8),
    )


def quote(last=0):
    for source in ("Coinbase", "Kraken"):
        try:
            q = sample(source)
            require(q["t"] > last)
            return q
        except Exception as e:
            print(source, type(e).__name__, getattr(e, "code", ""))
    raise ConnectionError()
