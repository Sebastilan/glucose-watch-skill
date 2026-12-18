#!/usr/bin/env python3
"""glucose-watch:读动态血糖仪导出的 CSV → 存本机 → 趋势与高低提醒 → 每周小结。
只提醒,不诊断,不给用药建议;最终听专业医生。纯标准库,数据只存本机。
用法见 SKILL.md。输出 JSON(--文本 则给中文一句话)。"""
import argparse, csv, json, os, sys, time, datetime as dt
from pathlib import Path

HOME = Path(os.environ.get("GLUCOSE_WATCH_HOME") or Path.home() / ".glucose-watch")
DB, CFG = HOME / "readings.jsonl", HOME / "limits.json"
MG = 18.0  # 1 mmol/L ≈ 18 mg/dL
TIME_KEYS = ("时间", "设备时间戳", "device timestamp", "timestamp", "time", "日期时间", "gmt")
VAL_KEYS = ("血糖", "mmol", "mmol/l", "历史血糖", "glucose", "glucose value", "历史血糖mmol/l", "mg/dl", "sensor glucose")
FORMATS = ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y/%m/%d %H:%M:%S",
           "%d-%m-%Y %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M")
NOTE = "这是提醒,不是诊断;不给用药建议,最终请听专业医生。"


def limits():
    try:
        d = json.loads(CFG.read_text()); return float(d["low"]), float(d["high"])
    except Exception:
        return 3.9, 10.0


def load():
    out = []
    if DB.exists():
        for ln in DB.read_text().splitlines():
            try: out.append(json.loads(ln))
            except ValueError: pass
    return sorted(out, key=lambda r: r["t"])


def store(rows):
    HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = DB.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    os.replace(tmp, DB)


def parse_time(s):
    s = s.strip()
    for f in FORMATS:
        try: return dt.datetime.strptime(s, f).timestamp()
        except ValueError: pass
    return None


def add(rows, t, v):
    if not 0.5 <= v <= 45: return False
    if any(abs(r["t"] - t) < 1 for r in rows): return False
    rows.append({"t": round(t, 1), "mmol": round(v, 2)}); return True


def cmd_import(a):
    p = Path(a.文件)
    txt = p.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    # 有些导出前几行是说明,找含时间列名的那一行当表头
    hi = next((i for i, ln in enumerate(txt[:20]) if any(k in ln.lower() for k in TIME_KEYS)), None)
    if hi is None: return {"ok": False, "why": "找不到含「时间/timestamp」的表头行,请先把 CSV 整理成两列:时间,血糖(mmol/L)"}
    rd = csv.DictReader(txt[hi:], delimiter="\t" if "\t" in txt[hi] else ",")
    names = rd.fieldnames or []
    tk = a.时间列 or next((n for n in names if n.strip().lower() in TIME_KEYS), None)
    vk = a.数值列 or next((n for n in names if any(k in n.strip().lower() for k in VAL_KEYS)), None)
    if not tk or not vk: return {"ok": False, "why": f"认不出列,表头是 {names};用 --时间列 --数值列 指定"}
    mg = a.单位 == "mgdl" or (a.单位 == "自动" and "mg" in vk.lower())
    rows, new, bad = load(), 0, 0
    for r in rd:
        t = parse_time(r.get(tk) or "")
        try: v = float((r.get(vk) or "").strip())
        except ValueError: v = None
        if t is None or v is None: bad += 1; continue
        new += add(rows, t, v / MG if mg else v)
    store(rows)
    return {"ok": True, "新增": new, "跳过": bad, "共": len(rows), "单位": "mg/dL→换算" if mg else "mmol/L", "说明": NOTE}


def cmd_add(a):
    rows = load(); t = parse_time(a.时间) if a.时间 else time.time()
    ok = t is not None and add(rows, t, a.数值 / MG if a.单位 == "mgdl" else a.数值)
    if ok: store(rows)
    return {"ok": bool(ok), "共": len(rows)}


def _now(a): return parse_time(a.现在) if getattr(a, "现在", None) else time.time()


def cmd_check(a):
    now, rows = _now(a), load()
    if not rows: return {"ok": False, "why": "还没有任何读数,先 导入 或 录入"}
    lo, hi = limits(); last = rows[-1]; ago = int((now - last["t"]) // 60)
    win = [r for r in rows if r["t"] >= now - 3 * 3600]
    out = {"ok": True, "最新": last["mmol"], "几分钟前": ago, "阈值": [lo, hi], "说明": NOTE}
    if ago > 60: out["提示"] = f"已 {ago} 分钟没有新读数,请检查仪器/导出是否中断"
    side = "低" if last["mmol"] < lo else "高" if last["mmol"] > hi else None
    out["提醒"] = None if side is None or ago > 10 else f"血糖 {last['mmol']:g},{'低于' if side=='低' else '高于'}{(lo if side=='低' else hi):g},请留意" + ("并按医生交代的办法处理" if side == "低" else "")
    ref = next((r for r in win if r["t"] >= last["t"] - 1800), None)
    if ref and ref is not last:
        d = round(last["mmol"] - ref["mmol"], 1)
        out["半小时变化"] = {"差": d, "方向": "平稳" if abs(d) < 0.5 else "上升" if d > 0 else "下降"}
    out["近3小时"] = {"n": len(win), "最低": min((r["mmol"] for r in win), default=None), "最高": max((r["mmol"] for r in win), default=None)}
    return out


def cmd_week(a):
    now, rows = _now(a), load()
    lo, hi = limits(); w = [r for r in rows if now - 7 * 86400 <= r["t"] <= now]
    if not w: return {"ok": False, "why": "近 7 天没有读数"}
    vs = [r["mmol"] for r in w]; n = len(vs)
    days = {}
    for r in w: days.setdefault(dt.datetime.fromtimestamp(r["t"]).strftime("%m-%d"), []).append(r["mmol"])
    return {"ok": True, "读数数": n, "平均": round(sum(vs) / n, 1), "最低": min(vs), "最高": max(vs),
            "在范围内占比%": round(100 * sum(lo <= v <= hi for v in vs) / n, 1),
            "偏低次数": sum(v < lo for v in vs), "偏高次数": sum(v > hi for v in vs),
            "每天": {d: {"n": len(x), "平均": round(sum(x) / len(x), 1), "最高": max(x), "最低": min(x)} for d, x in sorted(days.items())},
            "阈值": [lo, hi], "说明": NOTE + "小结只描述数据,不作结论。"}


def cmd_limits(a):
    HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
    if a.低 is not None or a.高 is not None:
        lo, hi = limits(); lo = a.低 if a.低 is not None else lo; hi = a.高 if a.高 is not None else hi
        CFG.write_text(json.dumps({"low": lo, "high": hi}))
    lo, hi = limits(); return {"ok": True, "低": lo, "高": hi, "说明": "阈值请按医生建议设置,缺省 3.9/10.0 仅为常见参考"}


def main():
    ap = argparse.ArgumentParser(description=__doc__); sp = ap.add_subparsers(dest="c", required=True)
    s = sp.add_parser("导入"); s.add_argument("文件"); s.add_argument("--时间列"); s.add_argument("--数值列"); s.add_argument("--单位", choices=["自动", "mmol", "mgdl"], default="自动"); s.set_defaults(f=cmd_import)
    s = sp.add_parser("录入"); s.add_argument("数值", type=float); s.add_argument("--时间"); s.add_argument("--单位", choices=["mmol", "mgdl"], default="mmol"); s.set_defaults(f=cmd_add)
    s = sp.add_parser("查"); s.add_argument("--现在"); s.set_defaults(f=cmd_check)
    s = sp.add_parser("周报"); s.add_argument("--现在"); s.set_defaults(f=cmd_week)
    s = sp.add_parser("阈值"); s.add_argument("--低", type=float); s.add_argument("--高", type=float); s.set_defaults(f=cmd_limits)
    a = ap.parse_args(); print(json.dumps(a.f(a), ensure_ascii=False, indent=1))


if __name__ == "__main__": main()
