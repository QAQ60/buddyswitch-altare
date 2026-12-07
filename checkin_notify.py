#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
签到推送监控 —— 同时监控 WorkBuddy / Trae / Qoder 三套签到台账，有新结果就推 webhook。

三套台账互不相通：
  WorkBuddy: GET /api/checkin/logs        → [{result, amount, ts, accountId}]
  Trae:      GET /api/trae/checkin/status → {summary:{results:[{name,ok,action,delta,message,time}]}}
  Qoder:     GET /api/qoder/checkin/status → 同 Trae 形状

推送内容：签到成功（+积分）和失败（限流/错误）都推，用 key 去重。
设备密钥/推送配置：notify.conf（每轮重读，改完自动生效）。
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(BASE, "notify.state")
CONF = os.path.join(BASE, "notify.conf")
HOST = "http://127.0.0.1:26342"
POLL_SEC = 60

SOURCES = [
    ("WorkBuddy", "/api/checkin/logs"),
    ("Trae", "/api/trae/checkin/status"),
    ("Qoder", "/api/qoder/checkin/status"),
]


def log(msg):
    print("[%s] %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg), flush=True)


def load_conf():
    cfg = {}
    if not os.path.exists(CONF):
        return cfg
    with open(CONF, encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if not ln or ln.startswith("#") or "=" not in ln:
                continue
            k, v = ln.split("=", 1)
            cfg[k.strip().upper()] = v.strip()
    return cfg


def get_json(path):
    req = urllib.request.Request(HOST + path)
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", "bs-notify/2.0")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def collect():
    """统一返回 [(key, platform, name, ok, delta, message)]。只收最近 15 分钟内的记录。"""
    import datetime
    out = []
    now = time.time()
    recent = lambda ts: isinstance(ts, (int, float)) and now - (ts / 1000 if ts > 1e12 else ts) <= 900
    # WorkBuddy
    try:
        d = get_json("/api/checkin/logs")
        for r in (d.get("logs") or []):
            res = r.get("result")
            if res not in ("success", "failed", "error"):
                continue  # already 每次检查都变，忽略
            if not recent(r.get("ts")):
                continue  # 历史记录不推
            key = "wb|%s|%s" % (r.get("ts"), res)
            out.append((key, "WorkBuddy", r.get("email") or str(r.get("accountId", ""))[:8],
                        res == "success", r.get("amount"), res if res != "success" else "签到成功"))
    except Exception as e:
        log("WorkBuddy 台账失败: %s" % e)
    # Trae
    try:
        d = get_json("/api/trae/checkin/status")
        summary = d.get("summary") or {}
        tm = summary.get("time") or ""
        # ISO 时间转 epoch 判断是否最近
        trae_recent = True
        try:
            dt = datetime.datetime.fromisoformat(tm.replace("Z", "+00:00"))
            trae_recent = (now - dt.timestamp()) <= 900
        except Exception:
            trae_recent = True  # 解析不了就靠 state 去重
        if trae_recent:
            for r in (summary.get("results") or []):
                ok = bool(r.get("ok"))
                action = r.get("action") or ""
                if action and action not in ("claim_ok", "checkin", "fail", "already"):
                    continue
                if action == "already":
                    continue
                key = "trae|%s|%s|%s" % (tm, r.get("userId"), action)
                out.append((key, "Trae", r.get("name") or str(r.get("userId", ""))[:8],
                            ok, r.get("delta"), r.get("message") or action))
    except Exception as e:
        log("Trae 台账失败: %s" % e)
    # Qoder: 用 logs 台账（entries），不是 status
    try:
        d = get_json("/api/qoder/checkin/logs?scope=qoder-cn")
        for r in (d.get("entries") or []):
            res = r.get("result") or r.get("status") or ""
            if res not in ("success", "failed", "error", "ok", "claim_ok"):
                continue
            rt = r.get("ts") or r.get("time")
            if rt and not recent(rt if isinstance(rt, (int, float)) else 0):
                continue
            ok = res in ("success", "ok", "claim_ok")
            tm = r.get("time") or r.get("ts") or ""
            key = "qoder|%s|%s|%s" % (tm, r.get("userId") or r.get("accountId"), res)
            out.append((key, "Qoder", r.get("name") or str(r.get("userId") or "")[:8],
                        ok, r.get("delta") or r.get("amount"), r.get("message") or res))
    except Exception as e:
        log("Qoder 台账失败: %s" % e)
    return out


def get_url(url, timeout=20):
    with urllib.request.urlopen(urllib.request.Request(url), timeout=timeout) as r:
        return r.status


def post_json(url, payload, timeout=20):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Content-Type", "application/json; charset=utf-8")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status


def push(title, body, cfg):
    ok = 0
    bark = (cfg.get("BARK_URL") or "").rstrip("/")
    if bark:
        try:
            url = "%s/%s/%s?group=buddy-switch" % (
                bark, urllib.parse.quote(title), urllib.parse.quote(body))
            ok += 1 if get_url(url) < 400 else 0
        except Exception as e:
            log("Bark 失败: %s" % e)
    sc = cfg.get("SERVERCHAN_KEY") or ""
    if sc:
        try:
            data = urllib.parse.urlencode({"title": title, "desp": body}).encode()
            req = urllib.request.Request("https://sctapi.ftqq.com/%s.send" % sc,
                                         data=data, method="POST")
            with urllib.request.urlopen(req, timeout=20) as r:
                ok += 1 if r.status < 400 else 0
        except Exception as e:
            log("Server酱 失败: %s" % e)
    topic = cfg.get("NTFY_TOPIC") or ""
    if topic:
        try:
            host = (cfg.get("NTFY_HOST") or "https://ntfy.sh").rstrip("/")
            req = urllib.request.Request(host + "/" + topic, data=body.encode("utf-8"), method="POST")
            req.add_header("Title", urllib.parse.quote(title))
            with urllib.request.urlopen(req, timeout=20) as r:
                ok += 1 if r.status < 400 else 0
        except Exception as e:
            log("ntfy 失败: %s" % e)
    wh = cfg.get("WEBHOOK_URL") or ""
    if wh:
        try:
            ok += 1 if post_json(wh, {"title": title, "text": body, "source": "buddy-switch"}) < 400 else 0
        except Exception as e:
            log("webhook 失败: %s" % e)
    return ok


def main():
    seen = set()
    if os.path.exists(STATE):
        try:
            seen = set(json.load(open(STATE, encoding="utf-8")))
        except Exception as e:
            log("读取 state 失败: %s" % e)
    first = not os.path.exists(STATE)
    log("监控启动（3套台账）已登记 %d 条%s" % (len(seen), "（首次不推历史）" if first else ""))
    while True:
        cfg = load_conf()
        rows = collect()
        all_keys = {r[0] for r in rows}
        if first:
            seen |= all_keys
            try:
                json.dump(sorted(seen), open(STATE, "w", encoding="utf-8"))
            except Exception as e:
                log("写 state 失败: %s" % e)
            first = False
        else:
            fresh = [r for r in rows if r[0] not in seen]
            if fresh:
                ok_n = sum(1 for r in fresh if r[3])
                lines = []
                for _, plat, name, ok, delta, msg in fresh:
                    tag = "✅" if ok else "❌"
                    d = ("+%s" % int(delta)) if delta else ""
                    lines.append("%s [%s] %s %s %s" % (tag, plat, name, d, msg or ""))
                title = "签到完成 · %d成功/%d失败" % (ok_n, len(fresh) - ok_n)
                n = push(title, "\n".join(lines), cfg)
                log("推送 %d 渠道 | %s" % (n, title))
                seen |= all_keys
                try:
                    json.dump(sorted(seen), open(STATE, "w", encoding="utf-8"))
                except Exception as e:
                    log("写 state 失败: %s" % e)
        time.sleep(POLL_SEC)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
