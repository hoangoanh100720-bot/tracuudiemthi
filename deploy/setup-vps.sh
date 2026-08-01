#!/usr/bin/env bash
#
# Cài đặt VPS lần đầu. CHẠY MỘT LẦN DUY NHẤT, với quyền root.
#
#   sudo bash /srv/tracuudiemthi/deploy/setup-vps.sh tracuudiemthi.vn
#
# ĐIỀU KIỆN TRƯỚC KHI CHẠY
#   1. Repo đã clone về /srv/tracuudiemthi
#   2. File /srv/tracuudiemthi/.env đã có và đã điền đầy đủ giá trị thật
#
# Script này KHÔNG BAO GIỜ ghi đè .env. Bí mật do bạn tự đặt trên server, không
# đi qua git.
#
# Sau lần này, mọi lần cập nhật code dùng deploy/deploy.sh (GitHub Actions gọi
# tự động).

set -euo pipefail

APP_DIR=/srv/tracuudiemthi
APP_USER=tcdt
NODE_MAJOR=20

DOMAIN="${1:-}"
if [[ -z "$DOMAIN" ]]; then
    echo "❌ Thiếu tên miền."
    echo "   Dùng: sudo bash $0 tracuudiemthi.vn"
    exit 1
fi

if [[ $EUID -ne 0 ]]; then
    echo "❌ Phải chạy bằng root: sudo bash $0 $DOMAIN"
    exit 1
fi

# Chỉ tên miền gốc (2 nhãn: oanh.online) mới cần bản ghi www. Tên miền con
# (diemthi.oanh.online) thì "www.diemthi.oanh.online" vô nghĩa — và tệ hơn,
# certbot sẽ fail vì không xác thực được tên không có trong DNS.
if [[ "$(tr -cd '.' <<< "$DOMAIN" | wc -c)" -eq 1 ]]; then
    WWW="www.$DOMAIN"
    CERTBOT_WWW="-d www.$DOMAIN"
else
    WWW=""
    CERTBOT_WWW=""
fi

buoc() { echo ""; echo "═══ $* ═══"; }

# -----------------------------------------------------------------------------
buoc "1/9  Cài gói hệ thống"
# -----------------------------------------------------------------------------
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq \
    git curl ca-certificates \
    nginx \
    postgresql postgresql-contrib \
    redis-server \
    python3 python3-venv python3-dev \
    build-essential \
    certbot python3-certbot-nginx

# Node.js từ NodeSource — bản trong kho Ubuntu quá cũ cho Next.js 15
if ! command -v node >/dev/null || [[ "$(node -v | cut -d. -f1 | tr -d v)" -lt "$NODE_MAJOR" ]]; then
    curl -fsSL "https://deb.nodesource.com/setup_${NODE_MAJOR}.x" | bash -
    apt-get install -y -qq nodejs
fi
echo "Node $(node -v) · npm $(npm -v) · Python $(python3 --version)"

# -----------------------------------------------------------------------------
buoc "2/9  Tạo user chạy ứng dụng"
# -----------------------------------------------------------------------------
# User hệ thống, không đăng nhập được — nếu web bị chiếm quyền thì kẻ tấn công
# cũng không có shell.
if ! id "$APP_USER" >/dev/null 2>&1; then
    useradd --system --create-home --home-dir "/home/$APP_USER" \
            --shell /usr/sbin/nologin "$APP_USER"
    echo "Đã tạo user $APP_USER"
else
    echo "User $APP_USER đã có"
fi

# -----------------------------------------------------------------------------
buoc "3/9  Kiểm tra mã nguồn và cấu hình"
# -----------------------------------------------------------------------------
if [[ ! -d "$APP_DIR/.git" ]]; then
    echo "❌ Chưa thấy repo tại $APP_DIR"
    echo "   Chạy trước:  git clone https://github.com/hoangoanh100720-bot/tracuudiemthi.git $APP_DIR"
    exit 1
fi

if [[ ! -f "$APP_DIR/.env" ]]; then
    cp "$APP_DIR/.env.example" "$APP_DIR/.env"
    chown "$APP_USER:$APP_USER" "$APP_DIR/.env"
    chmod 600 "$APP_DIR/.env"
    echo ""
    echo "❌ Chưa có file .env — vừa tạo sẵn từ .env.example."
    echo "   Mở và điền giá trị thật, rồi chạy lại script này:"
    echo ""
    echo "       nano $APP_DIR/.env"
    echo ""
    echo "   Các biến BẮT BUỘC đổi cho production:"
    echo "       POSTGRES_PASSWORD      mật khẩu database"
    echo "       DJANGO_SECRET_KEY      openssl rand -base64 50"
    echo "       DJANGO_DEBUG=false     ⚠️ để true là lộ toàn bộ cấu hình khi có lỗi"
    echo "       DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1"
    echo "       API_INTERNAL_TOKEN     openssl rand -hex 32"
    echo "       CRAWLER_INGEST_TOKEN   openssl rand -hex 32"
    echo "       REVALIDATE_SECRET      openssl rand -hex 32"
    echo "       NEXT_PUBLIC_SITE_URL=https://$DOMAIN"
    exit 1
fi

chown -R "$APP_USER:$APP_USER" "$APP_DIR"
chmod 600 "$APP_DIR/.env"

# Đọc .env để lấy thông tin database. Chỉ lấy dòng KEY=VALUE, bỏ comment.
set -a
# shellcheck disable=SC1091
source <(grep -E '^[A-Z_]+=' "$APP_DIR/.env")
set +a

for bien in POSTGRES_DB POSTGRES_USER POSTGRES_PASSWORD DJANGO_SECRET_KEY; do
    if [[ -z "${!bien:-}" ]]; then
        echo "❌ Biến $bien trong .env đang rỗng. Điền rồi chạy lại."
        exit 1
    fi
done

if [[ "${DJANGO_DEBUG:-}" == "true" ]]; then
    echo "⚠️  CẢNH BÁO: DJANGO_DEBUG=true trên server production."
    echo "    Mọi lỗi sẽ hiển thị đường dẫn file, biến môi trường và câu SQL ra"
    echo "    trình duyệt. Sửa thành false trong .env."
    exit 1
fi

# -----------------------------------------------------------------------------
buoc "4/9  PostgreSQL"
# -----------------------------------------------------------------------------
systemctl enable --now postgresql

# Tạo role và database nếu chưa có. Chạy lại lần hai không gây lỗi.
sudo -u postgres psql -tAc \
    "SELECT 1 FROM pg_roles WHERE rolname='$POSTGRES_USER'" | grep -q 1 || \
    sudo -u postgres psql -qc \
        "CREATE USER \"$POSTGRES_USER\" WITH PASSWORD '$POSTGRES_PASSWORD';"

sudo -u postgres psql -tAc \
    "SELECT 1 FROM pg_database WHERE datname='$POSTGRES_DB'" | grep -q 1 || \
    sudo -u postgres psql -qc \
        "CREATE DATABASE \"$POSTGRES_DB\" OWNER \"$POSTGRES_USER\";"

# Extension tìm kiếm tiếng Việt — BẮT BUỘC có trước khi migrate.
# Cần quyền superuser nên phải chạy bằng user postgres, không phải user app.
sudo -u postgres psql -q -d "$POSTGRES_DB" \
    -f "$APP_DIR/backend/admin/scripts/init-extensions.sql"

sudo -u postgres psql -q -d "$POSTGRES_DB" \
    -c "GRANT ALL ON SCHEMA public TO \"$POSTGRES_USER\";"

echo "Database $POSTGRES_DB sẵn sàng"

# -----------------------------------------------------------------------------
buoc "5/9  Redis"
# -----------------------------------------------------------------------------
systemctl enable --now redis-server
redis-cli ping

# -----------------------------------------------------------------------------
buoc "6/9  Cài đặt Python và Node"
# -----------------------------------------------------------------------------
sudo -u "$APP_USER" python3 -m venv "$APP_DIR/backend/.venv"
sudo -u "$APP_USER" "$APP_DIR/backend/.venv/bin/pip" install -q --upgrade pip
sudo -u "$APP_USER" "$APP_DIR/backend/.venv/bin/pip" install -q -e "$APP_DIR/backend[prod]"

sudo -u "$APP_USER" bash -c "cd $APP_DIR/frontend && npm ci"

# -----------------------------------------------------------------------------
buoc "7/9  Tạo bảng database"
# -----------------------------------------------------------------------------
sudo -u "$APP_USER" bash -c \
    "cd $APP_DIR/backend/admin && $APP_DIR/backend/.venv/bin/python manage.py migrate --noinput"
sudo -u "$APP_USER" bash -c \
    "cd $APP_DIR/backend/admin && $APP_DIR/backend/.venv/bin/python manage.py collectstatic --noinput"

# -----------------------------------------------------------------------------
buoc "8/9  Đăng ký service"
# -----------------------------------------------------------------------------
install -m 644 "$APP_DIR"/deploy/systemd/tcdt-*.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable tcdt-api tcdt-admin tcdt-web

# API phải sống TRƯỚC khi build frontend: `next build` prerender hàng trăm trang
# bằng cách gọi thẳng vào API. API chết thì build chết giữa chừng.
systemctl restart tcdt-api tcdt-admin
"$APP_DIR/deploy/cho-api.sh"

sudo -u "$APP_USER" bash -c "cd $APP_DIR/frontend && npm run build"
systemctl restart tcdt-web

# -----------------------------------------------------------------------------
buoc "9/9  Nginx"
# -----------------------------------------------------------------------------
sed -e "s/__DOMAIN__/$DOMAIN/g" -e "s/__WWW__/$WWW/g" \
    "$APP_DIR/deploy/nginx/tracuudiemthi.conf" \
    > /etc/nginx/sites-available/tracuudiemthi
ln -sf /etc/nginx/sites-available/tracuudiemthi /etc/nginx/sites-enabled/tracuudiemthi
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx

# Tường lửa: chỉ mở SSH và web. Cổng 3000/8000/8001 KHÔNG được mở ra ngoài —
# chúng chỉ nghe 127.0.0.1, nhưng chặn ở tường lửa là lớp bảo vệ thứ hai.
if command -v ufw >/dev/null; then
    ufw allow OpenSSH  >/dev/null 2>&1 || true
    ufw allow 'Nginx Full' >/dev/null 2>&1 || true
fi

echo ""
echo "═══════════════════════════════════════════════════════════"
echo " ✅ Cài đặt xong. Website đang chạy ở http://$DOMAIN"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo " CÒN 3 VIỆC PHẢI LÀM BẰNG TAY:"
echo ""
echo " 1. Bật HTTPS (chỉ chạy được sau khi tên miền đã trỏ về VPS):"
echo "      sudo certbot --nginx -d $DOMAIN $CERTBOT_WWW"
echo ""
echo " 2. Tạo tài khoản quản trị:"
echo "      cd $APP_DIR/backend/admin"
echo "      sudo -u $APP_USER $APP_DIR/backend/.venv/bin/python manage.py createsuperuser"
echo "    (Trang quản trị KHÔNG mở ra internet. Vào bằng đường hầm SSH —"
echo "     xem $APP_DIR/deploy/README.md)"
echo ""
echo " 3. Nạp dữ liệu danh mục ban đầu:"
echo "      sudo -u $APP_USER $APP_DIR/backend/.venv/bin/python manage.py seed_danh_muc_thuc"
echo ""
echo " Xem log:  journalctl -u tcdt-web -u tcdt-api -u tcdt-admin -f"
echo ""
