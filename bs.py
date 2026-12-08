#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Buddy Switch 启动器 + 自定义登录页
- buddy-switch 内部跑 26342（仅本机）
- 外层 26341 提供漂亮登录页 + cookie 会话，通过后反向代理到 26342
"""
import os, subprocess, sys, time, json, html, hashlib, hmac, secrets
import threading, http.server, socketserver
import urllib.request, urllib.error
from http.cookies import SimpleCookie

# ★ 路径/端口支持环境变量覆盖（Nodaroo 用默认值；Altare/Docker 用 ENV 指定）
BASE = os.environ.get("BS_BASE", "/home/container")
# 若 BS_BIN 直接指定（Docker 官方镜像里二进制在 /usr/local/bin/buddy-switch）
BIN = os.environ.get("BS_BIN") or os.path.join(BASE, "bs", "buddy-switch")
DATA = os.environ.get("BUDDY_SWITCH_HOME") or os.path.join(BASE, "bs", "data")
LOG = os.environ.get("BS_LOG") or os.path.join(BASE, "bs", "bs.out")
INNER_PORT = int(os.environ.get("INNER_PORT", "26342"))
GATEWAY_PORT = int(os.environ.get("GATEWAY_PORT", "57891"))

# 实测能真正处理图片输入的模型（其余上游虽标 supports_images=true，实发图片会返回空回复）
VISION_OK = {
    "glm-5.2",
    "glm-5.3",
    "glm-5.3-flash",
    "glm-5.4",
    "minimax-m3.1-flash",
    "mimo-v2.6-pro",
}
OUTER_PORT = int(os.environ.get("OUTER_PORT") or os.environ.get("PORT") or "26341")
MOBILE_JS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bs_mobile.js")
_mobile_js_cache = {"t": 0, "b": b""}

# ★ 积分秒开缓存：积分是三个接口现拉上游，慢（WB credits/query ~2.5s、Qoder ~1.9s、Trae ~1s），
#   导致刷新页面时卡片长时间「积分查询中…」。这里按「请求 path(+query)」做 stale-while-revalidate：
#     · 缓存新鲜 → 立即返回（秒开）
#     · 缓存过期 → 先返回旧值，后台线程刷新
#     · 无缓存   → 真实拉取并写入缓存
#   缓存落盘，进程重启后仍秒开。
import threading as _threading
CREDITS_CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "credits_cache.json")
CREDITS_TTL = 120  # 秒：2 分钟内直接返回缓存（签到成功会主动清空，不依赖此值）
_credits_lock = _threading.Lock()
# key 字符串 -> {"body": bytes, "ct": str, "t": float, "method": str, "path": str, "data": bytes|None}
_credits_cache = {}


def _credits_key(method, path, data):
    """为积分请求生成缓存 key；返回 (key, refetch_spec) 或 (None, None)。"""
    p = path.split("?")[0]
    if method == "POST" and p == "/api/credits/query" and data:
        try:
            cq = json.loads(data.decode("utf-8"))
            scope = cq.get("scope") or ""
            aid = cq.get("accountId") or ""
            if scope and aid:
                return "P|credits/query|%s|%s" % (scope, aid), {"method": "POST", "path": path, "data": data}
        except Exception:
            return None, None
    if method == "GET" and p in ("/api/qoder/credits", "/api/trae/credits", "/api/trae/credits/status"):
        return "G|%s" % path, {"method": "GET", "path": path, "data": None}
    return None, None


def _credits_load_disk():
    try:
        d = json.load(open(CREDITS_CACHE_FILE, encoding="utf-8"))
        for k, v in (d or {}).items():
            # 丢弃旧格式 key（旧版用 "scope|uid"，新版用 "P|credits/query|..." 或 "G|/api/..."）
            if not (k.startswith("P|") or k.startswith("G|")):
                continue
            if "t" not in v or "body" not in v:
                continue
            _credits_cache[k] = {
                "body": v["body"].encode("utf-8"), "ct": v.get("ct", "application/json"),
                "t": v.get("t", 0), "method": v.get("method", "GET"),
                "path": v.get("path", ""), "data": v["data"].encode("utf-8") if v.get("data") else None,
            }
        log("积分缓存从磁盘加载 %d 条" % len(_credits_cache))
    except Exception:
        pass


def _credits_save_disk():
    try:
        with _credits_lock:
            d = {}
            for k, v in _credits_cache.items():
                d[k] = {"body": v["body"].decode("utf-8", "replace"), "ct": v["ct"], "t": v["t"],
                        "method": v["method"], "path": v["path"],
                        "data": v["data"].decode("utf-8", "replace") if v.get("data") else None}
        tmp = CREDITS_CACHE_FILE + ".tmp"
        json.dump(d, open(tmp, "w", encoding="utf-8"))
        os.replace(tmp, CREDITS_CACHE_FILE)
    except Exception as e:
        log("积分缓存落盘失败: %s" % e)


def _credits_revalidate(key):
    """后台按记录的 method/path/data 重新拉取并更新缓存。"""
    import time as _t
    with _credits_lock:
        e = _credits_cache.get(key)
        spec = dict(e) if e else None
    if not spec:
        return
    try:
        url = "http://127.0.0.1:%d%s" % (INNER_PORT, spec["path"])
        req = urllib.request.Request(url, data=spec["data"], method=spec["method"])
        if spec["data"]:
            req.add_header("Content-Type", "application/json")
        req.add_header("Host", "127.0.0.1:%d" % INNER_PORT)
        with urllib.request.urlopen(req, timeout=120) as resp:
            b = resp.read()
            ct = resp.headers.get("Content-Type", "application/json; charset=utf-8")
        with _credits_lock:
            _credits_cache[key] = {"body": b, "ct": ct, "t": _t.time(),
                                   "method": spec["method"], "path": spec["path"], "data": spec["data"]}
        _credits_save_disk()
    except Exception as e:
        log("积分缓存刷新失败 %s: %s" % (key, e))


def _credits_cached_send(handler, key):
    """命中缓存写响应返回 True（含过期先返回+后台刷新），否则 False。"""
    import time as _t
    with _credits_lock:
        e = _credits_cache.get(key)
    if not e:
        return False
    stale = (_t.time() - e["t"]) > CREDITS_TTL
    handler.send_response(200)
    handler.send_header("Content-Type", e["ct"] or "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(e["body"])))
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("X-Credits-Cache", "STALE" if stale else "HIT")
    handler.end_headers()
    handler.wfile.write(e["body"])
    if stale:
        _threading.Thread(target=_credits_revalidate, args=(key,), daemon=True).start()
    return True


def mobile_js():
    """读取移动端适配脚本（带 60 秒缓存）。"""
    try:
        t = os.path.getmtime(MOBILE_JS_PATH)
        if t != _mobile_js_cache["t"]:
            with open(MOBILE_JS_PATH, "rb") as f:
                _mobile_js_cache["b"] = f.read()
            _mobile_js_cache["t"] = t
        return _mobile_js_cache["b"]
    except Exception:
        return b""


def js_version():
    """按 JS+CSS 内容取版本号：改任一文件都会换 URL，浏览器强制拉新。"""
    try:
        h = hashlib.sha256()
        with open(MOBILE_JS_PATH, "rb") as f:
            h.update(f.read())
        try:
            with open(MOBILE_CSS_PATH, "rb") as f:
                h.update(f.read())
        except Exception:
            pass
        return h.hexdigest()[:8]
    except Exception:
        return "0"


MOBILE_CSS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bs_mobile.css")
MOBILE_PATCH_ENABLED = True    # 开启移动端适配注入

def mobile_css():
    try:
        with open(MOBILE_CSS_PATH, "rb") as f:
            return f.read()
    except Exception:
        return b""


def inject_tag():
    """CSS 用 <link> 同步加载（消除首屏 FOUC）；JS 用 defer 补交互逻辑。
    版本号用内容哈希，改任一文件都会换 URL，浏览器强制拉新。"""
    v = js_version()
    return (b'<link rel="stylesheet" href="/__bsmobile.css?v=' + v.encode() + b'">' +
            b'<script src="/__bsmobile.js?v=' + v.encode() + b'" defer></script>')

def maybe_inject(body, ctype):
    """把移动端适配脚本注入到 HTML 响应里。"""
    if not MOBILE_PATCH_ENABLED:
        return body
    if not body or "text/html" not in (ctype or "").lower():
        return body
    if b"__bsmobile.js" in body:
        return body
    # 关键 CSS 内联到 <head> 最前面：HTML 一到就生效，杜绝刷新瞬间闪出桌面版
    critical = (
        b'<style id="bs-critical">'
        b'@media(max-width:760px){'
        b'aside[aria-label]{display:none!important}'
        b'main{max-width:100%!important;padding-bottom:96px!important}'
        b'body>div>div.flex-1{width:100%!important;max-width:100%!important}'
        b'header.h-14{height:52px!important}'
        b'[role=dialog]{max-width:100vw!important}'
        b'}</style>'
    )
    tag = critical + inject_tag()
    low = body.lower()
    # 优先放到 <head> 之后（比 </head> 之前更早生效）
    m = low.find(b"<head")
    if m >= 0:
        gt = body.find(b">", m)
        if gt >= 0:
            return body[:gt + 1] + tag + body[gt + 1:]
    i = low.find(b"</head>")
    if i >= 0:
        return body[:i] + tag + body[i:]
    i = low.find(b"</body>")
    if i >= 0:
        return body[:i] + tag + body[i:]
    return body + tag

# ===== 登录凭据（改这里）=====
USER = "baozi"
PASS = "64832499"
SECRET = "bs-session-secret-v2-2026"   # 改密码后旧 cookie 立即失效
COOKIE_NAME = "bs_auth"
SESSION_TTL = 7 * 24 * 3600
# =============================

# ---- Trae 免客户端加号（自造设备身份 + 粘贴回调 URL，见 trae_login.py）----
TRAE_LOGIN_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trae_login.py")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_trae_login_mod = None

def trae_mod():
    """惰性加载 trae_login 模块（依赖 trae_sms_login/trae_checkin，都在容器同目录）。"""
    global _trae_login_mod
    if _trae_login_mod is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("trae_login", TRAE_LOGIN_PATH)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _trae_login_mod = m
    return _trae_login_mod


def trae_finish_and_import(cb_url):
    """解析 Trae 回调 URL → 换 token → 直接写入 buddy-switch 账号库。返回 {ok,name,uid}。"""
    import urllib.parse as up
    m = trae_mod()
    base = os.path.dirname(TRAE_LOGIN_PATH)
    pending_path = os.path.join(base, "trae_login_result.json.pending")
    pending = {}
    if os.path.exists(pending_path):
        try:
            pending = json.load(open(pending_path, encoding="utf-8"))
        except Exception:
            pass
    dev = m.get_device(pending.get("name") or "default")
    qs = up.parse_qs(up.urlparse(cb_url).query)
    params = {k: (v[0] if v else "") for k, v in qs.items()}
    info = m.SL.parse_callback(params)
    got_trace = str(info.get("trace") or "").strip()
    if got_trace and pending.get("trace_id") and got_trace != pending["trace_id"]:
        return {"ok": False, "error": "回调 trace 不匹配，请重新发起登录"}
    refresh = info.get("refresh_token") or ""
    access = ""
    if not refresh:
        auth_code = info.get("auth_code") or ""
        if not auth_code:
            return {"ok": False, "error": "回调里没有 AuthCode/refreshToken"}
        tokens, err = m.SL.exchange_auth_code(
            "trae", info.get("host") or "", auth_code,
            pending.get("verifier") or "", m.as_sl_device(dev), m.SL.system_facts())
        if not tokens:
            return {"ok": False, "error": "兑换失败: %s" % err}
        access = tokens.get("accessToken") or ""
        refresh = tokens.get("refreshToken") or ""
    uid = str(info.get("uid") or "").strip() or m.SL.jwt_uid(access)
    name = str(info.get("name") or "").strip() or ("账号" + (uid[-6:] if uid else ""))
    if not access and refresh:
        keys = {"privateKeyPem": dev["private_key"], "publicKeyPem": dev["public_key"],
                "deviceId": dev["device_id"], "machineId": dev["machine_id"]}
        na, nr, err = m.CK.refresh(refresh, keys)
        if na:
            access, refresh = na, (nr or refresh)
        else:
            return {"ok": False, "error": "换 JWT 失败: %s" % err}
    if not access or not uid:
        return {"ok": False, "error": "未能取得 JWT 或 UID"}
    record = [{"name": name, "UserID": uid, "jwt": "Cloud-IDE-JWT " + access,
               "refresh_token": refresh}]
    payload = json.dumps({"fileText": json.dumps(record, ensure_ascii=False),
                          "indexes": [0], "variant": "cn"}).encode()
    req = urllib.request.Request("http://127.0.0.1:%d/api/trae/accounts/import" % INNER_PORT,
                                 data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Host", "bs.baozi6.cc.cd")
    with urllib.request.urlopen(req, timeout=60) as resp:
        d = json.loads(resp.read().decode("utf-8", "replace"))
    if d.get("imported", 0) < 1:
        return {"ok": False, "error": "导入失败: %s" % json.dumps(d, ensure_ascii=False)[:200]}
    acct = {"name": name, "uid": uid, "accessToken": access, "refreshToken": refresh,
            "deviceId": dev["device_id"], "deviceKeyPem": dev["private_key"],
            "devicePubPem": dev["public_key"], "machineId": dev["machine_id"],
            "saved_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    json.dump(acct, open(os.path.join(base, "trae_account.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    log("Trae 加号成功: %s (%s)" % (name, uid))
    return {"ok": True, "name": name, "uid": uid}


NOTIFY_CONF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notify.conf")
NOTIFY_KEYS = ("BARK_URL", "SERVERCHAN_KEY", "NTFY_TOPIC", "WEBHOOK_URL")


def load_notify_conf():
    """读取推送配置，返回 {KEY: value}（只含已填的项）。"""
    out = {}
    try:
        with open(NOTIFY_CONF, encoding="utf-8") as f:
            for ln in f:
                ln = ln.strip()
                if not ln or ln.startswith("#") or "=" not in ln:
                    continue
                k, v = ln.split("=", 1)
                k = k.strip().upper()
                if k in NOTIFY_KEYS and v.strip():
                    out[k] = v.strip()
    except Exception:
        pass
    return out


def save_notify_conf(cfg):
    """写回 notify.conf（原子替换）。空值即停用该渠道。"""
    try:
        lines = ["# 签到推送配置 —— 由网页设置页维护，改完自动生效（监控器每轮重读）",
                 "# Bark: https://api.day.app/你的KEY  |  Server酱: SCTxxx  |  ntfy topic  |  自定义 webhook",
                 ""]
        for k in NOTIFY_KEYS:
            v = (cfg.get(k) or "").strip()
            lines.append("%s=%s" % (k, v))
        tmp = NOTIFY_CONF + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        os.replace(tmp, NOTIFY_CONF)
        return True
    except Exception as e:
        log("写 notify.conf 失败: %s" % e)
        return False


def notify_send(cfg, title, text):
    """把一条消息推到所有已配置渠道，返回成功个数（与 checkin_notify.py 同逻辑）。"""
    import urllib.parse as up
    ok = 0
    bark = (cfg.get("BARK_URL") or "").rstrip("/")
    if bark:
        try:
            url = "%s/%s/%s?group=buddy-switch" % (bark, up.quote(title), up.quote(text))
            with urllib.request.urlopen(urllib.request.Request(url), timeout=20) as r:
                ok += 1 if r.status < 400 else 0
        except Exception as e:
            log("Bark 失败: %s" % e)
    sc = cfg.get("SERVERCHAN_KEY") or ""
    if sc:
        try:
            data = up.urlencode({"title": title, "desp": text}).encode()
            req = urllib.request.Request("https://sctapi.ftqq.com/%s.send" % sc,
                                         data=data, method="POST")
            req.add_header("Content-Type", "application/x-www-form-urlencoded")
            with urllib.request.urlopen(req, timeout=20) as r:
                ok += 1 if r.status < 400 else 0
        except Exception as e:
            log("Server酱 失败: %s" % e)
    topic = cfg.get("NTFY_TOPIC") or ""
    if topic:
        try:
            host = (cfg.get("NTFY_HOST") or "https://ntfy.sh").rstrip("/")
            req = urllib.request.Request(host + "/" + topic,
                                         data=text.encode("utf-8"), method="POST")
            req.add_header("Title", up.quote(title))
            with urllib.request.urlopen(req, timeout=20) as r:
                ok += 1 if r.status < 400 else 0
        except Exception as e:
            log("ntfy 失败: %s" % e)
    wh = cfg.get("WEBHOOK_URL") or ""
    if wh:
        try:
            body = json.dumps({"title": title, "text": text,
                               "source": "buddy-switch"}).encode("utf-8")
            req = urllib.request.Request(wh, data=body, method="POST")
            req.add_header("Content-Type", "application/json; charset=utf-8")
            with urllib.request.urlopen(req, timeout=20) as r:
                ok += 1 if r.status < 400 else 0
        except Exception as e:
            log("webhook 失败: %s" % e)
    return ok


def log(m):
    print("[bs] " + m, flush=True)

def token_for(user, exp):
    raw = "%s|%d|%s" % (user, exp, SECRET)
    return hmac.new(SECRET.encode(), raw.encode(), hashlib.sha256).hexdigest()[:32]

def check_token(cookie_val):
    try:
        parts = cookie_val.split("|")
        if len(parts) != 3:
            return False
        user, exp, sig = parts
        if user != USER:
            return False
        if int(exp) < int(time.time()):
            return False
        return hmac.compare_digest(sig, token_for(user, int(exp)))
    except Exception:
        return False

LOGIN_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>登录 · Buddy Switch</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  :root{
    --bg:#0b0d12; --card:#141821; --line:#222938;
    --fg:#e8ecf4; --dim:#8b95a8; --accent:#5b9cf8; --accent2:#7c6ef7;
    --err:#f87171;
  }
  @media (prefers-color-scheme: light){
    :root{--bg:#f4f6fb;--card:#fff;--line:#e3e8f0;--fg:#1a2030;--dim:#6b7789}
  }
  html,body{height:100%}
  body{
    background:var(--bg); color:var(--fg);
    font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB",sans-serif;
    display:flex; align-items:center; justify-content:center;
    padding:24px; min-height:100dvh;
    background-image:radial-gradient(circle at 20% 0%,rgba(91,156,248,.13),transparent 55%),
                     radial-gradient(circle at 85% 100%,rgba(124,110,247,.13),transparent 55%);
  }
  .wrap{width:100%;max-width:390px}
  .logo{
    width:56px;height:56px;border-radius:16px;margin:0 auto 18px;
    background:linear-gradient(135deg,var(--accent),var(--accent2));
    display:flex;align-items:center;justify-content:center;
    box-shadow:0 8px 28px rgba(91,156,248,.32);
  }
  .logo svg{width:28px;height:28px;stroke:#fff;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
  h1{font-size:21px;font-weight:600;text-align:center;letter-spacing:-.2px}
  .sub{text-align:center;color:var(--dim);font-size:13px;margin-top:6px;margin-bottom:26px}
  .card{
    background:var(--card);border:1px solid var(--line);border-radius:18px;
    padding:24px;box-shadow:0 12px 40px rgba(0,0,0,.18);
  }
  label{display:block;font-size:12px;font-weight:500;color:var(--dim);margin-bottom:7px}
  .field{margin-bottom:16px}
  input{
    width:100%;padding:13px 15px;border-radius:11px;
    border:1px solid var(--line);background:var(--bg);
    color:var(--fg);font-size:15px;outline:none;
    transition:border-color .15s, box-shadow .15s;
    -webkit-appearance:none;
  }
  input:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(91,156,248,.16)}
  button{
    width:100%;padding:14px;border:0;border-radius:11px;cursor:pointer;
    background:linear-gradient(135deg,var(--accent),var(--accent2));
    color:#fff;font-size:15px;font-weight:600;letter-spacing:.2px;
    transition:transform .12s, filter .15s; margin-top:4px;
    -webkit-appearance:none;
  }
  button:active{transform:scale(.985);filter:brightness(.95)}
  .err{
    background:rgba(248,113,113,.12);border:1px solid rgba(248,113,113,.32);
    color:var(--err);font-size:13px;padding:11px 13px;border-radius:10px;
    margin-bottom:16px; text-align:center;
  }
  .foot{text-align:center;color:var(--dim);font-size:11.5px;margin-top:20px;line-height:1.7}
  .dot{display:inline-block;width:5px;height:5px;border-radius:50%;background:#34d399;margin-right:5px;vertical-align:1px}
</style>
</head>
<body>
<div class="wrap">
  <div class="logo">
    <svg viewBox="0 0 24 24"><path d="M12 2 4 6v6c0 5 3.4 9.2 8 10 4.6-.8 8-5 8-10V6l-8-4Z"/><path d="m9 12 2 2 4-4"/></svg>
  </div>
  <h1>Buddy Switch</h1>
  <p class="sub">输入密码以继续</p>
  <div class="card">
    __ERROR__
    <form method="POST" action="/__login">
      <div class="field">
        <label for="p">密码</label>
        <input id="p" name="p" type="password" inputmode="text" autocomplete="current-password" placeholder="输入访问密码" required autofocus>
      </div>
      <button type="submit">进入</button>
    </form>
  </div>
  <p class="foot"><span class="dot"></span>服务运行中 · 仅限授权访问</p>
</div>
</body>
</html>
"""


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    # ---------- 工具 ----------
    def _send(self, code, body, ctype="text/html; charset=utf-8", extra=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or []):
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def _authed(self):
        raw = self.headers.get("Cookie")
        if not raw:
            return False
        try:
            c = SimpleCookie()
            c.load(raw)
            if COOKIE_NAME not in c:
                return False
            return check_token(c[COOKIE_NAME].value)
        except Exception:
            return False

    def _login_page(self, err=""):
        e = ('<div class="err">%s</div>' % html.escape(err)) if err else ""
        self._send(200, LOGIN_HTML.replace("__ERROR__", e))

    # ---------- 网关转发（公网 → 容器内各平台独立网关） ----------
    # /v1/*        → 127.0.0.1:57891 (WorkBuddy 网关)
    # /trae/v1/*   → 127.0.0.1:57894 (Trae 网关，剥掉 /trae 前缀)
    # /qoder/v1/*  → 127.0.0.1:57895 (Qoder 网关，剥掉 /qoder 前缀)
    # 都用 API Key 鉴权，不查 cookie。上游软件默认只绑回环，云端需这里暴露公网。
    TRAE_GATEWAY_PORT = int(os.environ.get("TRAE_GATEWAY_PORT", "57894"))
    QODER_GATEWAY_PORT = int(os.environ.get("QODER_GATEWAY_PORT", "57895"))

    def _is_gateway_path(self):
        p = self.path.split("?")[0]
        if p == "/v1" or p.startswith("/v1/"):
            return True
        for pref in ("/trae/v1", "/qoder/v1"):
            if p == pref or p.startswith(pref + "/"):
                return True
        return False

    def _gateway_target(self):
        """返回 (目标端口, 转发后路径)。平台前缀剥掉，/trae/v1/... → /v1/..."""
        p = self.path
        if p == "/trae/v1" or p.startswith("/trae/v1/"):
            return self.TRAE_GATEWAY_PORT, p[len("/trae"):]
        if p == "/qoder/v1" or p.startswith("/qoder/v1/"):
            return self.QODER_GATEWAY_PORT, p[len("/qoder"):]
        return GATEWAY_PORT, p

    # ---------- 实时倍率（从 pool 服务拉，官方每天会变，不能写死） ----------
    # pool 服务维护了 Trae/WB 的实时倍率（credit_multiplier / rate_base / rate_discount），
    # 而 buddy-switch 的 Trae 上游不返回倍率。这里每次请求 /v1/models 时实时取一份，
    # 短缓存 60s 防止打爆 pool，但保证"每天变的倍率"能跟上。
    POOL_RATES_URL = os.environ.get("POOL_RATES_URL", "https://pool.baozi6.cc.cd/v1/models")
    _pool_rates_cache = {"t": 0, "map": None}
    _pool_rates_lock = _threading.Lock()
    POOL_RATES_TTL = 180  # 秒

    @classmethod
    def _pool_rate_map(cls):
        """返回 {'trae:模型名小写': {...}, 'wb:模型名小写': {...}}，失败返回空 dict（静默降级）。"""
        import time as _t
        with cls._pool_rates_lock:
            if cls._pool_rates_cache["map"] is not None and (_t.time() - cls._pool_rates_cache["t"]) < cls.POOL_RATES_TTL:
                return cls._pool_rates_cache["map"]
        out = {}
        try:
            req = urllib.request.Request(cls.POOL_RATES_URL)
            req.add_header("User-Agent", "Mozilla/5.0")
            with urllib.request.urlopen(req, timeout=8) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
            for m in d.get("data", []) or []:
                if not isinstance(m, dict):
                    continue
                mid = str(m.get("id") or "")
                base = mid.split("\u00b7")[0]          # 去掉 ·x0.06
                owner = m.get("owned_by") or ("trae" if base.startswith("trae/") else "workbuddy")
                name = base.split("/", 1)[1] if "/" in base else base
                out["%s:%s" % (owner, name.lower())] = {
                    "mult": m.get("credit_multiplier"),
                    "base": m.get("rate_base"),
                    "disc": m.get("rate_discount"),
                    "free": m.get("free"),
                }
        except Exception as ex:
            log("pool 倍率拉取失败（降级）: %s" % ex)
        with cls._pool_rates_lock:
            cls._pool_rates_cache["map"] = out
            cls._pool_rates_cache["t"] = _t.time()
        return out

    # ---------- Trae 模型可用性探测（过滤上游残缺清单里的坏模型） ----------
    # 上游 Trae 的 /v1/models 会返回一些实际不可用的模型（400 不存在 / 429 限流），
    # 它们和能用的同族模型并列，客户端看起来像"重复"，选到就报错。
    # 这里后台定期实测每个模型，把明确不可用的从列表里滤掉。
    TRAE_PROBE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trae_model_probe.json")
    TRAE_PROBE_TTL = 1800   # 30 分钟探测一次（避免烧积分）
    TRAE_PROBE_TOKEN = "sk-trae-52ad5f3657b84f5185104e86817e3cd0"
    _trae_probe = {"t": 0, "bad": set(), "ok": set()}
    _trae_probe_lock = _threading.Lock()
    _trae_probe_started = {"v": False}

    @classmethod
    def _trae_probe_load(cls):
        try:
            d = json.load(open(cls.TRAE_PROBE_FILE, encoding="utf-8"))
            cls._trae_probe["bad"] = set(d.get("bad") or [])
            cls._trae_probe["ok"] = set(d.get("ok") or [])
            cls._trae_probe["t"] = float(d.get("t") or 0)
        except Exception:
            pass

    @classmethod
    def _trae_probe_save(cls):
        try:
            json.dump({"t": cls._trae_probe["t"],
                       "bad": sorted(cls._trae_probe["bad"]),
                       "ok": sorted(cls._trae_probe["ok"])},
                      open(cls.TRAE_PROBE_FILE, "w", encoding="utf-8"))
        except Exception:
            pass

    @classmethod
    def _trae_probe_once(cls, model_ids):
        """实测一批模型，只把**明确 4xx 不可用**的记为坏（5xx/429 不算，可能是临时）。"""
        bad, ok = set(), set()
        for mid in model_ids:
            try:
                payload = json.dumps({
                    "model": mid,
                    "messages": [{"role": "user", "content": "."}],
                    "max_tokens": 1,
                }).encode()
                req = urllib.request.Request(
                    "http://127.0.0.1:%d/v1/chat/completions" % cls.TRAE_GATEWAY_PORT,
                    data=payload, method="POST")
                req.add_header("Content-Type", "application/json")
                req.add_header("Authorization", "Bearer " + cls.TRAE_PROBE_TOKEN)
                with urllib.request.urlopen(req, timeout=25) as r:
                    ok.add(mid)
            except urllib.error.HTTPError as e:
                detail = ""
                try:
                    detail = e.read().decode("utf-8", "replace")[:400]
                except Exception:
                    pass
                # 400/404/422 → 确定不可用；另外上游把"模型不存在"包成 429/流内错误，
                # 响应体里出现这些标记时同样判死（实测 deepseek-v4-flash 返回 4023 model is unknown）。
                if e.code in (400, 404, 422) or "model is unknown" in detail or "4023" in detail:
                    bad.add(mid)
                else:                            # 其它 429/5xx 视为临时，不判死
                    ok.add(mid)
            except Exception:
                pass                             # 网络问题：不判死
        with cls._trae_probe_lock:
            if bad or ok:
                cls._trae_probe["bad"] = bad
                cls._trae_probe["ok"] = ok
                cls._trae_probe["t"] = __import__("time").time()
                cls._trae_probe_save()

    @classmethod
    def _trae_probe_loop(cls):
        import time as _t
        def _ids():
            try:
                req = urllib.request.Request(
                    "http://127.0.0.1:%d/v1/models" % cls.TRAE_GATEWAY_PORT)
                req.add_header("Authorization", "Bearer " + cls.TRAE_PROBE_TOKEN)
                with urllib.request.urlopen(req, timeout=20) as r:
                    d = json.loads(r.read().decode())
                return [m.get("id") for m in d.get("data", []) if isinstance(m, dict) and m.get("id")]
            except Exception:
                return []
        while True:
            try:
                ids = _ids()
                if ids:
                    cls._trae_probe_once(ids)
                    log("Trae 模型探测完成，坏模型 %d 个" % len(cls._trae_probe["bad"]))
            except Exception as ex:
                log("Trae 探测异常: %s" % ex)
            _t.sleep(cls.TRAE_PROBE_TTL)

    def _decorate_models(self, body):
        """仿 pool 的格式：id 带倍率后缀，name 保持干净可读。"""
        p = self.path.split("?")[0]
        # /trae/v1/models 转发后上游路径是 /v1/models，但 self.path 带 /trae 前缀
        is_trae = p.startswith("/trae/v1/models")
        if p not in ("/v1/models", "/v1/models/") and not is_trae:
            return body
        try:
            d = json.loads(body.decode("utf-8"))
        except Exception:
            return body
        if not isinstance(d, dict) or not isinstance(d.get("data"), list):
            return body

        # 可读名称表（Minis 标题栏用这个）
        PRETTY = {
            # ---- Trae ----
            "Doubao-Seed-Evolving": "Seed-Evolving",
            "Doubao-Seed-2.1-Pro": "Seed-2.1-Pro",
            "Doubao-Seed-2.1-Turbo": "Seed-2.1-Turbo",
            "DeepSeek-V4-Flash-Official": "DeepSeek-V4-Flash (Official)",
            "DeepSeek-V4-Pro-Official": "DeepSeek-V4-Pro (Official)",
            "kimi-k2.6": "Kimi-K2.6",
            "kimi-k2.7-code": "Kimi-K2.7-Code",
            "minimax-m3": "MiniMax-M3",
            "qwen3.8-max": "Qwen3.8-Max",
            "qwen-3.7-plus": "Qwen3.7-Plus",
            "step-5-preview": "Step-5-Preview",
            "glm-5-turbo": "GLM-5-Turbo",
            "glm-5": "GLM-5",
            # ---- WorkBuddy ----
            "auto": "Auto",
            "hy4std": "Hy4",
            "hy4flash-free": "Hy4 flash",
            "hy4flash": "Hy4 flash",
            "minimax-m4": "MiniMax-M4",
            "minimax-m3.1-flash": "MiniMax-M3.1-Flash",
            "deepseek-v4.1-flash": "DeepSeek-V4.1-Flash",
            "deepseek-v4-pro": "DeepSeek-V4-Pro",
            "glm-5.4": "GLM-5.4",
            "glm-5.3": "GLM-5.3",
            "glm-5.3-flash": "GLM-5.3-Flash",
            "glm-5.2": "GLM-5.2",
            "kimi-k3.1-pro": "Kimi-K3.1-Pro",
            "kimi-k3-1": "Kimi-K3",
            "kimi-k2.8-preview": "Kimi-K2.8-Preview",
            "space-bunny": "Space-Bunny",
            "step-5": "Step-5",
            "mimo-v2.6-pro": "Xiaomi MiMo-V2.6-Pro",
        }

        # 实时倍率表（从 pool 拉，官方每天变）
        rate_map = self._pool_rate_map()
        owner_key = "trae" if is_trae else "workbuddy"

        for m in d["data"]:
            if not isinstance(m, dict):
                continue
            mid = m.get("id") or ""
            if "\u00b7" in mid:          # 已带后缀，跳过
                continue
            base_key = mid.split("/", 1)[1] if "/" in mid else mid
            live = rate_map.get("%s:%s" % (owner_key, base_key.lower()))
            rate = m.get("credits_rate")
            free = m.get("free")
            # Trae 上游不给倍率，优先用 pool 的实时值
            if live:
                if live.get("mult") is not None:
                    rate = live["mult"]
                if live.get("free") is not None:
                    free = live["free"]
                # 把折扣信息一并暴露给客户端
                m["credit_multiplier"] = live.get("mult")
                if live.get("base") is not None:
                    m["rate_base"] = live["base"]
                if live.get("disc") is not None:
                    m["rate_discount"] = live["disc"]
                m["rate_live"] = True

            if free or rate == 0:
                suffix = "·free"
            elif isinstance(rate, (int, float)):
                # 保留有效数字，去掉多余的零
                r = ("%.2f" % rate).rstrip("0").rstrip(".")
                suffix = "·x%s" % r
            else:
                m["name"] = PRETTY.get(mid, mid)
                m["display_name"] = m["name"]
                continue

            m["name"] = PRETTY.get(mid, mid)
            m["display_name"] = m["name"]
            m["id"] = mid + suffix
            m["model"] = mid          # 原始 id 留一份备查

        # 按「实测能识图」的白名单修正 supports_images。
        # 上游对所有模型都标 true，但实测只有少数真能处理图片，
        # 其余会返回空回复 —— 让客户端据此关掉图片入口。
        for m in d["data"]:
            if not isinstance(m, dict):
                continue
            base = m.get("model") or (m.get("id") or "").split("\u00b7")[0]
            ok = base in VISION_OK
            m["supports_images"] = ok
            arch = m.get("architecture")
            if ok:
                if arch is None:
                    m["architecture"] = {"input_modalities": ["text", "image"],
                                         "output_modalities": ["text"],
                                         "modality": "text+image->text"}
                elif isinstance(arch, dict):
                    im = arch.get("input_modalities") or []
                    if "image" not in im:
                        arch["input_modalities"] = im + ["image"]
            else:
                if isinstance(arch, dict):
                    arch["input_modalities"] = ["text"]
                    arch["modality"] = "text->text"

        try:
            return json.dumps(d, ensure_ascii=False).encode("utf-8")
        except Exception:
            return body

    def _filter_trae_models(self, body):
        """Trae 模型列表：过滤掉探测判定不可用的模型（400/404/422）。"""
        try:
            d = json.loads(body.decode("utf-8"))
        except Exception:
            return body
        if not isinstance(d, dict) or not isinstance(d.get("data"), list):
            return body
        with self._trae_probe_lock:
            bad = set(self._trae_probe["bad"])
            probed = bool(self._trae_probe["t"])
        if not bad:
            return body
        kept = []
        for m in d["data"]:
            if not isinstance(m, dict):
                kept.append(m)
                continue
            mid = m.get("model") or (m.get("id") or "").split("\u00b7")[0]
            if mid in bad:
                continue      # 明确不可用 → 从清单剔除
            kept.append(m)
        d["data"] = kept
        try:
            return json.dumps(d, ensure_ascii=False).encode("utf-8")
        except Exception:
            return body
        """把 "glm-5.3-flash·x0.08" 还原成 "glm-5.3-flash"。"""
        if not isinstance(model_name, str):
            return model_name
        i = model_name.find("\u00b7")   # ·
        return model_name[:i] if i > 0 else model_name

    @staticmethod
    def _has_image(payload):
        """判断请求是否带图片输入（OpenAI / Anthropic 两种格式）。"""
        msgs = payload.get("messages")
        if not isinstance(msgs, list):
            return False
        for msg in msgs:
            if not isinstance(msg, dict):
                continue
            c = msg.get("content")
            if isinstance(c, list):
                for part in c:
                    if not isinstance(part, dict):
                        continue
                    t = part.get("type")
                    if t in ("image_url", "image", "input_image"):
                        return True
            # Anthropic: content 里 source.type = base64 且含 image
        return False

    def _proxy_gateway(self, method):
        n = int(self.headers.get("Content-Length") or 0)
        data = self.rfile.read(n) if n > 0 else None

        # 客户端发来的模型名可能带 "·x0.29" / "·free" 后缀，转发前剥掉
        if data and method in ("POST", "PUT", "PATCH"):
            try:
                j = json.loads(data.decode("utf-8"))
                if isinstance(j, dict) and isinstance(j.get("model"), str):
                    stripped = self._strip_rate_suffix(j["model"])
                    if stripped != j["model"]:
                        j["model"] = stripped
                        data = json.dumps(j, ensure_ascii=False).encode("utf-8")
                # 图片请求：模型不在识图白名单就直接拒绝，不转发（避免上游白扣积分后返回空）
                if isinstance(j, dict) and self._has_image(j):
                    mid = j.get("model") or ""
                    base = mid.split("\u00b7")[0]
                    if base != "auto" and base not in VISION_OK:
                        self._send(400, json.dumps({
                            "error": {
                                "message": "模型 %s 不支持图片输入。可用的识图模型：%s"
                                           % (mid or "(空)", ", ".join(sorted(VISION_OK))),
                                "type": "invalid_request_error",
                                "code": "vision_not_supported",
                            }
                        }, ensure_ascii=False), "application/json; charset=utf-8")
                        return
            except Exception:
                pass

        target_port, target_path = self._gateway_target()
        url = "http://127.0.0.1:%d%s" % (target_port, target_path)
        req = urllib.request.Request(url, data=data, method=method)
        for k, v in self.headers.items():
            if k.lower() in ("host", "cookie", "content-length", "connection"):
                continue
            req.add_header(k, v)
        req.add_header("Host", "127.0.0.1:%d" % target_port)
        req.add_header("X-Forwarded-For", self.client_address[0])
        req.add_header("X-Forwarded-Proto", "https")
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                body = resp.read()
                body = self._decorate_models(body)
                # Trae 模型列表：滤掉探测判定不可用的（400/404）
                if self.path.split("?")[0].startswith("/trae/v1/models"):
                    body = self._filter_trae_models(body)
                self.send_response(resp.status)
                for k, v in resp.headers.items():
                    if k.lower() in ("transfer-encoding", "connection", "content-length"):
                        continue
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if method != "HEAD":
                    self.wfile.write(body)
        except urllib.error.HTTPError as e:
            body = e.read()
            self.send_response(e.code)
            for k, v in e.headers.items():
                if k.lower() in ("transfer-encoding", "connection", "content-length"):
                    continue
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as ex:
            self._send(502, json.dumps({"error": {"message": "gateway proxy error: %s" % ex,
                                                  "type": "proxy_error"}}),
                       "application/json; charset=utf-8")

    # ---------- 路由 ----------
    def do_GET(self):
        if self.path == "/__logout":
            self._send(302, "", extra=[("Set-Cookie",
                "%s=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax" % COOKIE_NAME),
                ("Location", "/")])
            return
        if self._is_gateway_path():
            self._proxy_gateway("GET")
            return
        # 移动端脚本不含敏感信息，放在鉴权之前提供：
        # 这样登录页本身、以及 cookie 过期时都能正常加载（否则 302 回登录页拿不到 JS）。
        if self.path.split("?")[0] == "/__bsmobile.js":
            self._send(200, mobile_js(), "application/javascript; charset=utf-8",
                       extra=[("Cache-Control", "no-cache, max-age=0"),
                              ("Pragma", "no-cache")])
            return
        if self.path.split("?")[0] == "/__bsmobile.css":
            self._send(200, mobile_css(), "text/css; charset=utf-8",
                       extra=[("Cache-Control", "no-cache, max-age=0"),
                              ("Pragma", "no-cache")])
            return
        # Trae 免客户端加号：生成授权链接（需登录）
        if self.path.split("?")[0] == "/__trae/start":
            if not self._authed():
                self._send(401, b'{"ok":false,"error":"unauthorized"}', "application/json; charset=utf-8")
                return
            name = (urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("name") or ["trae-cn"])[0]
            try:
                # 设 Windows 设备指纹环境变量
                os.environ.setdefault("TRAE_DEVICE_MODEL", "Victus by HP Laptop 15-fa0xxx")
                os.environ.setdefault("TRAE_DEVICE_BRAND", "HP")
                os.environ.setdefault("TRAE_DEVICE_CPU", "Intel(R) Core(TM) i7-12700H")
                m = trae_mod()
                url = m.start(name)
                # 把 URL 里的 Linux 特征改成 Windows（start 已生成，这里修正声明参数）
                url = url.replace("x_device_type=Linux", "x_device_type=Windows") \
                         .replace("x_os_version=4.20.69-ish", "x_os_version=10.0.22631")
                self._send(200, json.dumps({"ok": True, "url": url}, ensure_ascii=False).encode(),
                           "application/json; charset=utf-8")
            except Exception as e:
                self._send(200, json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode(),
                           "application/json; charset=utf-8")
            return
        # 版本探测：返回当前脚本哈希，便于确认线上是否已是最新（免重启热更新）
        if self.path.split("?")[0] == "/__bsver":
            self._send(200, ('{"version":"%s","bytes":%d}'
                             % (js_version(), len(mobile_js()))).encode(),
                       "application/json; charset=utf-8",
                       extra=[("Cache-Control", "no-store")])
            return
        # 推送配置读取（供设置页回填）
        if self.path.split("?")[0] == "/__notify":
            body = json.dumps(load_notify_conf(), ensure_ascii=False).encode()
            self._send(200, body, "application/json; charset=utf-8",
                       extra=[("Cache-Control", "no-store")])
            return
        # 测试推送：用当前配置发一条测试消息
        if self.path.split("?")[0] == "/__notify-test":
            cfg = load_notify_conf()
            if not cfg:
                self._send(200, b'{"ok":false,"error":"not configured"}',
                           "application/json; charset=utf-8")
                return
            title = "Buddy Switch 测试推送"
            text = "如果你看到这条通知，说明签到推送已配置成功。"
            sent = notify_send(cfg, title, text)
            body = json.dumps({"ok": sent > 0, "sent": sent}, ensure_ascii=False).encode()
            self._send(200, body, "application/json; charset=utf-8")
            return
        if not self._authed():
            self._login_page()
            return
        self._proxy("GET")

    def do_POST(self):
        if self.path == "/__login":
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n).decode("utf-8", "replace")
            from urllib.parse import parse_qs
            q = parse_qs(raw)
            p = (q.get("p") or [""])[0]
            if p == PASS:
                exp = int(time.time()) + SESSION_TTL
                val = "%s|%d|%s" % (USER, exp, token_for(USER, exp))
                self._send(302, "", extra=[("Set-Cookie",
                    "%s=%s; Path=/; Max-Age=%d; HttpOnly; SameSite=Lax" % (COOKIE_NAME, val, SESSION_TTL)),
                    ("Location", "/")])
            else:
                time.sleep(0.4)
                self._login_page("密码不正确")
            return
        if self._is_gateway_path():
            self._proxy_gateway("POST")
            return
        if not self._authed():
            self._login_page()
            return
        # ---- 推送配置 API（不代理到内层，直接读写 notify.conf）----
        if self.path.split("?")[0] == "/__notify":
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n > 0 else b"{}"
            try:
                cfg = json.loads(raw.decode("utf-8", "replace"))
            except Exception:
                self._send(400, b'{"ok":false,"error":"bad json"}',
                           "application/json; charset=utf-8")
                return
            if save_notify_conf(cfg):
                self._send(200, b'{"ok":true}', "application/json; charset=utf-8")
            else:
                self._send(500, b'{"ok":false}', "application/json; charset=utf-8")
            return
        # ---- Trae 免客户端加号：粘贴回调 URL → 换 token → 导入 buddy-switch ----
        if self.path.split("?")[0] == "/__trae/finish":
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8", "replace"))
            except Exception:
                self._send(200, b'{"ok":false,"error":"bad json"}', "application/json; charset=utf-8")
                return
            cb = (body.get("callback") or "").strip()
            if not cb or "authCode" not in cb and "AuthCode" not in cb and "refreshToken" not in cb:
                self._send(200, json.dumps({"ok": False, "error": "回调 URL 里没有 AuthCode/refreshToken"}, ensure_ascii=False).encode(), "application/json; charset=utf-8")
                return
            try:
                result = trae_finish_and_import(cb)
                self._send(200, json.dumps(result, ensure_ascii=False).encode(),
                           "application/json; charset=utf-8")
            except Exception as e:
                log("trae finish 失败: %s" % e)
                self._send(200, json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode(),
                           "application/json; charset=utf-8")
            return
        self._proxy("POST")

    def do_PUT(self):
        if self._is_gateway_path():
            self._proxy_gateway("PUT")
            return
        if not self._authed():
            self._login_page()
            return
        self._proxy("PUT")

    def do_DELETE(self):
        if self._is_gateway_path():
            self._proxy_gateway("DELETE")
            return
        if not self._authed():
            self._login_page()
            return
        self._proxy("DELETE")

    def do_PATCH(self):
        if self._is_gateway_path():
            self._proxy_gateway("PATCH")
            return
        if not self._authed():
            self._login_page()
            return
        self._proxy("PATCH")

    def do_HEAD(self):
        if not self._authed():
            self._send(401, "")
            return
        self._proxy("HEAD")

    # ---------- 反向代理 ----------
    # 签到会立刻改变积分，但积分缓存（CREDITS_TTL）会让页面继续显示旧值，
    # 用户手动签到后要等缓存过期（最多 5 分钟）才更新。这些写操作成功后清掉全部积分缓存。
    CREDITS_BUSTING_PATHS = (
        "/api/checkin", "/api/checkin/all", "/api/checkin/status/query",
        "/api/trae/checkin", "/api/qoder/checkin/claim",
    )

    def _proxy(self, method):
        p = self.path.split("?")[0]
        n = int(self.headers.get("Content-Length") or 0)
        data = self.rfile.read(n) if n > 0 else None
        # ★ 积分秒开：命中缓存立即返回，避免「积分查询中…」长久占位
        credits_key, credits_spec = _credits_key(method, self.path, data)
        if credits_key and _credits_cached_send(self, credits_key):
            return
        url = "http://127.0.0.1:%d%s" % (INNER_PORT, self.path)
        req = urllib.request.Request(url, data=data, method=method)
        # 原样透传 Host / Origin / Referer / Sec-Fetch-*：
        # buddy-switch 的 api_guard 要求 Origin 与 Host 同源，
        # 改写 Host 会让所有写请求 403（cross_origin）。
        for k, v in self.headers.items():
            if k.lower() in ("cookie", "content-length", "connection",
                             "accept-encoding", "sec-fetch-site", "origin", "host"):
                continue  # ★ 丢弃 Origin/Host：反代后外部域名≠容器收到的Host，Origin 会误触发 api_guard 跨域拒绝
            req.add_header(k, v)
        # ★ 强制 Host 用外部可信域名（Altare 转发会把 Host 改成内部地址），
        #   保证 buddy-switch api_guard 的 host 白名单校验通过。
        #   不写 Origin → api_guard 跳过跨域校验（已实测不带 Origin 时通过）。
        import re as _re
        orig_host = self.headers.get("Host") or ""
        if not orig_host or "altare.global:" in orig_host or _re.match(r"^\d+\.\d+\.\d+\.\d+", orig_host):
            orig_host = "buddy-switch.go.altare.global"
        req.add_header("Host", orig_host)
        if self.headers.get("Sec-Fetch-Site"):
            req.add_header("Sec-Fetch-Site", "same-origin")
        req.add_header("X-Forwarded-Host", orig_host)
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = resp.read()
                ct = resp.headers.get("Content-Type", "")
                # ★ 签到成功 → 立刻清空积分缓存，让页面下次刷新拿到真积分
                if p in self.CREDITS_BUSTING_PATHS and 200 <= resp.status < 300:
                    with _credits_lock:
                        _credits_cache.clear()
                    _credits_save_disk()
                    log("签到成功，已清空积分缓存")
                # ★ 把真实拉取的积分结果写进缓存（供后续刷新秒开）
                if credits_key:
                    with _credits_lock:
                        _credits_cache[credits_key] = {
                            "body": body, "ct": ct, "t": __import__("time").time(),
                            "method": method, "path": self.path,
                            "data": credits_spec["data"] if credits_spec else None,
                        }
                    _credits_save_disk()
                body = maybe_inject(body, ct)
                self.send_response(resp.status)
                for k, v in resp.headers.items():
                    if k.lower() in ("transfer-encoding", "connection", "content-length",
                                     "content-encoding", "content-security-policy",
                                     "cache-control", "etag", "last-modified", "expires"):
                        continue
                    self.send_header(k, v)
                # HTML 一律不缓存，确保手机能拿到最新的注入脚本版本
                if "text/html" in (ct or "").lower():
                    self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
                    self.send_header("Pragma", "no-cache")
                elif "/assets/" in self.path:
                    # 构建产物文件名带内容 hash（index-XXXX.js），内容不变文件名不变，
                    # 可长期缓存。否则每次进页面都要重下 ~1MB JS，是首屏慢的主因。
                    self.send_header("Cache-Control", "public, max-age=31536000, immutable")
                    self.send_header("X-BS-Asset-Cache", "HIT")
                else:
                    self.send_header("Cache-Control", "no-cache")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if method != "HEAD":
                    self.wfile.write(body)
        except urllib.error.HTTPError as e:
            body = e.read()
            self.send_response(e.code)
            for k, v in e.headers.items():
                if k.lower() in ("transfer-encoding", "connection", "content-length",
                                 "content-encoding"):
                    continue
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as ex:
            self._send(502, "proxy error: %s" % ex, "text/plain; charset=utf-8")


class TServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


# ============ 启动 buddy-switch ============
os.makedirs(DATA, exist_ok=True)
try:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
except OSError:
    pass
try:
    os.chmod(BIN, 0o755)
except OSError:
    pass  # Docker 里二进制可能只读或已在 PATH
# ★ 白名单：无论环境变量填什么，都强制追加本机 + Altare/Cloudflare 域名，
#   避免网页环境变量填错/被截断导致 api_guard 拒绝（host_not_allowed）。
_raw_hosts = os.environ.get("BS_ALLOWED_HOSTS", "")
_base_hosts = "127.0.0.1,localhost,127.0.0.1:%d" % INNER_PORT
_always = "*.go.altare.global,*.altare.global,bs.baozi6.cc.cd,bs.baozi6.cc.cd:443"
_parts = [p for p in (_base_hosts + "," + _raw_hosts + "," + _always).split(",") if p.strip()]
_env_hosts = ",".join(dict.fromkeys(p.strip() for p in _parts))  # 去重保序
env = dict(os.environ)
env.update({
    "BUDDY_SWITCH_HOME": DATA,
    "BUDDY_SWITCH_HOST": "127.0.0.1",
    "BUDDY_SWITCH_PORT": str(INNER_PORT),
    "BUDDY_SWITCH_ALLOWED_HOSTS": _env_hosts,
    "TZ": "Asia/Shanghai",
})

def run_bs():
    while True:
        f = open(LOG, "a")
        log("启动 buddy-switch :%d" % INNER_PORT)
        p = subprocess.Popen([BIN, "serve", "--no-open"], env=env,
                             stdout=f, stderr=subprocess.STDOUT, cwd=DATA)
        log("pid=%d" % p.pid)
        p.wait()
        log("退出 rc=%s，5s 后重启" % p.returncode)
        time.sleep(5)

threading.Thread(target=run_bs, daemon=True).start()
time.sleep(6)

# ============ 守护签到推送 + Trae 续期（原来由 launcher.py 管，容器里并入 bs.py）============
def _spawn_forever(name, script, logfile):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), script)
    if not os.path.exists(path):
        log("%s 不存在，跳过" % script)
        return
    while True:
        try:
            f = open(os.path.join(BASE, logfile), "a")
            p = subprocess.Popen([sys.executable, path], stdout=f, stderr=subprocess.STDOUT,
                                 cwd=os.path.dirname(path), env=dict(os.environ))
            log("%s 启动 pid=%d" % (name, p.pid))
            p.wait()
            log("%s 退出 rc=%s，10s 后重启" % (name, p.returncode))
        except Exception as e:
            log("%s 启动失败: %s" % (name, e))
        time.sleep(10)

if os.environ.get("BS_DISABLE_WORKERS") != "1":
    threading.Thread(target=_spawn_forever, args=("notify", "checkin_notify.py", "notify.out"), daemon=True).start()
    threading.Thread(target=_spawn_forever, args=("trae_refresh", "trae_refresh.py", "trae_refresh.out"), daemon=True).start()

# ★ 积分缓存：启动时从磁盘加载（重启后仍秒开），并后台定时刷新过期条目。
_credits_load_disk()

def _credits_warm_loop():
    import time as _t
    while True:
        time.sleep(60)
        now = _t.time()
        with _credits_lock:
            stale = [k for k, v in _credits_cache.items() if now - v["t"] > CREDITS_TTL]
        for key in stale[:6]:  # 每轮最多刷 6 个，避免瞬时打满上游
            _credits_revalidate(key)
            time.sleep(1)

threading.Thread(target=_credits_warm_loop, daemon=True).start()

# ★ Trae 模型可用性探测：启动时加载旧结果，后台定期实测过滤坏模型
Handler._trae_probe_load()
threading.Thread(target=Handler._trae_probe_loop, daemon=True).start()

log("登录页监听 0.0.0.0:%d -> 127.0.0.1:%d" % (OUTER_PORT, INNER_PORT))
TServer(("0.0.0.0", OUTER_PORT), Handler).serve_forever()
