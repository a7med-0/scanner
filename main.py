from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from data import get_candles, YF_MAP
from strategy import run_strategy

BASE = Path(__file__).resolve().parent
app = FastAPI(title="ماسح صفقات جدول جميل")
VALID_TFS = set(YF_MAP.keys())
MARKETS = {"us", "sa", "crypto"}


def scan_one(market, symbol, tf):
    try:
        t, o, h, l, c = get_candles(market, symbol, tf)
        return {"tf": tf, **run_strategy(t, o, h, l, c)}
    except Exception as e:
        return {"tf": tf, "error": str(e)[:120]}


@app.get("/api/scan")
def scan(market: str, symbols: str, tfs: str = "15m,1h,4h"):
    if market not in MARKETS:
        raise HTTPException(400, "سوق غير معروف")
    syms = [s.strip() for s in symbols.split(",") if s.strip()][:60]
    tf_list = [x for x in tfs.split(",") if x in VALID_TFS][:3]
    if not syms or not tf_list:
        raise HTTPException(400, "حدّد رموزاً وفريمات صحيحة")
    jobs = [(s, tf) for s in syms for tf in tf_list]
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(lambda j: scan_one(market, j[0], j[1]), jobs))
    out = {s: {} for s in syms}
    for (s, tf), r in zip(jobs, res):
        out[s][tf] = r
    return {"market": market, "tfs": tf_list, "rows": [{"symbol": s, "frames": out[s]} for s in syms]}


@app.get("/")
def index():
    return FileResponse(BASE / "index.html")
