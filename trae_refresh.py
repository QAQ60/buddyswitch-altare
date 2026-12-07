#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Trae 账号自动续期 —— 用自造设备密钥 refresh 换新 JWT，回写 buddy-switch。

背景：网页加号的 Trae 账号设备密钥存在服务器，但 buddy-switch 账号库没有设备绑定，
它自己续期会 20403/20405。本脚本用保存的密钥续期，把新 JWT 通过 API 回写。

账号凭据：trae_account.json（网页 /__trae/finish 加号时写入）
流程（每 6 小时）：
  1. 读 trae_account.json（accessToken/refreshToken/设备密钥）
  2. CK.refresh(refreshToken, keys) → 新 accessToken + 新 refreshToken
  3. POST /api/trae/accounts/update {userId, jwt, name} 回写 buddy-switch
  4. 更新 trae_account.json（新 token + saved_at）
"""
import json
import os
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import trae_checkin as CK

ACCOUNT_FILE = os.path.join(BASE, "trae_account.json")
BS_API = "http://127.0.0.1:26342/api/trae/accounts/update"
INTERVAL = 6 * 3600   # 6 小时


def log(msg):
    print("[trae-refresh] %s %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg), flush=True)


def load_account():
    try:
        with open(ACCOUNT_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def save_account(a):
    tmp = ACCOUNT_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(a, f, ensure_ascii=False, indent=2)
    os.replace(tmp, ACCOUNT_FILE)


def write_back_jwt(uid, jwt, name):
    """回写新 JWT 到 buddy-switch 账号库。"""
    payload = json.dumps({"userId": uid, "jwt": "Cloud-IDE-JWT " + jwt,
                          "name": name}).encode()
    req = urllib.request.Request(BS_API, data=payload, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Host", "bs.baozi6.cc.cd")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.status


def refresh_once():
    a = load_account()
    if not a:
        log("无 trae_account.json，跳过");
        return
    keys = {"privateKeyPem": a.get("deviceKeyPem", ""),
            "publicKeyPem": a.get("devicePubPem", ""),
            "deviceId": a.get("deviceId", ""),
            "machineId": a.get("machineId", "")}
    if not keys["privateKeyPem"] or not a.get("refreshToken"):
        log("凭据不全，跳过")
        return
    try:
        new_access, new_refresh, err = CK.refresh(a["refreshToken"], keys)
    except Exception as e:
        log("refresh 异常: %s" % e)
        return
    if not new_access:
        log("refresh 失败: %s" % err)
        return
    try:
        write_back_jwt(a["uid"], new_access, a.get("name", ""))
        a["accessToken"] = new_access
        a["refreshToken"] = new_refresh or a["refreshToken"]
        a["saved_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_account(a)
        log("续期成功: %s (%s)" % (a.get("name"), a["uid"]))
    except Exception as e:
        log("回写失败: %s" % e)


def main():
    log("续期监控启动，间隔 %d 小时" % (INTERVAL // 3600))
    # 启动后先等 30 秒（让 buddy-switch 就绪），首次不立即 refresh
    time.sleep(30)
    while True:
        refresh_once()
        time.sleep(INTERVAL)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
