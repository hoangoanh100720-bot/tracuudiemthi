# Triển khai lên VPS

Hạ tầng chạy native trên Ubuntu, không Docker — giống môi trường local.

## Sơ đồ

```
        Internet                        Bạn (qua SSH)
            │                                 │
        ┌───▼────┐                            │ đường hầm
        │ Nginx  │ :80/:443 (Let's Encrypt)   │ cổng 8000
        └───┬────┘                            │
            │                                 │
   ╌╌╌╌╌╌╌╌╌│╌╌╌╌╌╌ ranh giới công khai ╌╌╌╌╌╌│╌╌╌╌╌╌╌╌╌
            │                                 │
     ┌──────▼──────┐                  ┌───────▼───────┐
     │  Next.js    │                  │    Django     │
     │  :3000      │                  │    :8000      │
     │  tcdt-web   │                  │  tcdt-admin   │
     └──────┬──────┘                  └───────┬───────┘
            │ localhost                       │
     ┌──────▼──────┐                          │
     │  FastAPI    │                          │
     │  :8001      │◄─── CHỈ đọc         ghi ─┤
     │  tcdt-api   │                          │
     └──────┬──────┘                          │
            │                                 │
       ┌────▼─────────────────────────────────▼────┐
       │        PostgreSQL 16  +  Redis 7          │
       └───────────────────────────────────────────┘
```

**Chỉ Next.js mở ra internet.** Hai service còn lại nghe `127.0.0.1`, không có
block Nginx nào trỏ tới — cố ý:

- **FastAPI** là API nội bộ. Mở ra ngoài là ai cũng rút được toàn bộ database
  điểm chuẩn — tài sản tốn nhiều công nhất của dự án.
- **Django** là service duy nhất ghi được vào database. Không mở ra ngoài thì
  không có form đăng nhập nào để dò mật khẩu, không có bề mặt tấn công.

## Vào trang quản trị Django

Django không có địa chỉ công khai. Mở đường hầm SSH để trỏ cổng 8000 của server
về máy bạn.

**PuTTY:** trước khi bấm Open, vào `Connection` → `SSH` → `Tunnels`, điền:

| Ô | Giá trị |
|---|---|
| Source port | `8000` |
| Destination | `127.0.0.1:8000` |

Bấm **Add**, rồi đăng nhập như bình thường. Giữ cửa sổ PuTTY mở, mở trình duyệt
vào **http://localhost:8000/admin**.

**Dòng lệnh:**

```bash
ssh -L 8000:127.0.0.1:8000 user@ip-vps
```

Đóng PuTTY là đường hầm đóng theo. Không ai ngoài internet chạm được vào đây.

## File trong thư mục này

| File | Vai trò |
|---|---|
| `setup-vps.sh` | Cài đặt lần đầu. Chạy **một lần**, quyền root |
| `deploy.sh` | Cập nhật code. GitHub Actions gọi tự động mỗi lần push |
| `cho-api.sh` | Chờ FastAPI sống trước khi build frontend |
| `systemd/*.service` | Ba service chạy nền |
| `nginx/tracuudiemthi.conf` | Cấu hình Nginx (`__DOMAIN__` được thay lúc setup) |

## Cài đặt lần đầu

```bash
sudo apt-get update && sudo apt-get install -y git
sudo git clone https://github.com/hoangoanh100720-bot/tracuudiemthi.git /srv/tracuudiemthi

# Tạo .env — script sẽ dừng và nhắc nếu chưa có
sudo bash /srv/tracuudiemthi/deploy/setup-vps.sh tencuaban.vn
sudo nano /srv/tracuudiemthi/.env      # điền giá trị thật
sudo bash /srv/tracuudiemthi/deploy/setup-vps.sh tencuaban.vn   # chạy lại
```

Sau đó bật HTTPS, tạo tài khoản admin, nạp danh mục — script in ra ba lệnh này
khi chạy xong.

## Cập nhật code

Push vào `main` là xong. Xem tiến trình ở tab **Actions** trên GitHub.

Chạy tay khi cần:

```bash
sudo bash /srv/tracuudiemthi/deploy/deploy.sh
```

## Vận hành

```bash
# Trạng thái
systemctl status tcdt-web tcdt-api tcdt-admin

# Log trực tiếp
journalctl -u tcdt-web -u tcdt-api -u tcdt-admin -f

# Log một service, 100 dòng cuối
journalctl -u tcdt-api -n 100 --no-pager

# Khởi động lại thủ công
sudo systemctl restart tcdt-web
```

## Kiểm tra sau khi deploy

Bài test số một của dự án — Googlebot phải nhận được HTML đầy đủ:

```bash
curl -A "Googlebot" https://tencuaban.vn/dai-hoc/dai-hoc-bach-khoa-ha-noi \
  | grep -c "điểm chuẩn"
```

Trả về 0 nghĩa là trang render rỗng với bot — trang đó sẽ không bao giờ được
xếp hạng, dù trên trình duyệt nhìn vẫn bình thường.

Kiểm tra API nội bộ **không** lọt ra ngoài (phải timeout hoặc bị từ chối):

```bash
curl --max-time 5 http://tencuaban.vn:8001/health   # phải KHÔNG kết nối được
```

## Sự cố thường gặp

| Triệu chứng | Nguyên nhân |
|---|---|
| Deploy fail ở bước build, log có `fetch failed` | FastAPI chết. `journalctl -u tcdt-api -n 50` |
| Trang trả 502 | `tcdt-web` chưa chạy hoặc build hỏng |
| Admin mất hết CSS | Thiếu `collectstatic`, hoặc WhiteNoise không nằm ngay sau `SecurityMiddleware` |
| Django báo `DisallowedHost` | `DJANGO_ALLOWED_HOSTS` phải có `localhost,127.0.0.1` — vào admin qua đường hầm SSH nên host là localhost |
| Mở localhost:8000 không lên | Quên bật Tunnel trong PuTTY, hoặc đã đóng cửa sổ PuTTY |
| Actions fail ở `kiem-tra` | Lỗi TypeScript hoặc ruff. Chạy `npm run typecheck` và `ruff check` ở máy trước khi push |
