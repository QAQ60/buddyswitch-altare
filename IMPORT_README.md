# 新容器数据导入清单

Altare 容器创建、拿到 HTTPS 地址后，需要导入：

## 1. 账号库（5 个账号）
用 buddy-switch 的导入 API：
- WorkBuddy 2 个：`backup_nodaroo/api_accounts_wb_cn.json`
- Trae 2 个：`backup_nodaroo/api_accounts_trae_cn.json`
- Qoder 1 个：`backup_nodaroo/api_accounts_qoder_cn.json`

端点（见记忆）：
- `POST /api/trae/accounts/import`  body `{fileText, indexes, variant:"cn"}`
- WorkBuddy / Qoder 用各自 import 端点

## 2. Trae 设备凭据（关键！含私钥）
`backup_nodaroo/trae_account.json`（拾壹，uid 4114811043447540）
→ 上传到新容器 `/app/trae_account.json`，trae_refresh.py 才能续期。

## 3. 推送配置
`backup_nodaroo/notify.conf`（Bark 等）
→ 上传到新容器 `/app/notify.conf`

## 4. 网关密钥
`backup_nodaroo/api_gateway_keys.json`
→ 通过网关 API 重新导入，保证 API Key 不变。

## 5. 域名白名单
环境变量 `BS_ALLOWED_HOSTS` 要包含新的 HTTPS 域名：
`127.0.0.1,localhost,<app>.go.altare.global,bs.baozi6.cc.cd`

## 注意
- 数据在 /data（Data folder），重建容器时保留。
- 导入账号后验证：积分、签到状态、备注是否都在。
