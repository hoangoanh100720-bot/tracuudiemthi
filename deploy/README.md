# Triển khai lên VPS

Hạ tầng chạy native trên Ubuntu, không Docker — giống môi trường local.

## Sơ đồ

```
                    Internet
                       │
                   ┌───▼────┐
                   │ Nginx  │  :80 / :443  (Let's Encrypt)
                   └───┬────┘
          ┌────────────┴────────────┐
          │                         │
   tencuaban.vn              admin.tencuaban.vn
          │                         │
   ┌──────▼──────┐          ┌───────▼───────┐
   │  Next.js    │          │    Django     │
   │  :3000      │          │    :8000      │
   │  tcdt-web   │          │  tcdt-admin   │
   └──────┬──────┘          └───────┬───────┘
          │ localhost               │
   ┌──────▼──────┐                  │
   │  FastAPI    │                  │
   │  :8001      │◄─── CHỈ đọc      │ ghi
   │  tcdt-api   │                  │
   └──────┬──────┘                  │
          │                         │
     ┌────▼─────────────────────────▼────┐
     │      PostgreSQL 16  +  Redis 7    │
     └───────────────────────────────────┘
```

**FastAPI (:8001) không có block Nginx nào trỏ tới — cố ý.** Đó là API nội bộ;
mở ra internet là bất kỳ ai cũng rút được toàn bộ database điểm chuẩn.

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
| Admin mất hết CSS | Thiếu `collectstatic`, hoặc sai đường dẫn `alias` trong Nginx |
| Django báo `DisallowedHost` | Thiếu `admin.tencuaban.vn` trong `DJANGO_ALLOWED_HOSTS` |
| Actions fail ở `kiem-tra` | Lỗi TypeScript hoặc ruff. Chạy `npm run typecheck` và `ruff check` ở máy trước khi push |
