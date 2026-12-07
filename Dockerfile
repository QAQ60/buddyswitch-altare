# =============================================================================
# Buddy Switch 全家桶镜像（Zeabur / Altare 部署用）
#
# 在官方 ghcr.io/nextagentx/buddy-switch 镜像之上，叠加：
#   · bs.py             —— 反代 + 登录页 + 手机适配注入 + 推送/续期守护
#   · bs_mobile.js/css  —— 移动端适配
#   · checkin_notify.py —— 签到推送监控
#   · trae_refresh.py   —— Trae 自动续期（依赖 trae_checkin.py）
#
# bs.py 对外端口读取 Zeabur 注入的 $PORT（默认 26341），
# 内部 buddy-switch 跑 57890，数据在 /data。
# =============================================================================
FROM ghcr.io/nextagentx/buddy-switch:latest

ENV BS_BIN=/usr/local/bin/buddy-switch \
    BUDDY_SWITCH_HOME=/data \
    INNER_PORT=57890 \
    PORT=26341 \
    TZ=Asia/Shanghai

# Zeabur 会把流量转发到 $PORT；显式 EXPOSE 保持一致
EXPOSE 26341

USER root

# 官方镜像是 debian:bookworm-slim，用 apt 装 python3
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 ca-certificates curl \
    && rm -rf /var/lib/apt/lists/* \
    && python3 --version

WORKDIR /app

COPY bs.py /app/bs.py
COPY bs_mobile.js /app/bs_mobile.js
COPY bs_mobile.css /app/bs_mobile.css
COPY checkin_notify.py /app/checkin_notify.py
COPY trae_refresh.py /app/trae_refresh.py
COPY trae_checkin.py /app/trae_checkin.py
COPY notify.conf /app/notify.conf

# bs.py 是总守护：内部起 buddy-switch 再起反代 + 推送/续期守护。
ENTRYPOINT []
CMD ["python3", "/app/bs.py"]
