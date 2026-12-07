# Buddy Switch 全家桶（Altare 部署）

在官方 `ghcr.io/nextagentx/buddy-switch` 镜像上叠加：
- `bs.py` — 反代 + 登录页 + 手机适配注入 + 推送/续期守护
- `bs_mobile.js/css` — 移动端适配
- `checkin_notify.py` — 签到推送监控（Bark/Server酱/ntfy/Webhook）
- `trae_refresh.py` — Trae 自动续期

## 架构

```
公网 HTTPS
  ↓
bs.py :26341（登录页 + 反代 + 注入）
  ├─ /__bsmobile.js|css  → 手机适配（内容哈希版本，热更新）
  ├─ /v1/*               → buddy-switch 网关 :57891
  └─ 其它                → buddy-switch webui :57890（仅本机）
```

容器内进程：
1. `buddy-switch serve --no-open`（bs.py 守护）
2. `checkin_notify.py`（签到推送，60s 轮询）
3. `trae_refresh.py`（Trae JWT 续期，6h）

## 环境变量

| 变量 | 默认 | 说明 |
|---|---|---|
| `BS_BIN` | `/usr/local/bin/buddy-switch` | 二进制路径 |
| `BUDDY_SWITCH_HOME` | `/data` | 数据目录（持久） |
| `INNER_PORT` | `57890` | buddy-switch 内部端口 |
| `OUTER_PORT` | `26341` | bs.py 对外端口 |
| `BS_ALLOWED_HOSTS` | 内置默认 | api_guard 白名单（**必须加你的域名**） |
| `BS_DISABLE_WORKERS` | - | 设 `1` 可关掉推送/续期守护 |

## 部署

```bash
altr docker create buddy-switch ghcr.io/qa q60/buddyswitch-altare:latest \
  --port 26341 --location sg-sgp --memory 2048 --disk 10240 \
  -e BS_ALLOWED_HOSTS=127.0.0.1,localhost,你的域名,你的域名:443
```

## 数据迁移

数据在 `/data`，从旧机器拷：
- `bs/data/.buddy-switch/` — 账号库
- `trae_account.json` — Trae 设备凭据（含私钥，**关键**）
- `notify.conf` / `notify.state` — 推送配置和去重状态
