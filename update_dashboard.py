#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
시장 대시보드 데이터 수집/갱신 스크립트
=====================================
Yahoo Finance 차트 API(실제 일봉)와 CNN Fear & Greed API(실제 지수)에서 데이터를 받아
14일 RSI(Wilder), 전일 대비 등락률, 3개월 누적 수익률을 계산한 뒤

  1) data.json              — 배포 페이지가 3분마다 ./data.json?t=... 로 다시 읽는 데이터
  2) index.html             — 배포용 페이지 (같은 데이터를 내장 스냅샷으로도 주입)
  3) market-dashboard.html  — 로컬 단일 파일 버전 (index.html과 같은 내용)

을 함께 갱신합니다.

사용법:
    python3 update_dashboard.py              # 실시간 조회 후 data.json + HTML 갱신
    python3 update_dashboard.py --offline    # cache/ 에 저장된 마지막 응답으로 갱신
    python3 update_dashboard.py --check      # 파일을 건드리지 않고 수치만 출력
    python3 update_dashboard.py --no-inject  # data.json만 저장 (HTML은 그대로)

원칙: 어떤 수치도 임의로 만들지 않습니다. 조회에 실패하면 캐시를 쓰고,
캐시도 없으면 그 지표는 '데이터 없음'으로 표시합니다.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(ROOT, "cache")
HTML_PATH = os.path.join(ROOT, "market-dashboard.html")
INDEX_PATH = os.path.join(ROOT, "index.html")
DATA_JSON_PATH = os.path.join(ROOT, "data.json")
# 내장 스냅샷을 주입할 대상 (있는 파일만). 배포 페이지가 index.html, 로컬이 market-dashboard.html
HTML_TARGETS = [INDEX_PATH, HTML_PATH]

KST = ZoneInfo("Asia/Seoul")
ET = ZoneInfo("America/New_York")

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# (야후 심볼, 표시 이름, 한 줄 설명, 색상)
ETF_SYMBOLS = [
    ("QQQ",  "QQQ",  "나스닥100 (Invesco QQQ Trust)",             "#3b82f6"),
    ("QLD",  "QLD",  "나스닥100 2배 (ProShares Ultra QQQ)",        "#8b5cf6"),
    ("TQQQ", "TQQQ", "나스닥100 3배 (ProShares UltraPro QQQ)",     "#ec4899"),
    ("SOXL", "SOXL", "반도체 3배 (Direxion Daily Semi Bull 3X)",    "#f59e0b"),
    ("SOXX", "SOXX", "반도체 (iShares Semiconductor ETF)",         "#10b981"),
]
VIX_SYMBOL = "^VIX"
RSI_PERIOD = 14
WINDOW_SESSIONS = 64          # 3개월 ≈ 63거래일의 변동, 기준점 포함 64개 종가
FG_URL = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"

FG_RATING_KO = {
    "extreme fear": "극단적 공포",
    "fear": "공포",
    "neutral": "중립",
    "greed": "탐욕",
    "extreme greed": "극단적 탐욕",
}


# ----------------------------------------------------------------------------
# HTTP
# ----------------------------------------------------------------------------
def http_get(url: str, *, headers: dict | None = None, retries: int = 3,
             timeout: int = 25) -> str:
    hdrs = {
        "User-Agent": UA,
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
    }
    if headers:
        hdrs.update(headers)
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", "replace")
        except Exception as exc:  # noqa: BLE001 - network errors of any kind
            last_err = exc
            if attempt < retries - 1:
                time.sleep(1.2 * (attempt + 1))
    raise RuntimeError(f"GET 실패 {url}: {last_err}")


def cache_path(name: str) -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    return os.path.join(CACHE_DIR, name)


def read_cache(name: str) -> str | None:
    path = cache_path(name)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    return None


def write_cache(name: str, text: str) -> None:
    with open(cache_path(name), "w", encoding="utf-8") as fh:
        fh.write(text)


# ----------------------------------------------------------------------------
# Yahoo Finance 일봉
# ----------------------------------------------------------------------------
def fetch_yahoo_daily(symbol: str, rng: str = "6mo", offline: bool = False) -> dict:
    """{'symbol','meta','dates':[date iso],'closes':[float],'volumes':[...]}"""
    fname = "yahoo_" + re.sub(r"[^A-Za-z0-9]+", "_", symbol) + f".json"
    raw = None
    if not offline:
        quoted = urllib.parse.quote(symbol)
        for host in ("query1", "query2"):
            url = (f"https://{host}.finance.yahoo.com/v8/finance/chart/{quoted}"
                   f"?range={rng}&interval=1d&includePrePost=false")
            try:
                raw = http_get(url, headers={"Referer": "https://finance.yahoo.com/"},
                               retries=1, timeout=20)
                write_cache(fname, raw)
                break
            except RuntimeError as exc:
                print(f"  ! {symbol} {host} 실패: {exc}", file=sys.stderr)
    if raw is None:
        raw = read_cache(fname)
        if raw is None:
            raise RuntimeError(f"{symbol}: 조회 실패, 캐시도 없음")
        print(f"  · {symbol}: 캐시 사용", file=sys.stderr)

    payload = json.loads(raw)
    result = (payload.get("chart") or {}).get("result") or []
    if not result:
        raise RuntimeError(f"{symbol}: 응답에 차트 결과 없음")
    res = result[0]
    meta = res.get("meta") or {}
    ts = res.get("timestamp") or []
    quote = ((res.get("indicators") or {}).get("quote") or [{}])[0]
    closes = quote.get("close") or []
    volumes = quote.get("volume") or []

    dates, cvals, vvals = [], [], []
    for i, t in enumerate(ts):
        c = closes[i] if i < len(closes) else None
        if c is None:
            continue
        dates.append(dt.datetime.fromtimestamp(t, ET).date().isoformat())
        cvals.append(float(c))
        v = volumes[i] if i < len(volumes) else None
        vvals.append(int(v) if v else 0)
    if len(cvals) < 20:
        raise RuntimeError(f"{symbol}: 일봉 데이터 부족({len(cvals)}개)")

    return {
        "symbol": symbol,
        "meta": {
            "currency": meta.get("currency"),
            "exchange": meta.get("fullExchangeName") or meta.get("exchangeName"),
            "regularMarketPrice": meta.get("regularMarketPrice"),
            "previousClose": meta.get("chartPreviousClose") or meta.get("previousClose"),
            "regularMarketTime": meta.get("regularMarketTime"),
            "marketState": meta.get("marketState"),
        },
        "dates": dates,
        "closes": cvals,
        "volumes": vvals,
    }


# ----------------------------------------------------------------------------
# 대체 공개 출처 (야후가 429/차단일 때)
# ----------------------------------------------------------------------------
def fetch_stockanalysis_daily(symbol: str, rng: str = "6M", offline: bool = False) -> dict:
    """stockanalysis.com 공개 JSON (ETF 일봉). 응답은 최신순 정렬."""
    fname = "sa_" + re.sub(r"[^A-Za-z0-9]+", "_", symbol) + ".json"
    raw = None
    if not offline:
        url = (f"https://stockanalysis.com/api/symbol/e/{urllib.parse.quote(symbol)}"
               f"/history?range={rng}&period=Daily")
        try:
            raw = http_get(url, headers={"Referer": "https://stockanalysis.com/"},
                           retries=2, timeout=25)
            write_cache(fname, raw)
        except RuntimeError as exc:
            print(f"  ! {symbol} stockanalysis 실패: {exc}", file=sys.stderr)
    if raw is None:
        raw = read_cache(fname)
        if raw is None:
            raise RuntimeError(f"{symbol}: stockanalysis 조회 실패, 캐시 없음")
        print(f"  · {symbol}: stockanalysis 캐시 사용", file=sys.stderr)

    rows = (json.loads(raw) or {}).get("data") or []
    dates, cvals, vvals = [], [], []
    for row in sorted(rows, key=lambda r: str(r.get("t"))):
        try:
            c = float(row["c"])
            d = str(row["t"])[:10]
        except (KeyError, TypeError, ValueError):
            continue
        dates.append(d)
        cvals.append(c)
        try:
            vvals.append(int(row.get("v") or 0))
        except (TypeError, ValueError):
            vvals.append(0)
    if len(cvals) < 20:
        raise RuntimeError(f"{symbol}: stockanalysis 일봉 부족({len(cvals)}개)")
    last_row = max(rows, key=lambda r: str(r.get("t")))
    return {
        "symbol": symbol,
        "meta": {"currency": "USD", "exchange": None,
                 "regularMarketPrice": cvals[-1], "previousClose": cvals[-2],
                 "regularMarketTime": None, "marketState": None},
        "dates": dates, "closes": cvals, "volumes": vvals,
        "source": "stockanalysis.com",
    }


def fetch_cboe_vix(offline: bool = False) -> dict:
    """CBOE 공식 VIX 일별 종가 (DATE,OPEN,HIGH,LOW,CLOSE)."""
    fname = "cboe_vix_history.csv"
    raw = None
    if not offline:
        try:
            req = urllib.request.Request(
                "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv",
                headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8", "replace")
            write_cache(fname, raw)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! VIX CBOE 실패: {exc}", file=sys.stderr)
    if raw is None:
        raw = read_cache(fname)
        if raw is None:
            raise RuntimeError("VIX: CBOE 조회 실패, 캐시 없음")
        print("  · VIX: CBOE 캐시 사용", file=sys.stderr)

    dates, cvals = [], []
    for line in raw.splitlines()[1:]:
        parts = line.strip().split(",")
        if len(parts) < 5:
            continue
        try:
            d = dt.datetime.strptime(parts[0], "%m/%d/%Y").date().isoformat()
            c = float(parts[4])
        except ValueError:
            continue
        dates.append(d)
        cvals.append(c)
    # 최근 6개월만 유지
    keep = 130
    dates, cvals = dates[-keep:], cvals[-keep:]
    if len(cvals) < 20:
        raise RuntimeError(f"VIX: CBOE 데이터 부족({len(cvals)}개)")
    return {
        "symbol": "^VIX",
        "meta": {"currency": "USD", "exchange": "CBOE",
                 "regularMarketPrice": cvals[-1], "previousClose": cvals[-2],
                 "regularMarketTime": None, "marketState": None},
        "dates": dates, "closes": cvals, "volumes": [0] * len(dates),
        "source": "CBOE (cdn.cboe.com)",
    }


def fetch_daily(symbol: str, offline: bool = False) -> dict:
    """야후 → 대체 출처 순서로 일봉 확보. 실패는 예외로 올린다."""
    errors = []
    try:
        data = fetch_yahoo_daily(symbol, offline=offline)
        data["source"] = "Yahoo Finance"
        return data
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))
    if symbol == "^VIX":
        try:
            return fetch_cboe_vix(offline=offline)
        except Exception as exc:  # noqa: BLE001
            errors.append(str(exc))
    else:
        try:
            return fetch_stockanalysis_daily(symbol, offline=offline)
        except Exception as exc:  # noqa: BLE001
            errors.append(str(exc))
    raise RuntimeError(" | ".join(errors))


# ----------------------------------------------------------------------------
# 나스닥 공식 마지막 체결가로 마지막 봉 검증/보정
# ----------------------------------------------------------------------------
def _money(s):
    try:
        return float(str(s).replace("$", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def fetch_nasdaq_quote(symbol: str, offline: bool = False):
    """{'price','date','status','is_real_time'} 또는 None. 실패는 조용히 무시."""
    if symbol.startswith("^"):
        return None
    fname = "nasdaq_" + re.sub(r"[^A-Za-z0-9]+", "_", symbol) + ".json"
    raw = None
    if not offline:
        url = (f"https://api.nasdaq.com/api/quote/{urllib.parse.quote(symbol)}"
               f"/info?assetclass=etf")
        try:
            raw = http_get(url, headers={"Accept": "application/json",
                                         "Referer": "https://www.nasdaq.com/"},
                           retries=1, timeout=20)
            write_cache(fname, raw)
        except RuntimeError:
            pass
    if raw is None:
        raw = read_cache(fname)
        if raw is None:
            return None
    try:
        data = json.loads(raw)["data"]
        pd = data.get("primaryData") or {}
        price = _money(pd.get("lastSalePrice"))
        ts = pd.get("lastTradeTimestamp")
        day = None
        if ts:
            try:
                day = dt.datetime.strptime(str(ts).strip(), "%b %d, %Y").date().isoformat()
            except ValueError:
                day = None
        if price is None:
            return None
        return {"price": price, "date": day, "status": data.get("marketStatus"),
                "is_real_time": pd.get("isRealTime")}
    except (KeyError, TypeError, ValueError):
        return None


def reconcile_last_bar(raw: dict, symbol: str, offline: bool = False) -> dict:
    """장 마감(Closed) 상태이고 같은 날짜면 나스닥 공식 체결가로 마지막 종가를 보정."""
    q = fetch_nasdaq_quote(symbol, offline=offline)
    raw["quote_check"] = None
    if not q or not raw.get("dates"):
        return raw
    if str(q.get("status") or "").lower() != "closed":
        raw["quote_check"] = {"status": q.get("status"), "used": False}
        return raw
    if q.get("date") and q["date"] != raw["dates"][-1]:
        raw["quote_check"] = {"status": q.get("status"), "nasdaq_date": q.get("date"), "used": False}
        return raw
    prev = raw["closes"][-1]
    if q["price"] and prev and abs(q["price"] - prev) / q["price"] > 0.0005:
        raw["closes"][-1] = round(q["price"], 4)
        raw["quote_check"] = {"status": q.get("status"), "used": True,
                              "prev_close": round(prev, 4), "fixed": raw["closes"][-1],
                              "source": "Nasdaq official last sale"}
    else:
        raw["quote_check"] = {"status": q.get("status"), "used": False}
    return raw


# ----------------------------------------------------------------------------
# CNN Fear & Greed
# ----------------------------------------------------------------------------
def fetch_fear_greed(offline: bool = False) -> dict:
    fname = "cnn_fear_greed.json"
    raw = None
    if not offline:
        try:
            raw = http_get(FG_URL, headers={
                "Origin": "https://edition.cnn.com",
                "Referer": "https://edition.cnn.com/",
                "Sec-Fetch-Site": "cross-site",
                "Sec-Fetch-Mode": "cors",
                "Sec-Fetch-Dest": "empty",
            }, retries=2)
            write_cache(fname, raw)
        except RuntimeError as exc:
            print(f"  ! Fear&Greed 실패: {exc}", file=sys.stderr)
    if raw is None:
        raw = read_cache(fname)
        if raw is None:
            raise RuntimeError("Fear&Greed: 조회 실패, 캐시도 없음")
        print("  · Fear&Greed: 캐시 사용", file=sys.stderr)

    block = (json.loads(raw).get("fear_and_greed") or {})
    if "score" not in block:
        raise RuntimeError("Fear&Greed: score 없음")
    score = float(block["score"])
    rating = str(block.get("rating") or "").strip().lower()
    when = block.get("timestamp")
    asof = None
    if when:
        try:
            asof = dt.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone(ET).date().isoformat()
        except ValueError:
            asof = None
    return {
        "score": round(score, 1),
        "rating": rating,
        "rating_ko": FG_RATING_KO.get(rating, rating),
        "asof": asof,
        "prev_close": _opt_round(block.get("previous_close")),
        "prev_week": _opt_round(block.get("previous_1_week")),
        "prev_month": _opt_round(block.get("previous_1_month")),
        "prev_year": _opt_round(block.get("previous_1_year")),
    }


def fetch_fear_greed_history(offline: bool = False) -> list[dict]:
    fname = "cnn_fear_greed_history.json"
    raw = None
    if not offline:
        try:
            raw = http_get(FG_URL, headers={
                "Origin": "https://edition.cnn.com",
                "Referer": "https://edition.cnn.com/",
            }, retries=2)
            write_cache(fname, raw)
        except RuntimeError as exc:
            print(f"  ! Fear&Greed history 실패: {exc}", file=sys.stderr)
    if raw is None:
        raw = read_cache(fname) or read_cache("cnn_fear_greed.json")
    if raw is None:
        return []
    hist = ((json.loads(raw).get("fear_and_greed_historical") or {}).get("data")) or []
    out: dict[str, dict] = {}
    for row in hist:
        try:
            x = float(row["x"]) / 1000.0
            y = float(row["y"])
        except (KeyError, TypeError, ValueError):
            continue
        day = dt.datetime.fromtimestamp(x, ET).date().isoformat()
        out[day] = {"d": day, "v": round(y, 1),
                    "r": str(row.get("rating") or "").strip().lower()}
    return [out[k] for k in sorted(out)]


def _opt_round(v, nd=1):
    try:
        return round(float(v), nd)
    except (TypeError, ValueError):
        return None


# ----------------------------------------------------------------------------
# 계산
# ----------------------------------------------------------------------------
def rsi_wilder(closes: list[float], period: int = RSI_PERIOD) -> list[float | None]:
    """Wilder 평활 RSI. 결과는 closes와 같은 길이, 초기 period개는 None."""
    n = len(closes)
    out: list[float | None] = [None] * n
    if n <= period:
        return out
    gains = [max(closes[i] - closes[i - 1], 0.0) for i in range(1, n)]
    losses = [max(closes[i - 1] - closes[i], 0.0) for i in range(1, n)]
    avg_g = sum(gains[:period]) / period
    avg_l = sum(losses[:period]) / period

    def value(g: float, l: float) -> float:
        if l == 0:
            return 100.0 if g > 0 else 50.0
        rs = g / l
        return 100.0 - 100.0 / (1.0 + rs)

    out[period] = value(avg_g, avg_l)
    for i in range(period + 1, n):
        avg_g = (avg_g * (period - 1) + gains[i - 1]) / period
        avg_l = (avg_l * (period - 1) + losses[i - 1]) / period
        out[i] = value(avg_g, avg_l)
    return out


def rsi_state(rsi: float | None) -> tuple[str, str]:
    """(상태 코드, 한국어 라벨)"""
    if rsi is None:
        return "na", "계산 불가"
    if rsi >= 70:
        return "overbought", "과매수"
    if rsi >= 60:
        return "strong", "강세"
    if rsi <= 30:
        return "oversold", "과매도"
    if rsi <= 40:
        return "weak", "약세"
    return "neutral", "중립"


def build_series(sym: str, name: str, desc: str, color: str, raw: dict) -> dict:
    dates, closes = raw["dates"], raw["closes"]
    rsis = rsi_wilder(closes)
    last = closes[-1]
    prev = closes[-2] if len(closes) > 1 else last
    change_pct = (last / prev - 1.0) * 100.0 if prev else 0.0

    start_idx = max(0, len(closes) - WINDOW_SESSIONS)
    base = closes[start_idx]
    ret3m = (last / base - 1.0) * 100.0 if base else 0.0
    window_closes = closes[start_idx:]
    window_rsis = rsis[start_idx:]

    points = []
    for i in range(start_idx, len(closes)):
        points.append({
            "d": dates[i],
            "c": round(closes[i], 2),
            "r": (round(rsis[i], 1) if rsis[i] is not None else None),
            "p": round((closes[i] / base - 1.0) * 100.0, 2) if base else 0.0,
        })

    rsi_now = rsis[-1]
    code, label = rsi_state(rsi_now)
    return {
        "symbol": sym,
        "name": name,
        "desc": desc,
        "color": color,
        "last": round(last, 2),
        "prev_close": round(prev, 2),
        "change_pct": round(change_pct, 2),
        "ret3m": round(ret3m, 2),
        "ret3m_base_date": dates[start_idx],
        "ret3m_base_close": round(base, 2),
        "rsi": (round(rsi_now, 1) if rsi_now is not None else None),
        "rsi_state": code,
        "rsi_label": label,
        "high3m": round(max(window_closes), 2),
        "low3m": round(min(window_closes), 2),
        "from_high3m_pct": round((last / max(window_closes) - 1.0) * 100.0, 2),
        "volume": raw["volumes"][-1] if raw.get("volumes") else None,
        "market_state": raw["meta"].get("marketState"),
        "series": points,
        "rsi_series_first": round(window_rsis[0], 1) if window_rsis and window_rsis[0] is not None else None,
    }


# ----------------------------------------------------------------------------
# 조립
# ----------------------------------------------------------------------------
def build_payload(offline: bool = False) -> dict:
    now_kst = dt.datetime.now(KST)
    now_et = dt.datetime.now(ET)
    errors: list[str] = []

    etfs = []
    sources_used: dict[str, str] = {}
    for sym, name, desc, color in ETF_SYMBOLS:
        try:
            raw = fetch_daily(sym, offline=offline)
            raw = reconcile_last_bar(raw, sym, offline=offline)
            sources_used[sym] = raw.get("source", "?")
            item = build_series(sym, name, desc, color, raw)
            item["source"] = raw.get("source")
            item["quote_check"] = raw.get("quote_check")
            etfs.append(item)
            print(f"  ✓ {sym}: {etfs[-1]['last']} ({etfs[-1]['change_pct']:+.2f}%) "
                  f"RSI {etfs[-1]['rsi']} 3M {etfs[-1]['ret3m']:+.1f}% [{raw.get('source')}]")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{sym}: {exc}")
            print(f"  ✗ {sym}: {exc}", file=sys.stderr)

    vix = None
    try:
        raw = fetch_daily(VIX_SYMBOL, offline=offline)
        sources_used["^VIX"] = raw.get("source", "?")
        vix = build_series(VIX_SYMBOL, "VIX", "CBOE 변동성 지수", "#ef4444", raw)
        vix["symbol"] = "^VIX"
        vix["source"] = raw.get("source")
        print(f"  ✓ VIX: {vix['last']} ({vix['change_pct']:+.2f}%) RSI {vix['rsi']} [{raw.get('source')}]")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"VIX: {exc}")
        print(f"  ✗ VIX: {exc}", file=sys.stderr)

    fg = None
    fg_hist: list[dict] = []
    try:
        fg = fetch_fear_greed(offline=offline)
        print(f"  ✓ Fear&Greed: {fg['score']} ({fg['rating_ko']}) as of {fg['asof']}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Fear&Greed: {exc}")
        print(f"  ✗ Fear&Greed: {exc}", file=sys.stderr)
    try:
        fg_hist = fetch_fear_greed_history(offline=offline)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Fear&Greed history: {exc}")

    # 공포탐욕 최근 3개월 구간만 남기기 (달력 기준 92일)
    if fg_hist:
        cutoff = (dt.date.fromisoformat(fg_hist[-1]["d"]) - dt.timedelta(days=92)).isoformat()
        fg_hist = [p for p in fg_hist if p["d"] >= cutoff]
    if fg and not fg.get("asof") and fg_hist:
        fg["asof"] = fg_hist[-1]["d"]
    if fg and fg_hist:
        base = fg_hist[0]["v"]
        fg["base3m"] = round(base, 1)
        fg["change3m"] = round(fg["score"] - base, 1)
        fg["base3m_date"] = fg_hist[0]["d"]
    if fg and fg.get("prev_close") is not None:
        fg["change1d"] = round(fg["score"] - fg["prev_close"], 1)

    # 기준 거래일: ETF들의 마지막 일봉 날짜 중 최빈값(= 가장 흔한 최신일)
    asof_candidates = [e["series"][-1]["d"] for e in etfs]
    if vix:
        asof_candidates.append(vix["series"][-1]["d"])
    data_asof = max(asof_candidates) if asof_candidates else None

    payload = {
        "schema": 1,
        "generated_at_kst": now_kst.strftime("%Y-%m-%d %H:%M:%S"),
        "generated_at_et": now_et.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "data_asof": data_asof,
        "rsi_period": RSI_PERIOD,
        "window_sessions": WINDOW_SESSIONS,
        "fear_greed": fg,
        "fear_greed_history": fg_hist,
        "vix": vix,
        "etfs": etfs,
        "errors": errors,
        "sources_used": sources_used,
        "sources": [
            "Yahoo Finance chart API (query1.finance.yahoo.com/v8/finance/chart) - 일봉 종가",
            "stockanalysis.com 공개 JSON - 야후 차단 시 ETF 일봉 대체 출처",
            "CBOE 공식 VIX 일별 종가 (cdn.cboe.com) - 야후 차단 시 VIX 대체 출처",
            "Nasdaq 공식 마지막 체결가 (api.nasdaq.com) - 장 마감 후 마지막 봉 종가 검증",
            "CNN Fear & Greed (production.dataviz.cnn.io/index/fearandgreed/graphdata)",
        ],
        "method": {
            "rsi": f"{RSI_PERIOD}일 RSI, Wilder 평활 방식(일봉 종가 기준)",
            "ret3m": f"최근 {WINDOW_SESSIONS}거래일(기준일 포함) 종가 기준 누적 수익률",
            "fg_scale": "0=극단적 공포, 50=중립, 100=극단적 탐욕",
        },
    }
    return payload


def _inject_one(path: str, blob: str) -> int:
    with open(path, "r", encoding="utf-8") as fh:
        html = fh.read()
    pattern = re.compile(
        r'(<script id="market-data" type="application/json">)(.*?)(</script>)',
        re.S)
    if not pattern.search(html):
        raise RuntimeError(f"{os.path.basename(path)}에서 <script id=\"market-data\"> 블록을 찾지 못했습니다.")
    new_html = pattern.sub(lambda m: m.group(1) + "\n" + blob + "\n" + m.group(3), html, count=1)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(new_html)
    return len(new_html)


def inject_into_html(payload: dict) -> None:
    """data.json을 쓰고, index.html / market-dashboard.html의 내장 스냅샷을 같은 값으로 교체."""
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("</", "<\\/")
    with open(DATA_JSON_PATH, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"  → 저장: {DATA_JSON_PATH} ({os.path.getsize(DATA_JSON_PATH):,} bytes)")
    for target in HTML_TARGETS:
        if not os.path.exists(target):
            print(f"  · 건너뜀(없음): {os.path.basename(target)}")
            continue
        size = _inject_one(target, blob)
        print(f"  → 내장 스냅샷 교체: {os.path.basename(target)} ({size:,} bytes)")


def print_summary(payload: dict) -> None:
    print("\n=== 요약 ===")
    print(f"기준 거래일: {payload.get('data_asof')} / 생성: {payload['generated_at_kst']} KST")
    fg = payload.get("fear_greed")
    if fg:
        print(f"공포탐욕: {fg['score']} ({fg['rating_ko']}) as of {fg.get('asof')}")
    vix = payload.get("vix")
    if vix:
        print(f"VIX: {vix['last']} ({vix['change_pct']:+.2f}%) 3M {vix['ret3m']:+.1f}% RSI {vix['rsi']} ({vix['rsi_label']})")
    print(f"{'종목':6}{'현재가':>10}{'전일%':>9}{'3M%':>9}{'RSI':>7}  상태")
    for e in payload.get("etfs", []):
        print(f"{e['symbol']:6}{e['last']:>10.2f}{e['change_pct']:>9.2f}{e['ret3m']:>9.2f}"
              f"{str(e['rsi']):>7}  {e['rsi_label']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="시장 대시보드 데이터 갱신")
    ap.add_argument("--offline", action="store_true", help="캐시된 응답만 사용")
    ap.add_argument("--check", action="store_true", help="HTML에 쓰지 않고 수치만 출력")
    ap.add_argument("--no-inject", action="store_true", help="data.json만 저장")
    args = ap.parse_args()

    print(f"데이터 수집 시작 ({'offline' if args.offline else 'live'})")
    payload = build_payload(offline=args.offline)

    if not payload["etfs"] and not payload["vix"]:
        print("모든 지표 조회 실패 — HTML을 갱신하지 않습니다.", file=sys.stderr)
        print_summary(payload)
        return 1

    print_summary(payload)
    if args.check:
        return 0
    if args.no_inject:
        with open(DATA_JSON_PATH, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        print(f"  → 저장: {DATA_JSON_PATH} ({os.path.getsize(DATA_JSON_PATH):,} bytes) — HTML은 건드리지 않음")
    else:
        inject_into_html(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
