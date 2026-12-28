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
import csv
import datetime as dt
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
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

# 화면은 두 개입니다.
#   1) 지인 공유용(공개):  index.html + data.json            → PUBLIC_SYMBOLS (원래 구성, 개인 정보 없음)
#   2) 내 전용(숨은 주소): my-e9i7uz/index.html + data.json  → MY_SYMBOLS (내 보유 종목)
MY_DIR = os.path.join(ROOT, "my-e9i7uz")
MY_INDEX_PATH = os.path.join(MY_DIR, "index.html")
MY_DATA_JSON_PATH = os.path.join(MY_DIR, "data.json")

PUBLIC_SYMBOLS = [
    dict(sym="QQQ",  name="QQQ",  desc="나스닥100 (Invesco QQQ Trust)",            market="US", kind="etf", group="market", account="", color="#3b82f6"),
    dict(sym="QLD",  name="QLD",  desc="나스닥100 2배 (ProShares Ultra QQQ)",       market="US", kind="etf", group="market", account="", color="#8b5cf6"),
    dict(sym="TQQQ", name="TQQQ", desc="나스닥100 3배 (ProShares UltraPro QQQ)",    market="US", kind="etf", group="market", account="", color="#ec4899"),
    dict(sym="SOXL", name="SOXL", desc="반도체 3배 (Direxion Daily Semi Bull 3X)",  market="US", kind="etf", group="market", account="", color="#f59e0b"),
    dict(sym="SOXX", name="SOXX", desc="반도체 (iShares Semiconductor ETF)",        market="US", kind="etf", group="market", account="", color="#10b981"),
]

# 내 전용 화면의 종목
#   group : market(시장 기준) / us(내 미국 종목) / kr(내 한국 종목)
#   market: US(달러, stockanalysis·나스닥) / KR(원화, 네이버 금융)
#   kind  : etf / stock  (미국은 조회 주소가 달라서 구분)
#   ※ 보유 수량·평단은 여기 넣지 않습니다. 휴대폰 앱에서 입력하면 그 휴대폰에만 저장됩니다.
MY_SYMBOLS = [
    # ---- 시장 기준 ----
    dict(sym="QQQ",  name="QQQ",  desc="나스닥100 (Invesco QQQ Trust)",            market="US", kind="etf",   group="market", account="",        color="#3b82f6"),
    dict(sym="TQQQ", name="TQQQ", desc="나스닥100 3배 (ProShares UltraPro QQQ)",    market="US", kind="etf",   group="market", account="",        color="#ec4899"),
    dict(sym="SOXX", name="SOXX", desc="반도체 (iShares Semiconductor ETF)",        market="US", kind="etf",   group="market", account="",        color="#10b981"),
    # ---- 내 미국 종목 ----
    dict(sym="SOXL", name="SOXL", desc="반도체 3배 (Direxion Daily Semi Bull 3X)",  market="US", kind="etf",   group="us", account="삼성·토스",     color="#f59e0b"),
    dict(sym="LAES", name="LAES", desc="실SQ(SEALSQ) — 보안반도체·양자내성암호",     market="US", kind="stock", group="us", account="삼성",          color="#06b6d4"),
    dict(sym="TSLL", name="TSLL", desc="테슬라 2배 (Direxion Daily TSLA Bull 2X)",  market="US", kind="etf",   group="us", account="해외계좌",      color="#ef4444"),
    dict(sym="IONQ", name="IONQ", desc="아이온큐 — 양자컴퓨터",                      market="US", kind="stock", group="us", account="토스 모으기",   color="#a855f7"),
    dict(sym="GEV",  name="GEV",  desc="GE 버노바 — 전력·가스터빈",                  market="US", kind="stock", group="us", account="토스 모으기",   color="#14b8a6"),
    dict(sym="GRID", name="GRID", desc="전력망 인프라 ETF (First Trust)",           market="US", kind="etf",   group="us", account="토스 모으기",   color="#84cc16"),
    dict(sym="QQQM", name="QQQM", desc="나스닥100 (Invesco QQQM)",                  market="US", kind="etf",   group="us", account="토스 모으기",   color="#60a5fa"),
    dict(sym="SGOV", name="SGOV", desc="미국 초단기국채 0~3개월 (iShares)",          market="US", kind="etf",   group="us", account="토스 모으기",   color="#94a3b8"),
    dict(sym="SPYI", name="SPYI", desc="S&P500 월배당 커버드콜 (NEOS)",              market="US", kind="etf",   group="us", account="토스 모으기",   color="#fb923c"),
    dict(sym="JEPQ", name="JEPQ", desc="나스닥 월배당 커버드콜 (JPMorgan)",          market="US", kind="etf",   group="us", account="토스 모으기",   color="#0ea5e9"),
    dict(sym="KNG",  name="KNG",  desc="배당귀족 커버드콜 (FT Vest)",                market="US", kind="etf",   group="us", account="토스 모으기",   color="#e879f9"),
    dict(sym="SPCX", name="SPCX", desc="스페이스X — 로켓·스타링크 위성통신 (2026년 6월 상장)", market="US", kind="stock", group="us", account="", color="#64748b"),
    # ---- 내 한국 종목 (종목코드) ----
    dict(sym="005380", name="현대차",          desc="현대자동차 (005380)",                                market="KR", kind="stock", group="kr", account="삼성증권·카카오페이증권", color="#2563eb"),
    dict(sym="454910", name="두산로보틱스",     desc="두산로보틱스 (454910)",                              market="KR", kind="stock", group="kr", account="종합계좌", color="#db2777"),
    dict(sym="005935", name="삼성전자우",       desc="삼성전자 우선주 (005935)",                           market="KR", kind="stock", group="kr", account="카카오페이증권", color="#475569"),
    dict(sym="480040", name="ACE 미국반도체CC", desc="ACE 미국반도체데일리타겟커버드콜(합성) (480040)",     market="KR", kind="etf",   group="kr", account="ISA",      color="#f59e0b"),
    dict(sym="490590", name="RISE 미국AI CC",   desc="RISE 미국AI밸류체인데일리고정커버드콜 (490590)",       market="KR", kind="etf",   group="kr", account="ISA",      color="#8b5cf6"),
    dict(sym="472150", name="TIGER 배당CC",     desc="TIGER 배당커버드콜액티브 (472150)",                    market="KR", kind="etf",   group="kr", account="연금저축", color="#22c55e"),
    dict(sym="0177R0", name="TIGER 반도체CC",   desc="TIGER 반도체TOP10커버드콜액티브 (0177R0)",            market="KR", kind="etf",   group="kr", account="연금저축", color="#f97316"),
    dict(sym="486290", name="TIGER 나스닥CC",   desc="TIGER 미국나스닥100타겟데일리커버드콜 (486290)",      market="KR", kind="etf",   group="kr", account="연금저축", color="#38bdf8"),
    # moa_from: 이 날짜부터 모으기 시작 (그 전에 '매일 ○원'을 적어 둬도 이날부터 계산)
    dict(sym="458730", name="TIGER 미국배당",   desc="TIGER 미국배당다우존스 (458730) · SCHD와 같은 지수 · 2027년부터 모으기", market="KR", kind="etf", group="kr", account="연금저축", color="#0d9488", moa_from="2027-01-01"),
]
# 지인용 '⭐ 내 종목 담기' 목록 — catalog.csv(사람이 고치는 목록) → catalog.json(화면이 읽는 시세)
#   지인마다 고른 종목·수량·평단은 각자 휴대폰에만 저장되고, 여기에는 '고를 수 있는 종목'만 있습니다.
#   종목이 많아서 매번 다 조회하지 않고, 장중 약 1시간마다 + 장 마감 뒤 한 번만 새로 받습니다.
CATALOG_CSV_PATH = os.path.join(ROOT, "catalog.csv")
CATALOG_JSON_PATH = os.path.join(ROOT, "catalog.json")
CATALOG_REFRESH_MIN = 50       # 장중 이 시간(분)이 지나면 다시 조회
CATALOG_WORKERS = 6            # 동시에 조회하는 개수 (너무 많으면 조회처가 막을 수 있음)
# 시장별 (시간대, 장 시작 분, 마감 뒤 '최종 갱신' 분) — 최종 갱신 시각이 지나면 그날 종가로 한 번 더 받음
CATALOG_SESSIONS = {
    "US": (ET, 9 * 60 + 30, 16 * 60 + 40),
    "KR": (KST, 9 * 60, 15 * 60 + 50),
}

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
             timeout: int = 25, encoding: str = "utf-8") -> str:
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
                return resp.read().decode(encoding, "replace")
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
_YAHOO_BLOCKED = False   # 한 번 429(요청 과다)를 받으면 이번 실행에서는 야후를 건너뜀


def fetch_yahoo_daily(symbol: str, rng: str = "6mo", offline: bool = False) -> dict:
    """{'symbol','meta','dates':[date iso],'closes':[float],'volumes':[...]}"""
    global _YAHOO_BLOCKED
    fname = "yahoo_" + re.sub(r"[^A-Za-z0-9]+", "_", symbol) + f".json"
    raw = None
    if not offline and not _YAHOO_BLOCKED:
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
                if "429" in str(exc):
                    _YAHOO_BLOCKED = True
                    print("  · 야후가 요청을 막아 이번 실행에서는 대체 출처만 씁니다", file=sys.stderr)
                    break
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
def fetch_stockanalysis_daily(symbol: str, rng: str = "6M", offline: bool = False,
                              kind: str = "etf") -> dict:
    """stockanalysis.com 공개 JSON (ETF는 /e/, 개별주는 /s/ 일봉). 응답은 최신순 정렬."""
    path = "s" if kind == "stock" else "e"
    fname = f"sa_{path}_" + re.sub(r"[^A-Za-z0-9]+", "_", symbol) + ".json"
    raw = None
    if not offline:
        url = (f"https://stockanalysis.com/api/symbol/{path}/{urllib.parse.quote(symbol)}"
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


def fetch_naver_daily(code: str, count: int = 150, offline: bool = False) -> dict:
    """네이버 금융 차트 일봉 (한국 주식·ETF). 응답: <item data="YYYYMMDD|시가|고가|저가|종가|거래량" />
    장중에는 마지막 줄이 오늘 현재가입니다."""
    fname = "naver_" + re.sub(r"[^A-Za-z0-9]+", "_", code) + ".xml"
    raw = None
    if not offline:
        url = (f"https://fchart.stock.naver.com/sise.nhn?symbol={urllib.parse.quote(code)}"
               f"&timeframe=day&count={count}&requestType=0")
        try:
            # 네이버 차트 응답은 EUC-KR(한글 종목 이름) → cp949로 읽어야 이름이 깨지지 않음
            raw = http_get(url, headers={"Referer": "https://finance.naver.com/", "Accept": "*/*"},
                           retries=2, timeout=20, encoding="cp949")
            write_cache(fname, raw)
        except RuntimeError as exc:
            print(f"  ! {code} 네이버 실패: {exc}", file=sys.stderr)
    if raw is None:
        raw = read_cache(fname)
        if raw is None:
            raise RuntimeError(f"{code}: 네이버 조회 실패, 캐시 없음")
        print(f"  · {code}: 네이버 캐시 사용", file=sys.stderr)

    rows = re.findall(r'data="(\d{8})\|([^|"]*)\|([^|"]*)\|([^|"]*)\|([^|"]*)\|([^"]*)"', raw)
    dates, cvals, vvals = [], [], []
    for d8, _o, _h, _l, c, v in rows:
        try:
            close = float(c)
        except ValueError:
            continue
        if close <= 0:
            continue
        dates.append(f"{d8[:4]}-{d8[4:6]}-{d8[6:]}")
        cvals.append(close)
        try:
            vvals.append(int(float(v or 0)))
        except ValueError:
            vvals.append(0)
    if len(cvals) < 20:
        raise RuntimeError(f"{code}: 네이버 일봉 부족({len(cvals)}개)")
    m_name = re.search(r'<chartdata[^>]*\bname="([^"]*)"', raw)
    return {
        "symbol": code,
        "meta": {"currency": "KRW", "exchange": "KRX",
                 "regularMarketPrice": cvals[-1], "previousClose": cvals[-2],
                 "regularMarketTime": None, "marketState": None,
                 "name": (html.unescape(m_name.group(1)).strip() if m_name else None)},
        "dates": dates, "closes": cvals, "volumes": vvals,
        "source": "네이버 금융 (fchart.stock.naver.com)",
    }


def fetch_usdkrw(offline: bool = False) -> dict | None:
    """원/달러 환율(참고용). 네이버 → Frankfurter(유럽중앙은행 고시) → open.er-api 순서."""
    if offline:
        raw = read_cache("fx_usdkrw.json")
        return json.loads(raw) if raw else None
    # 1) 네이버 차트 (서울 외환시장 기준) — 되면 가장 실제에 가까움
    try:
        raw = http_get("https://fchart.stock.naver.com/sise.nhn?symbol=FX_USDKRW&timeframe=day&count=5&requestType=0",
                       headers={"Referer": "https://finance.naver.com/", "Accept": "*/*"}, retries=1, timeout=15)
        rows = re.findall(r'data="(\d{8})\|([^|"]*)\|([^|"]*)\|([^|"]*)\|([^|"]*)\|', raw)
        if rows:
            d8, _o, _h, _l, c = rows[-1]
            rate = float(c)
            if 500 < rate < 3000:
                out = {"usdkrw": round(rate, 2), "asof": f"{d8[:4]}-{d8[4:6]}-{d8[6:]}",
                       "source": "네이버 금융 (서울 외환시장)"}
                write_cache("fx_usdkrw.json", json.dumps(out))
                return out
    except Exception as exc:  # noqa: BLE001
        print(f"  ! 환율 네이버 실패: {exc}", file=sys.stderr)
    # 2) 유럽중앙은행 고시 환율 / 3) open.er-api
    for url, label in (
        ("https://api.frankfurter.dev/v1/latest?base=USD&symbols=KRW", "Frankfurter (유럽중앙은행 고시)"),
        ("https://api.frankfurter.app/latest?from=USD&to=KRW", "Frankfurter (유럽중앙은행 고시)"),
        ("https://open.er-api.com/v6/latest/USD", "open.er-api.com"),
    ):
        try:
            j = json.loads(http_get(url, retries=1, timeout=15))
            rate = float(j["rates"]["KRW"])
            day = j.get("date")
            if not day and j.get("time_last_update_unix"):
                day = dt.datetime.fromtimestamp(int(j["time_last_update_unix"]), KST).date().isoformat()
            out = {"usdkrw": round(rate, 2), "asof": day, "source": label}
            write_cache("fx_usdkrw.json", json.dumps(out))
            return out
        except Exception as exc:  # noqa: BLE001
            print(f"  ! 환율 {label} 실패: {exc}", file=sys.stderr)
    return None


def fetch_usdkrw_history(offline: bool = False, days: int = 130) -> list[dict]:
    """최근 몇 달 원/달러 환율(유럽중앙은행 고시, 거래일별) — 주식 모으기 자동 반영 계산용(참고)."""
    if offline:
        raw = read_cache("fx_usdkrw_hist.json")
        return json.loads(raw) if raw else []
    start = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    for url in (f"https://api.frankfurter.dev/v1/{start}..?base=USD&symbols=KRW",
                f"https://api.frankfurter.app/{start}..?from=USD&to=KRW"):
        try:
            j = json.loads(http_get(url, retries=1, timeout=20))
            rates = j.get("rates") or {}
            out = [{"d": d, "v": round(float(v["KRW"]), 2)}
                   for d, v in sorted(rates.items()) if isinstance(v, dict) and v.get("KRW")]
            if len(out) >= 10:
                write_cache("fx_usdkrw_hist.json", json.dumps(out))
                return out
        except Exception as exc:  # noqa: BLE001
            print(f"  ! 환율 기록 실패({url.split('/')[2]}): {exc}", file=sys.stderr)
    return []


def fetch_daily(symbol: str, offline: bool = False, market: str = "US", kind: str = "etf") -> dict:
    """야후 → 대체 출처 순서로 일봉 확보. 실패는 예외로 올린다."""
    errors = []
    if market == "KR":
        try:
            return fetch_naver_daily(symbol, offline=offline)
        except Exception as exc:  # noqa: BLE001
            errors.append(str(exc))
        try:
            data = fetch_yahoo_daily(symbol + ".KS", offline=offline)
            data["source"] = "Yahoo Finance"
            return data
        except Exception as exc:  # noqa: BLE001
            errors.append(str(exc))
        raise RuntimeError(" | ".join(errors))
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
            return fetch_stockanalysis_daily(symbol, offline=offline, kind=kind)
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


_NASDAQ_FAILS = [0]   # 연속 2번 응답이 없으면 이번 실행에서는 더 묻지 않음 (종목마다 20초씩 기다리지 않게)


def fetch_nasdaq_quote(symbol: str, offline: bool = False, kind: str = "etf"):
    """{'price','date','status','is_real_time'} 또는 None. 실패는 조용히 무시."""
    if symbol.startswith("^"):
        return None
    fname = "nasdaq_" + re.sub(r"[^A-Za-z0-9]+", "_", symbol) + ".json"
    raw = None
    if not offline and _NASDAQ_FAILS[0] < 2:
        assetclass = "stocks" if kind == "stock" else "etf"
        url = (f"https://api.nasdaq.com/api/quote/{urllib.parse.quote(symbol)}"
               f"/info?assetclass={assetclass}")
        try:
            raw = http_get(url, headers={"Accept": "application/json",
                                         "Referer": "https://www.nasdaq.com/"},
                           retries=1, timeout=10)
            write_cache(fname, raw)
            _NASDAQ_FAILS[0] = 0
        except RuntimeError as exc:
            _NASDAQ_FAILS[0] += 1
            print(f"  ! {symbol} Nasdaq 확인 실패 (시세는 그대로 사용): {str(exc)[-60:]}", file=sys.stderr)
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


def reconcile_last_bar(raw: dict, symbol: str, offline: bool = False, kind: str = "etf") -> dict:
    """장 마감(Closed) 상태이고 같은 날짜면 나스닥 공식 체결가로 마지막 종가를 보정."""
    q = fetch_nasdaq_quote(symbol, offline=offline, kind=kind)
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


def _px(v: float, market: str):
    """가격 반올림: 한국(원)은 정수, 미국(달러)은 소수 둘째 자리 (5달러 미만은 셋째 자리)."""
    if market == "KR":
        return int(round(v))
    return round(v, 3 if abs(v) < 5 else 2)


def build_series(spec: dict, raw: dict) -> dict:
    market = spec.get("market", "US")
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
            "c": _px(closes[i], market),
            "r": (round(rsis[i], 1) if rsis[i] is not None else None),
            "p": round((closes[i] / base - 1.0) * 100.0, 2) if base else 0.0,
        })

    rsi_now = rsis[-1]
    code, label = rsi_state(rsi_now)
    return {
        "symbol": spec["sym"],
        "name": spec.get("name", spec["sym"]),
        "desc": spec.get("desc", ""),
        "color": spec.get("color", "#4f8cff"),
        "market": market,
        "currency": "KRW" if market == "KR" else "USD",
        "kind": spec.get("kind", "etf"),
        "group": spec.get("group", "market"),
        "account": spec.get("account", ""),
        **({"moa_from": spec["moa_from"]} if spec.get("moa_from") else {}),
        "asof": dates[-1],
        "last": _px(last, market),
        "prev_close": _px(prev, market),
        "change_pct": round(change_pct, 2),
        "ret3m": round(ret3m, 2),
        "ret3m_base_date": dates[start_idx],
        "ret3m_base_close": _px(base, market),
        "rsi": (round(rsi_now, 1) if rsi_now is not None else None),
        "rsi_state": code,
        "rsi_label": label,
        "high3m": _px(max(window_closes), market),
        "low3m": _px(min(window_closes), market),
        "from_high3m_pct": round((last / max(window_closes) - 1.0) * 100.0, 2),
        "volume": raw["volumes"][-1] if raw.get("volumes") else None,
        "market_state": raw["meta"].get("marketState"),
        "series": points,
        "rsi_series_first": round(window_rsis[0], 1) if window_rsis and window_rsis[0] is not None else None,
    }


# ----------------------------------------------------------------------------
# 조립
# ----------------------------------------------------------------------------
def _read_prev(path: str) -> tuple[dict, dict | None]:
    """지난번 data.json — 이번에 어떤 종목 조회가 실패하면 직전 값을 대신 보여 주기 위해."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            old = json.load(fh)
        return {e.get("symbol"): e for e in (old.get("etfs") or []) if e.get("symbol")}, old.get("fx")
    except Exception:  # noqa: BLE001 - 첫 실행이거나 형식이 달라도 괜찮음
        return {}, None


def _items_for(specs: list[dict], raws: dict, fail: dict, prev_items: dict) -> tuple[list, list, dict]:
    items, errors, used = [], [], {}
    for spec in specs:
        sym = spec["sym"]
        raw = raws.get(sym)
        if raw is not None:
            item = build_series(spec, raw)
            item["source"] = raw.get("source")
            item["quote_check"] = raw.get("quote_check")
            items.append(item)
            used[sym] = raw.get("source", "?")
            continue
        errors.append(f"{spec['name']}: {fail.get(sym, '조회 실패')}")
        old_item = prev_items.get(sym)
        if old_item and old_item.get("series"):
            # 직전 값으로 대신 표시 (화면에 '직전 값' 표시)
            old_item = dict(old_item)
            old_item.update({k: spec[k] for k in ("name", "desc", "color", "account", "group")})
            old_item["stale"] = True
            items.append(old_item)
    return items, errors, used


def build_payloads(offline: bool = False) -> tuple[dict, dict, dict]:
    """(지인 공유용 공개 payload, 내 전용 payload, 이번에 받은 일봉들)을 만든다. 같은 종목은 한 번만 조회."""
    now_kst = dt.datetime.now(KST)
    now_et = dt.datetime.now(ET)
    common_errors: list[str] = []

    # ---- 종목 일봉: 두 화면의 종목을 합쳐 한 번씩만 조회 ----
    specs_by_sym: dict[str, dict] = {}
    for spec in PUBLIC_SYMBOLS + MY_SYMBOLS:
        specs_by_sym.setdefault(spec["sym"], spec)
    raws: dict[str, dict] = {}
    fail: dict[str, str] = {}
    for sym, spec in specs_by_sym.items():
        try:
            raw = fetch_daily(sym, offline=offline, market=spec["market"], kind=spec["kind"])
            if spec["market"] == "US":
                raw = reconcile_last_bar(raw, sym, offline=offline, kind=spec["kind"])
            raws[sym] = raw
            last = raw["closes"][-1]
            print(f"  ✓ {sym} {spec['name']}: {last:,.2f} [{raw.get('source')}]")
        except Exception as exc:  # noqa: BLE001
            fail[sym] = str(exc)
            print(f"  ✗ {sym}: {exc}", file=sys.stderr)

    # ---- 공통 지표: VIX · 공포탐욕 · 환율 ----
    vix = None
    vix_source = None
    try:
        raw = fetch_daily(VIX_SYMBOL, offline=offline)
        vix_source = raw.get("source", "?")
        vix = build_series(dict(sym=VIX_SYMBOL, name="VIX", desc="CBOE 변동성 지수", color="#ef4444",
                                market="US", kind="index", group="vix"), raw)
        vix["symbol"] = "^VIX"
        vix["source"] = raw.get("source")
        print(f"  ✓ VIX: {vix['last']} ({vix['change_pct']:+.2f}%) RSI {vix['rsi']} [{raw.get('source')}]")
    except Exception as exc:  # noqa: BLE001
        common_errors.append(f"VIX: {exc}")
        print(f"  ✗ VIX: {exc}", file=sys.stderr)

    fg = None
    fg_hist: list[dict] = []
    try:
        fg = fetch_fear_greed(offline=offline)
        print(f"  ✓ Fear&Greed: {fg['score']} ({fg['rating_ko']}) as of {fg['asof']}")
    except Exception as exc:  # noqa: BLE001
        common_errors.append(f"Fear&Greed: {exc}")
        print(f"  ✗ Fear&Greed: {exc}", file=sys.stderr)
    try:
        fg_hist = fetch_fear_greed_history(offline=offline)
    except Exception as exc:  # noqa: BLE001
        common_errors.append(f"Fear&Greed history: {exc}")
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

    def make(specs: list[dict], prev_path: str, with_fx: bool, sources: list[str]) -> dict:
        prev_items, prev_fx = _read_prev(prev_path)
        items, errors, used = _items_for(specs, raws, fail, prev_items)
        if vix_source:
            used["^VIX"] = vix_source
        fx = None
        fx_hist: list[dict] = []
        if with_fx:
            fx = FX_CACHE.get("fx")
            if fx is None:
                errors.append("환율: 조회 실패")
                if prev_fx:
                    fx = dict(prev_fx, stale=True)
            fx_hist = FX_CACHE.get("hist") or []
            if not fx_hist:   # 실패하면 지난번 기록을 그대로 씀
                try:
                    with open(prev_path, "r", encoding="utf-8") as fh:
                        fx_hist = json.load(fh).get("fx_hist") or []
                except Exception:  # noqa: BLE001
                    fx_hist = []
        # 기준 거래일: 미국 종목·VIX의 마지막 일봉 날짜 중 가장 최근 / 한국은 따로
        us_dates = [e["series"][-1]["d"] for e in items if e.get("market", "US") == "US"]
        if vix:
            us_dates.append(vix["series"][-1]["d"])
        kr_dates = [e["series"][-1]["d"] for e in items if e.get("market") == "KR"]
        return {
            "schema": 2,
            "generated_at_kst": now_kst.strftime("%Y-%m-%d %H:%M:%S"),
            "generated_at_et": now_et.strftime("%Y-%m-%d %H:%M:%S %Z"),
            "data_asof": max(us_dates) if us_dates else None,
            "kr_asof": max(kr_dates) if kr_dates else None,
            "rsi_period": RSI_PERIOD,
            "window_sessions": WINDOW_SESSIONS,
            "fx": fx,
            **({"fx_hist": fx_hist} if with_fx else {}),
            "fear_greed": fg,
            "fear_greed_history": fg_hist,
            "vix": vix,
            "etfs": items,
            "errors": errors + common_errors,
            "sources_used": used,
            "sources": sources,
            "method": {
                "rsi": f"{RSI_PERIOD}일 RSI, Wilder 평활 방식(일봉 종가 기준)",
                "ret3m": f"최근 {WINDOW_SESSIONS}거래일(기준일 포함) 종가 기준 누적 수익률",
                "fg_scale": "0=극단적 공포, 50=중립, 100=극단적 탐욕",
            },
        }

    base_sources = [
        "Yahoo Finance chart API (query1.finance.yahoo.com/v8/finance/chart) - 일봉 종가",
        "stockanalysis.com 공개 JSON - 야후 차단 시 미국 ETF·주식 일봉 대체 출처",
        "CBOE 공식 VIX 일별 종가 (cdn.cboe.com) - 야후 차단 시 VIX 대체 출처",
        "Nasdaq 공식 마지막 체결가 (api.nasdaq.com) - 장 마감 후 마지막 봉 종가 검증",
        "CNN Fear & Greed (production.dataviz.cnn.io/index/fearandgreed/graphdata)",
    ]
    # 환율: 내 전용 화면과, 지인용 화면의 '내 종목'(미국 종목 원화 환산·모으기 추정)에 씀
    FX_CACHE: dict = {}
    fx = fetch_usdkrw(offline=offline)
    FX_CACHE["fx"] = fx
    if fx:
        print(f"  ✓ 환율: {fx['usdkrw']}원 ({fx.get('asof')}) [{fx.get('source')}]")
    FX_CACHE["hist"] = fetch_usdkrw_history(offline=offline)
    if FX_CACHE["hist"]:
        h = FX_CACHE["hist"]
        print(f"  ✓ 환율 기록: {len(h)}일 ({h[0]['d']} ~ {h[-1]['d']})")
    fx_sources = [
        "네이버 금융 차트 (fchart.stock.naver.com) - 한국 주식·ETF 일봉",
        "원/달러 환율 - 네이버 금융 또는 Frankfurter(유럽중앙은행 고시) (참고용)",
    ]
    public = make(PUBLIC_SYMBOLS, DATA_JSON_PATH, True, base_sources + fx_sources)
    mine = make(MY_SYMBOLS, MY_DATA_JSON_PATH, True, base_sources + fx_sources)
    return public, mine, raws


# ----------------------------------------------------------------------------
# 지인용 '⭐ 내 종목 담기' 목록 (catalog.csv → catalog.json)
# ----------------------------------------------------------------------------
_US_SYM = re.compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")
_KR_SYM = re.compile(r"^[0-9][0-9A-Z]{5}$")


def load_catalog_specs(path: str = CATALOG_CSV_PATH) -> list[dict]:
    """catalog.csv → 종목 목록. 잘못된 줄은 건너뛰고 이유를 로그에 남긴다."""
    if not os.path.exists(path):
        return []
    market_syms = {s["sym"] for s in PUBLIC_SYMBOLS}
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        lines = [ln for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]
    specs, seen = [], set()
    for row in csv.reader(lines):
        row = [c.strip() for c in row]
        if not row or row[0] in ("시장", "market"):
            continue
        market = row[0].upper()
        sym = (row[1] if len(row) > 1 else "").upper()
        ok_sym = (_US_SYM if market == "US" else _KR_SYM).match(sym) if market in ("US", "KR") else None
        if not ok_sym:
            print(f"  ! catalog.csv: 시장/코드가 올바르지 않아 건너뜀 → {','.join(row)}", file=sys.stderr)
            continue
        if sym in market_syms:
            continue   # 시장 기준(QQQ 등)은 data.json에 이미 있음
        if (market, sym) in seen:
            print(f"  ! catalog.csv: 중복 건너뜀 → {market},{sym}", file=sys.stderr)
            continue
        seen.add((market, sym))
        kind = (row[4].lower() if len(row) > 4 else "") or "stock"
        if kind not in ("etf", "stock"):
            kind = "stock"
        name = (row[2] if len(row) > 2 else "") or sym
        specs.append(dict(sym=sym, name=name, desc=(row[3] if len(row) > 3 else "") or name,
                          market=market, kind=kind, group=("kr" if market == "KR" else "us"),
                          account="", color="", alias=(row[5] if len(row) > 5 else "")))
    return specs


def _parse_iso(s) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(str(s))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def _last_final_mark(now_utc: dt.datetime, tz, final_min: int) -> dt.datetime:
    """가장 최근 평일의 '마감 뒤 최종 갱신' 시각."""
    local = now_utc.astimezone(tz)
    mark = local.replace(hour=final_min // 60, minute=final_min % 60, second=0, microsecond=0)
    if mark > local:
        mark -= dt.timedelta(days=1)
    while mark.weekday() >= 5:
        mark -= dt.timedelta(days=1)
    return mark


def catalog_due_markets(refreshed: dict, now_utc: dt.datetime, force: bool = False) -> set:
    """이번 실행에서 목록 종목을 새로 받을 시장: 처음 / 마감 뒤 최종 갱신 전 / 장중 50분 경과."""
    due = set()
    for m, (tz, open_min, final_min) in CATALOG_SESSIONS.items():
        last = _parse_iso((refreshed or {}).get(m))
        if force or last is None or last < _last_final_mark(now_utc, tz, final_min):
            due.add(m)
            continue
        local = now_utc.astimezone(tz)
        t = local.hour * 60 + local.minute
        if (local.weekday() < 5 and open_min <= t <= final_min
                and now_utc - last >= dt.timedelta(minutes=CATALOG_REFRESH_MIN)):
            due.add(m)
    return due


def _catalog_fetch(spec: dict, offline: bool):
    """(일봉, 실제 종류, 오류). 미국은 종류(etf/stock)를 잘못 적었어도 반대쪽으로 한 번 더 시도."""
    sym, market, kind = spec["sym"], spec["market"], spec["kind"]
    try:
        return fetch_daily(sym, offline=offline, market=market, kind=kind), kind, None
    except Exception as exc:  # noqa: BLE001
        err = str(exc)
    if market == "US":
        other = "stock" if kind == "etf" else "etf"
        try:
            return fetch_stockanalysis_daily(sym, offline=offline, kind=other), other, None
        except Exception as exc:  # noqa: BLE001
            err += " | " + str(exc)
    return None, kind, err


def _norm_name(s: str) -> str:
    s = re.sub(r"\([0-9A-Z]{6}\)\s*$", "", str(s or ""))
    return re.sub(r"[\s()·\-_.]", "", s).upper()


def _cat_item(spec: dict, raw: dict, kind: str) -> dict:
    item = build_series(dict(spec, kind=kind), raw)
    pts = item["series"]
    desc = spec["desc"]
    real = (raw.get("meta") or {}).get("name")
    if spec["market"] == "KR" and real:
        desc = f"{real} ({spec['sym']})"     # 한국은 네이버의 정식 이름을 설명으로
    out = {"s": spec["sym"], "n": spec["name"], "de": desc, "m": spec["market"], "k": kind}
    if spec.get("alias"):
        out["al"] = spec["alias"]
    out["d"] = [p["d"] for p in pts]
    out["c"] = [p["c"] for p in pts]
    out["r"] = [p["r"] for p in pts]
    return out


def _cat_unpack(j: dict) -> dict:
    """catalog.json → {코드: 항목(날짜 목록 포함)}"""
    axis = j.get("axis") or {}
    out = {}
    for it in j.get("items") or []:
        it = dict(it)
        n = len(it.get("c") or [])
        if not it.get("d"):
            ax = axis.get(it.get("m")) or []
            it["d"] = ax[len(ax) - n:] if n and len(ax) >= n else []
        if it.get("s") and n and len(it["d"]) == n:
            out[it["s"]] = it
    return out


def _cat_pack(items: list[dict]) -> tuple[dict, list[dict]]:
    """시장마다 공통 날짜 축을 하나 두고, 그 축과 같은 종목은 날짜 목록을 생략해 파일을 작게."""
    axis = {}
    for m in ("US", "KR"):
        cands = [it["d"] for it in items if it.get("m") == m and it.get("d")]
        if cands:
            axis[m] = max(cands, key=lambda d: (d[-1], len(d)))
    packed = []
    for it in items:
        p = dict(it)
        ax, d = axis.get(it.get("m")), it.get("d") or []
        if ax and d and len(d) <= len(ax) and ax[len(ax) - len(d):] == d:
            p.pop("d", None)
        packed.append(p)
    return axis, packed


def build_catalog(main_raws: dict, offline: bool = False, force: bool = False,
                  now_utc: dt.datetime | None = None) -> dict | None:
    specs = load_catalog_specs()
    if not specs:
        return None
    now_utc = now_utc or dt.datetime.now(dt.timezone.utc)
    prev: dict = {}
    try:
        with open(CATALOG_JSON_PATH, "r", encoding="utf-8") as fh:
            prev = json.load(fh) or {}
    except Exception:  # noqa: BLE001 - 처음이거나 깨졌으면 새로 만듦
        prev = {}
    prev_items = _cat_unpack(prev) if prev else {}
    prev_err = prev.get("errors") if isinstance(prev.get("errors"), dict) else {}
    prev_missing = set(prev.get("missing") or [])
    refreshed = dict(prev.get("refreshed") or {})
    due = catalog_due_markets(refreshed, now_utc, force=force)
    # 새로 받을 종목: 그 시장 차례인 종목 + 목록에 새로 추가된 종목(조회에 실패했던 종목은 그 시장 차례에만 다시 시도)
    todo = [s for s in specs if s["market"] in due
            or (s["sym"] not in prev_items and s["sym"] not in prev_missing)]
    print(f"\n지인용 종목 목록: {len(specs)}개 · 이번에 새로 받을 시장 {sorted(due) or '없음'} · 조회 {len(todo)}개")

    got: dict = {}
    fail: dict = {}
    need = []
    for s in todo:   # 이번 실행에서 이미 받은 종목(두 화면과 겹치는 종목)은 다시 조회하지 않음
        r = main_raws.get(s["sym"])
        if r is not None:
            got[s["sym"]] = (r, s["kind"])
        else:
            need.append(s)
    us = [s for s in need if s["market"] == "US"]
    kr = [s for s in need if s["market"] == "KR"]
    mixed = []
    for i in range(max(len(us), len(kr))):   # 미국·한국을 번갈아 → 한 조회처에 몰리지 않게
        mixed += ([us[i]] if i < len(us) else []) + ([kr[i]] if i < len(kr) else [])
    t0 = time.time()
    if mixed:
        with ThreadPoolExecutor(max_workers=CATALOG_WORKERS) as ex:
            for spec, (raw, kind, err) in zip(mixed, ex.map(lambda s: _catalog_fetch(s, offline), mixed)):
                if raw is not None:
                    got[spec["sym"]] = (raw, kind)
                    if kind != spec["kind"]:
                        print(f"  ! {spec['sym']}: catalog.csv 종류 '{spec['kind']}' → 실제 '{kind}'로 받음 (목록 고치기 권장)")
                else:
                    fail[spec["sym"]] = err or "조회 실패"
        print(f"  · 목록 조회 {len(mixed)}개 {time.time() - t0:.1f}초")

    items, errors = [], {}
    n_new = n_keep = n_stale = 0
    for s in specs:
        sym = s["sym"]
        if sym in got:
            raw, kind = got[sym]
            try:
                it = _cat_item(s, raw, kind)
                real = (raw.get("meta") or {}).get("name")
                if s["market"] == "KR" and real and _norm_name(real) != _norm_name(s["desc"]):
                    print(f"  ? 이름 확인 {sym}: 목록 '{s['desc']}' / 네이버 '{real}'")
                items.append(it)
                n_new += 1
                continue
            except Exception as exc:  # noqa: BLE001
                fail[sym] = str(exc)
        old = prev_items.get(sym)
        if old:
            old = dict(old)
            old["n"] = s["name"]
            if s.get("alias"):
                old["al"] = s["alias"]
            else:
                old.pop("al", None)
            if sym in fail:
                old["st"] = 1
                n_stale += 1
            else:
                n_keep += 1
            items.append(old)
        if sym in fail:
            errors[sym] = f"{s['name']}: {fail[sym][:160]}"
            print(f"  ✗ 목록 {sym} {s['name']}: {fail[sym][:160]}", file=sys.stderr)
        elif sym not in got and sym in prev_err:
            errors[sym] = prev_err[sym]          # 이번에는 시도하지 않음 → 지난 오류 유지
    fetched = bool(todo)
    for m in due:
        refreshed[m] = now_utc.isoformat(timespec="seconds")
    have = {it["s"] for it in items}
    missing = [s["sym"] for s in specs if s["sym"] not in have]
    axis, packed = _cat_pack(items)
    print(f"  ✓ 목록 종목: 새 값 {n_new} · 그대로 {n_keep} · 직전 값 {n_stale} · 빠짐 {len(missing)}"
          + (f" ({', '.join(missing)})" if missing else ""))
    return {
        "schema": 1,
        "generated_at_kst": (now_utc.astimezone(KST).strftime("%Y-%m-%d %H:%M:%S") if fetched
                             else prev.get("generated_at_kst")),
        "refreshed": refreshed,
        "note": "지인용 '내 종목 담기' 목록 시세. 장중 약 1시간마다 + 장 마감 뒤 한 번 갱신. 개인 정보 없음.",
        "count": len(packed),
        "axis": axis,
        "errors": errors,
        "missing": missing,
        "items": packed,
    }


def write_catalog(cat: dict, path: str = CATALOG_JSON_PATH) -> bool:
    """한 종목당 한 줄 — 바뀐 종목만 눈에 보이게. 내용이 같으면 파일을 건드리지 않음."""
    head = {k: v for k, v in cat.items() if k != "items"}
    text = json.dumps(head, ensure_ascii=False, separators=(",", ":"))[:-1]
    text += ',"items":[\n' + ",\n".join(json.dumps(it, ensure_ascii=False, separators=(",", ":"))
                                        for it in cat["items"]) + "\n]}\n"
    try:
        with open(path, "r", encoding="utf-8") as fh:
            if fh.read() == text:
                print("  · catalog.json 변경 없음")
                return False
    except OSError:
        pass
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"  → 저장: {os.path.relpath(path, ROOT)} ({len(text.encode('utf-8')):,} bytes, {cat['count']}개)")
    return True


# ----------------------------------------------------------------------------
# 내 전용 화면 '🔍 종목 분석' 자료 (공시·실적·빚·현금 등) → my-e9i7uz/fund.json
#   하루에 한 번(시장마다 장 마감 뒤)만 새로 받음. 공개된 기업 정보만 있고 개인 정보는 없음.
# ----------------------------------------------------------------------------
FUND_JSON_PATH = os.path.join(MY_DIR, "fund.json")
FUND_BUDGET_SEC = 90
_UNIT = {"T": 1e12, "B": 1e9, "M": 1e6, "K": 1e3}


def _fnum(v):
    """'1,862,545' / '14.42B' / '+47.2%' / '$0.70' / '11.39배' → 숫자. 없으면 None."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    m = re.match(r"^\s*([+-]?)\$?(-?[\d,]*\.?\d+)\s*((?:[TBMK](?![A-Za-z]))?)", str(v or ""))
    if not m:
        return None
    try:
        x = float(m.group(2).replace(",", "")) * _UNIT.get(m.group(3), 1)
    except ValueError:
        return None
    return -x if m.group(1) == "-" else x


def _svelte(text: str) -> list[dict]:
    """stockanalysis.com __data.json(번호로 서로 가리키는 압축 형식) → 보통 dict 목록"""
    def hyd(a, i, depth=0):
        if not isinstance(i, int) or i < 0 or i >= len(a) or depth > 12:
            return None
        v = a[i]
        if isinstance(v, dict):
            return {k: hyd(a, j, depth + 1) for k, j in v.items()}
        if isinstance(v, list):
            return [hyd(a, j, depth + 1) for j in v]
        return v
    out = []
    for nd in json.loads(text).get("nodes") or []:
        if nd and nd.get("data"):
            d = hyd(nd["data"], 0)
            if isinstance(d, dict):
                out.append(d)
    return out


def _sa_page(path: str) -> dict:
    merged: dict = {}
    for d in _svelte(http_get(f"https://stockanalysis.com/{path}/__data.json",
                              headers={"Accept": "application/json"}, retries=2, timeout=20)):
        merged.update(d)
    return merged


def _iso(s):
    for f in ("%b %d, %Y", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(str(s), f).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None


def _clean(d: dict) -> dict:
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items() if v not in (None, "", [], {})}


def _fund_us(sym: str, kind: str) -> dict:
    low = sym.lower()
    ov = _sa_page(("etf/" if kind == "etf" else "stocks/") + low)
    info = ov.get("info") or {}
    q = info.get("quote") or {}
    tbl = {r.get("t"): r.get("v") for r in ov.get("infoTable") or [] if isinstance(r, dict)}
    dy = re.search(r"\(([\d.]+)%\)", str(ov.get("dividend") or ""))
    out = {"h52": q.get("h52"), "l52": q.get("l52"), "beta": _fnum(ov.get("beta")), "dy": float(dy.group(1)) if dy else None,
           "exd": _iso(ov.get("exDividendDate") or ov.get("exDivDate")), "per": _fnum(ov.get("peRatio"))}
    if kind == "etf":
        ht = ov.get("holdingsTable") or {}
        out.update(aum=_fnum(ov.get("aum")), fee=_fnum(ov.get("expenseRatio")), freq=ov.get("payoutFrequency"),
                   idx=tbl.get("Index Tracked"), iss=tbl.get("Provider"), nh=_fnum(ov.get("holdings")),
                   hold=[[h.get("n"), h.get("as")] for h in (ht.get("top10") and ht.get("holdings") or ht.get("holdings") or [])[:5]
                         if isinstance(h, dict) and h.get("n")], top10=_fnum(ht.get("top10")))
        return _clean(out)
    st: dict = {}
    for sec in _sa_page(f"stocks/{low}/statistics").values():
        if isinstance(sec, dict) and isinstance(sec.get("data"), list):
            for r in sec["data"]:
                if isinstance(r, dict) and r.get("id"):
                    v = _fnum(r.get("hover"))
                    st[r["id"]] = v if v is not None else _fnum(r.get("value"))
    tg = re.match(r"([\d.,]+)", str(ov.get("target") or ""))
    out.update(mc=st.get("marketcap") or _fnum(ov.get("marketCap")), fper=_fnum(ov.get("forwardPE")), pbr=st.get("pb"), psr=st.get("ps"),
               rev=st.get("revenue"), op=st.get("opinc"), ni=st.get("netinc"), rg=_fnum(ov.get("revenueGrowth")), roe=st.get("roe"),
               cash=st.get("totalcash"), debt=st.get("debt"), ncash=st.get("netcash"), de=st.get("debtEquity"), cr=st.get("currentRatio"),
               icov=st.get("interestCoverage"), dil=st.get("sharesgrowthyoy"), short=st.get("shortFloat"), ch1y=st.get("ch1y"),
               an=ov.get("analysts") if ov.get("analysts") != "n/a" else None, tg=_fnum(tg.group(1)) if tg else None,
               ed=_iso(ov.get("earningsDate")), sec=tbl.get("Sector"),
               y=[{"p": str(r.get("year")), "r": r.get("revenue"), "n": r.get("earnings")} for r in (ov.get("financialChart") or [])[-4:] if isinstance(r, dict)])
    try:
        ev = _sa_page(f"filings/{info.get('filingsLinkSymbol') or sym}").get("events") or []
        out["dis"] = [{"d": e[1], "t": e[0], "k": [x[1] for x in (e[2] or []) if isinstance(x, list) and len(x) > 1]}
                      for e in ev[:5] if isinstance(e, list) and len(e) > 2]
    except Exception:  # noqa: BLE001 - 공시 목록이 없는 종목(외국 기업 등)
        pass
    return _clean(out)


def _nv(path: str):
    return json.loads(http_get(f"https://m.stock.naver.com/api/stock/{path}",
                               headers={"Referer": "https://m.stock.naver.com/", "Accept": "application/json"}, retries=2, timeout=20))


def _nv_fin(code: str, period: str) -> list[dict]:
    fi = _nv(f"{code}/finance/{period}").get("financeInfo") or {}
    rows = {r.get("title"): r.get("columns") or {} for r in fi.get("rowList") or []}
    out = []
    for t in fi.get("trTitleList") or []:
        k = t.get("key")
        g = lambda n: _fnum((rows.get(n) or {}).get(k, {}).get("value"))  # noqa: E731,B023
        out.append(_clean({"p": k, "e": 1 if t.get("isConsensus") == "Y" else None, "r": g("매출액"), "o": g("영업이익"), "n": g("당기순이익"),
                           "opm": g("영업이익률"), "roe": g("ROE"), "dr": g("부채비율"), "qr": g("당좌비율")}))
    return out


def _fund_kr(code: str, kind: str) -> dict:
    j = _nv(f"{code}/integration")
    ti: dict = {}
    for r in j.get("totalInfos") or []:
        ti[r.get("code")] = r.get("value")
    g = lambda *ks: next((x for x in (_fnum(ti.get(k)) for k in ks) if x is not None), None)  # noqa: E731
    out = {"h52": g("highPriceOf52WeeksAdjusted", "highPriceOf52Weeks"), "l52": g("lowPriceOf52WeeksAdjusted", "lowPriceOf52Weeks")}
    deals = (j.get("dealTrendInfos") or [])[:5]
    if deals:
        s = lambda k: sum(_fnum(d.get(k)) or 0 for d in deals)  # noqa: E731
        out["flow"] = {"n": len(deals), "f": s("foreignerPureBuyQuant"), "o": s("organPureBuyQuant"), "i": s("individualPureBuyQuant")}
    if j.get("stockEndType") == "etf" or kind == "etf":
        k = j.get("etfKeyIndicator") or {}
        out.update(aumt=k.get("totalNav") or k.get("marketValue"), fee=_fnum(k.get("totalFee")), dy=_fnum(k.get("dividendYieldTtm")),
                   idx=ti.get("etfBaseIdx"), iss=k.get("issuerName"), r1m=_fnum(k.get("returnRate1m")), r3m=_fnum(k.get("returnRate3m")),
                   r1y=_fnum(k.get("returnRate1y")))
        return _clean(out)
    out.update(mct=ti.get("marketValue"), per=g("per"), fper=g("cnsPer"), pbr=g("pbr"), dy=g("dividendYieldRatio"), fr=g("foreignRate"),
               rp=[{"d": r.get("wdt"), "b": r.get("bnm"), "t": r.get("tit")} for r in (j.get("researches") or [])[:3]])
    base = code
    y = _nv_fin(base, "annual")
    if not y and code[-1] != "0":     # 우선주는 본주(보통주)의 실적·공시를 씀
        base = code[:5] + "0"
        y = _nv_fin(base, "annual")
        out["base"] = base
    out["y"], out["q"] = y, _nv_fin(base, "quarter")
    if code[-1] != "0":               # 우선주는 공시가 본주(보통주) 이름으로 올라옴
        base = code[:5] + "0"
    out["dis"] = [{"d": str(d.get("datetime"))[:10], "t": re.sub(r"^.{1,30}?\((?:주|유)\)\s*|^\(주\)\S+\s*", "", str(d.get("title") or ""))}
                  for d in _nv(f"{base}/disclosure?page=1&pageSize=6")]
    return _clean(out)


def _fund_div(sym: str, market: str, kind: str) -> list:
    """최근 배당 [[배당락일, 지급일, 1주당 금액], ...] 최신순. 없으면 빈 목록."""
    path = f"quote/krx/{sym}" if market == "KR" else ("etf/" if kind == "etf" else "stocks/") + sym.lower()
    out = []
    for h in _sa_page(path + "/dividend").get("history") or []:
        amt = _fnum((h or {}).get("amt"))
        ex = _iso((h or {}).get("dt"))
        if ex and amt:
            out.append([ex, _iso(h.get("pay")) or ex, amt])
    return sorted(out, reverse=True)[:14]


def build_fund(offline: bool = False, force: bool = False, now_utc: dt.datetime | None = None) -> dict | None:
    if offline or not os.path.isdir(MY_DIR):
        return None
    now_utc = now_utc or dt.datetime.now(dt.timezone.utc)
    try:
        with open(FUND_JSON_PATH, "r", encoding="utf-8") as fh:
            prev = json.load(fh) or {}
    except Exception:  # noqa: BLE001
        prev = {}
    specs: dict = {}
    for s in list(MY_SYMBOLS) + load_catalog_specs():
        specs.setdefault(s["sym"], (s["market"], s["kind"]))
    refreshed = dict(prev.get("refreshed") or {})
    due = set()
    for m, (tz, _o, final_min) in CATALOG_SESSIONS.items():
        last = _parse_iso(refreshed.get(m))
        if force or last is None or last < _last_final_mark(now_utc, tz, final_min):
            due.add(m)
    items = {k: v for k, v in (prev.get("items") or {}).items() if k in specs}
    missing = set(prev.get("missing") or [])
    today = now_utc.astimezone(KST).strftime("%Y-%m-%d")
    # 지난 실행에서 시간이 모자라 남은 종목부터 이어서 (오늘 이미 받은 것은 건너뜀)
    todo = [k for k, (m, _) in specs.items()
            if (m in due and (force or items.get(k, {}).get("u") != today)) or (k not in items and k not in missing)]
    if not todo and not due:
        return None
    todo.sort(key=lambda k: items.get(k, {}).get("u", ""))

    t0, ok, skipped = time.time(), 0, set()

    def one(sym):
        m, kind = specs[sym]
        if time.time() - t0 > FUND_BUDGET_SEC:   # 조회처가 느린 날에도 시세 갱신이 늦어지지 않게
            return sym, None, "SKIP"
        try:
            it = _fund_kr(sym, kind) if m == "KR" else _fund_us(sym, kind)
            try:
                it["dv"] = _fund_div(sym, m, it.get("k") or kind)
            except Exception as exc:  # noqa: BLE001 - 배당이 없는 종목은 페이지가 없을 수 있음
                it["dv"] = (items.get(sym) or {}).get("dv") or []
                if "404" not in str(exc):
                    print(f"  ! 배당 {sym}: {str(exc)[-80:]}", file=sys.stderr)
            it["u"] = today
            return sym, it, None
        except Exception as exc:  # noqa: BLE001
            return sym, None, str(exc)[:140]
    with ThreadPoolExecutor(max_workers=CATALOG_WORKERS) as ex:
        for sym, it, err in ex.map(one, todo):
            if it:
                items[sym] = it
                ok += 1
            elif err == "SKIP":
                skipped.add(specs[sym][0])
            else:
                print(f"  ✗ 분석 자료 {sym}: {err}", file=sys.stderr)
    for m in due - skipped:                      # 남은 종목이 있는 시장은 다음 실행에서 이어서 받음
        refreshed[m] = now_utc.isoformat(timespec="seconds")
    miss = sorted(k for k in specs if k not in items)
    print(f"  · 배당 기록 있는 종목 {sum(1 for v in items.values() if v.get('dv'))}개 · 내 종목 중 없음: "
          + (", ".join(s["name"] for s in MY_SYMBOLS if not (items.get(s["sym"]) or {}).get("dv")) or "-"))
    print(f"\n종목 분석 자료: {ok}/{len(todo)}개 새로 받음 ({time.time() - t0:.0f}초) · 없음 {miss or '-'}")
    return {"schema": 1, "refreshed": refreshed, "missing": miss, "items": {k: items[k] for k in sorted(items)}}


def write_fund(f: dict) -> None:
    head = json.dumps({k: v for k, v in f.items() if k != "items"}, ensure_ascii=False, separators=(",", ":"))[:-1]
    body = ",\n".join(json.dumps(k) + ":" + json.dumps(v, ensure_ascii=False, separators=(",", ":")) for k, v in f["items"].items())
    with open(FUND_JSON_PATH, "w", encoding="utf-8") as fh:
        fh.write(head + ',"items":{\n' + body + "\n}}\n")
    print(f"  → 저장: {os.path.relpath(FUND_JSON_PATH, ROOT)} ({os.path.getsize(FUND_JSON_PATH):,} bytes)")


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


def write_outputs(payload: dict, json_path: str, html_targets: list[str], inject: bool = True) -> None:
    """data.json을 쓰고, 해당 페이지의 내장 스냅샷을 같은 값으로 교체."""
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"  → 저장: {os.path.relpath(json_path, ROOT)} ({os.path.getsize(json_path):,} bytes)")
    if not inject:
        return
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    for target in html_targets:
        if not os.path.exists(target):
            print(f"  · 건너뜀(없음): {os.path.relpath(target, ROOT)}")
            continue
        size = _inject_one(target, blob)
        print(f"  → 내장 스냅샷 교체: {os.path.relpath(target, ROOT)} ({size:,} bytes)")


def print_summary(payload: dict, title: str = "") -> None:
    print(f"\n=== 요약{(' — ' + title) if title else ''} ===")
    print(f"미국 기준일: {payload.get('data_asof')} / 생성: {payload['generated_at_kst']} KST")
    if payload.get("kr_asof"):
        print(f"한국 기준일: {payload['kr_asof']}")
    fg = payload.get("fear_greed")
    if fg:
        print(f"공포탐욕: {fg['score']} ({fg['rating_ko']}) as of {fg.get('asof')}")
    vix = payload.get("vix")
    if vix:
        print(f"VIX: {vix['last']} ({vix['change_pct']:+.2f}%) 3M {vix['ret3m']:+.1f}% RSI {vix['rsi']} ({vix['rsi_label']})")
    fx = payload.get("fx")
    if fx:
        print(f"환율: {fx.get('usdkrw')}원 ({fx.get('asof')}) [{fx.get('source')}]")
    print(f"{'종목':8}{'현재가':>12}{'전일%':>9}{'3M%':>9}{'RSI':>7}  상태")
    for e in payload.get("etfs", []):
        last = e['last']
        last_s = f"{last:,.0f}" if e.get('market') == 'KR' else f"{last:,.2f}"
        stale = " (직전 값)" if e.get("stale") else ""
        print(f"{e['symbol']:8}{last_s:>12}{e['change_pct']:>9.2f}{e['ret3m']:>9.2f}"
              f"{str(e['rsi']):>7}  {e['rsi_label']} {e.get('name', '')}{stale}")


def main() -> int:
    ap = argparse.ArgumentParser(description="시장 대시보드 데이터 갱신 (지인 공유용 + 내 전용)")
    ap.add_argument("--offline", action="store_true", help="캐시된 응답만 사용")
    ap.add_argument("--check", action="store_true", help="파일에 쓰지 않고 수치만 출력")
    ap.add_argument("--no-inject", action="store_true", help="data.json만 저장 (HTML 내장 스냅샷은 그대로)")
    ap.add_argument("--catalog-force", action="store_true", help="지인용 종목 목록을 시간과 관계없이 지금 모두 다시 조회")
    ap.add_argument("--no-catalog", action="store_true", help="지인용 종목 목록(catalog.json)은 건너뜀")
    args = ap.parse_args()

    print(f"데이터 수집 시작 ({'offline' if args.offline else 'live'})")
    public, mine, raws = build_payloads(offline=args.offline)
    cat = None
    if not args.no_catalog:
        try:
            cat = build_catalog(raws, offline=args.offline, force=args.catalog_force)
        except Exception as exc:  # noqa: BLE001 - 목록이 실패해도 두 화면은 그대로 갱신
            print(f"  ✗ 지인용 종목 목록 실패: {exc}", file=sys.stderr)

    if not public["etfs"] and not mine["etfs"] and not public["vix"]:
        print("모든 지표 조회 실패 — 파일을 갱신하지 않습니다.", file=sys.stderr)
        print_summary(public, "지인 공유용")
        return 1

    print_summary(public, "지인 공유용")
    if os.path.isdir(MY_DIR):
        print_summary(mine, "내 전용")
    if args.check:
        return 0
    write_outputs(public, DATA_JSON_PATH, HTML_TARGETS, inject=not args.no_inject)
    if os.path.isdir(MY_DIR):
        write_outputs(mine, MY_DATA_JSON_PATH, [MY_INDEX_PATH], inject=not args.no_inject)
    if cat:
        write_catalog(cat)
    if not args.no_catalog:
        try:
            fund = build_fund(offline=args.offline, force=args.catalog_force)
            if fund:
                write_fund(fund)
        except Exception as exc:  # noqa: BLE001 - 분석 자료가 실패해도 시세는 그대로 갱신
            print(f"  ✗ 종목 분석 자료 실패: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
