#!/usr/bin/env bash
#
# Cập nhật code đang chạy trên VPS. GitHub Actions gọi script này sau mỗi lần
# push vào main. Chạy tay cũng được:
#
#   sudo bash /srv/tracuudiemthi/deploy/deploy.sh
#
# ⚠️ Script KHÔNG đụng vào .env. Đổi cấu hình phải sửa .env trên server rồi
# chạy lại script này.

set -euo pipefail

APP_DIR=/srv/tracuudiemthi
APP_USER=tcdt
PY="$APP_DIR/backend/.venv/bin/python"
PIP="$APP_DIR/backend/.venv/bin/pip"

if [[ $EUID -ne 0 ]]; then
    echo "❌ Phải chạy bằng root (cần systemctl restart)."
    exit 1
fi

nhu_app() { sudo -u "$APP_USER" bash -c "$1"; }
buoc() { echo ""; echo "─── $* ───"; }

cd "$APP_DIR"
CU=$(git rev-parse --short HEAD)

# -----------------------------------------------------------------------------
buoc "Lấy code mới"
# -----------------------------------------------------------------------------
nhu_app "cd $APP_DIR && git fetch --quiet origin main"
# reset --hard: server không bao giờ được sửa code tại chỗ. Mọi thay đổi phải
# đi qua git. Sửa trực tiếp trên server rồi quên là nguồn gốc của những sự cố
# không tài nào tái hiện được ở máy dev.
nhu_app "cd $APP_DIR && git reset --hard --quiet origin/main"
MOI=$(git rev-parse --short HEAD)

if [[ "$CU" == "$MOI" ]]; then
    echo "Không có commit mới ($CU) — vẫn chạy lại để chắc chắn khớp cấu hình."
else
    echo "$CU → $MOI"
    git log --oneline "$CU..$MOI" | sed 's/^/    /'
fi

# -----------------------------------------------------------------------------
buoc "Thư viện"
# -----------------------------------------------------------------------------
nhu_app "$PIP install -q -e $APP_DIR/backend[prod]"
# `npm ci` cài đúng theo package-lock.json — không tự nâng phiên bản như
# `npm install`. Trên server luôn phải dùng ci.
nhu_app "cd $APP_DIR/frontend && npm ci --silent"

# -----------------------------------------------------------------------------
buoc "Database"
# -----------------------------------------------------------------------------
# Chỉ Django được migrate. FastAPI map vào bảng có sẵn.
nhu_app "cd $APP_DIR/backend/admin && $PY manage.py migrate --noinput"
nhu_app "cd $APP_DIR/backend/admin && $PY manage.py collectstatic --noinput --verbosity 0"

# -----------------------------------------------------------------------------
buoc "Khởi động lại backend"
# -----------------------------------------------------------------------------
systemctl restart tcdt-api tcdt-admin
"$APP_DIR/deploy/cho-api.sh"

# -----------------------------------------------------------------------------
buoc "Build frontend"
# -----------------------------------------------------------------------------
# Build SAU khi API đã sống — xem ghi chú trong cho-api.sh.
#
# Build ghi đè .next tại chỗ, nên site có vài giây trả lỗi trong lúc chuyển.
# Chấp nhận được ở quy mô hiện tại; nếu sau này cần zero-downtime thì build ra
# thư mục tạm rồi đổi symlink.
nhu_app "cd $APP_DIR/frontend && npm run build"
systemctl restart tcdt-web

# -----------------------------------------------------------------------------
buoc "Kiểm tra"
# -----------------------------------------------------------------------------
for i in $(seq 1 20); do
    if curl -fsS --max-time 3 -o /dev/null http://127.0.0.1:3000/; then
        echo "✅ Website trả 200 — deploy xong ($MOI)"
        exit 0
    fi
    sleep 1
done

echo "❌ Website không trả 200 sau 20s."
echo "   journalctl -u tcdt-web -n 50 --no-pager"
exit 1
