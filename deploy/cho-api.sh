#!/usr/bin/env bash
#
# Chờ FastAPI trả /health trước khi đi tiếp.
#
# VÌ SAO CẦN
# `next build` prerender hàng trăm trang bằng cách gọi thẳng vào FastAPI. Nếu
# build chạy trong lúc API còn đang khởi động, nó fail với "fetch failed" —
# thông báo không nói gì về nguyên nhân thật, rất mất thời gian lần ra.

set -euo pipefail

SO_LAN=${1:-30}   # số lần thử, mỗi lần cách nhau 1 giây

for i in $(seq 1 "$SO_LAN"); do
    if curl -fsS --max-time 2 http://127.0.0.1:8001/health >/dev/null 2>&1; then
        echo "API sẵn sàng sau ${i}s"
        exit 0
    fi
    sleep 1
done

echo "❌ FastAPI không phản hồi /health sau ${SO_LAN}s."
echo "   Xem lỗi:  journalctl -u tcdt-api -n 50 --no-pager"
exit 1
