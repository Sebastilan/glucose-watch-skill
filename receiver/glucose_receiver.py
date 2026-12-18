#!/usr/bin/env python3
"""glucose-receiver:本机接收手机「通知栏读数小 App」发来的血糖读数,存进与 glucose-watch 同一个时序库。
只用标准库;默认只听 127.0.0.1(手机要连须你显式给 --host,见 README 的网络提醒)。
POST /reading  头 X-Token: <口令>  体 JSON {"t":毫秒或秒时间戳,"raw":"通知原文","mmol":可选}
口令首次启动自动生成,存 $GLUCOSE_WATCH_HOME/receiver_token(0600);不登录任何厂商账号。"""
import argparse, json, os, re, secrets, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOME = Path(os.environ.get("GLUCOSE_WATCH_HOME") or Path.home() / ".glucose-watch")
DB, TOKEN = HOME / "readings.jsonl", HOME / "receiver_token"
MMOL = re.compile(r"(\d{1,2}(?:\.\d{1,2})?)\s*mmol", re.I)
MGDL = re.compile(r"(\d{2,3})\s*mg/dl", re.I)


def token():
    HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not TOKEN.exists():
        fd = os.open(TOKEN, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f: f.write(secrets.token_urlsafe(24))
    return TOKEN.read_text().strip()


def parse(d, now=None):
    """JSON → {t, mmol} 或 None(坏数据)。优先用 mmol 字段,否则从原文认 mmol/L 或 mg/dL。"""
    now = now or time.time()
    try: t = float(d["t"])
    except (KeyError, TypeError, ValueError): return None
    t = t / 1000 if t > 1e11 else t
    if not 0 < t <= now + 60: return None
    v = None
    try:
        if d.get("mmol") is not None: v = float(d["mmol"])
    except (TypeError, ValueError): v = None
    raw = str(d.get("raw") or "")
    if v is None:
        if m := MMOL.search(raw): v = float(m.group(1))
        elif m := MGDL.search(raw): v = round(float(m.group(1)) / 18.0, 1)
    if v is None or not 1.0 <= v <= 35: return None
    return {"t": round(t, 1), "mmol": round(v, 2)}


def save(rec):
    """追加一条(0.5 秒内同时刻去重);返回 True=新增。"""
    HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
    rows = []
    if DB.exists():
        for ln in DB.read_text().splitlines():
            try: rows.append(json.loads(ln))
            except ValueError: pass
    if any(abs(r["t"] - rec["t"]) < 1 for r in rows): return False
    rows = sorted(rows + [rec], key=lambda r: r["t"])
    tmp = DB.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f: f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    os.replace(tmp, DB)
    return True


class H(BaseHTTPRequestHandler):
    tok = ""
    def _send(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        if self.path != "/reading": return self._send(404, {"ok": False})
        if not secrets.compare_digest(self.headers.get("X-Token", ""), self.tok): return self._send(401, {"ok": False, "why": "口令不对"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 4096: raise ValueError
            d = json.loads(self.rfile.read(n))
        except (ValueError, TypeError): return self._send(400, {"ok": False, "why": "体不是合法小 JSON"})
        rec = parse(d)
        if rec is None: return self._send(200, {"ok": True, "存": False, "why": "没认出读数,已忽略"})
        self._send(200, {"ok": True, "存": save(rec)})
    def log_message(self, *a): pass   # 不记日志:不把读数写进任何日志


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--显示口令", action="store_true", help="只打印口令后退出(填到手机小 App 里)")
    a = ap.parse_args(); H.tok = token()
    if a.显示口令: print(H.tok); return
    print(f"监听 {a.host}:{a.port} · 数据 {DB} · 口令见 {TOKEN}", file=sys.stderr)
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()


if __name__ == "__main__": main()
