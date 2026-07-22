# Tra cứu điểm thi & Tuyển sinh

Nền tảng tra cứu điểm chuẩn đại học, điểm thi THPT, tuyển sinh lớp 10 và hướng nghiệp.

Kiến trúc chi tiết: [`tracuudiemthi_kientruc.md`](./tracuudiemthi_kientruc.md)

> **Dự án chạy native — không dùng Docker.** PostgreSQL và Redis cài trực tiếp trên máy.

---

## Thành phần

| Thư mục | Vai trò | Cổng |
|---|---|---|
| `frontend/` | Next.js 15 — giao diện, SSR/ISR, SEO | 3000 |
| `backend/admin/` | Django — CMS nhập liệu, migration, Ingest API | 8000 |
| `backend/api/` | FastAPI — API đọc phục vụ frontend | 8001 |
| `tools/` | Crawler, mỗi loại dữ liệu là 1 project riêng | — |

**Quy tắc quan trọng:** chỉ Django được chạy migration. FastAPI chỉ đọc. Crawler không kết nối trực tiếp vào database.

---

## Yêu cầu môi trường

| Phần mềm | Phiên bản | Ghi chú |
|---|---|---|
| Python | ≥ 3.11 | |
| Node.js | ≥ 20 | |
| PostgreSQL | ≥ 16 | Cần quyền superuser để tạo extension |
| Redis | ≥ 7 | Trên Windows dùng [Memurai](https://www.memurai.com/) hoặc Redis qua WSL |

---

## Cài đặt

### 1. Tạo file cấu hình

```powershell
Copy-Item .env.example .env
```

Mở `.env` và điền:

- `DJANGO_SECRET_KEY`, `API_INTERNAL_TOKEN`, `CRAWLER_INGEST_TOKEN`, `REVALIDATE_SECRET`
  Sinh chuỗi ngẫu nhiên:
  ```powershell
  $b = New-Object byte[] 32
  [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
  [System.BitConverter]::ToString($b).Replace('-','').ToLower()
  ```
- `POSTGRES_PASSWORD` — mật khẩu PostgreSQL của bạn
- `GEMINI_API_KEYS` — một hoặc nhiều key, phân tách bằng dấu phẩy

> ⚠️ `.env` đã nằm trong `.gitignore`. Không bao giờ commit file này.

### 2. Tạo database

```powershell
psql -U postgres -c "CREATE DATABASE tracuudiemthi;"
psql -U postgres -c "CREATE USER app WITH PASSWORD 'mat_khau_cua_ban';"
psql -U postgres -c "GRANT ALL PRIVILEGES ON DATABASE tracuudiemthi TO app;"

# Bật extension tìm kiếm tiếng Việt — BẮT BUỘC, chạy trước migration
psql -U postgres -d tracuudiemthi -f backend/admin/scripts/init-extensions.sql
```

### 3. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .

# Tạo bảng (chỉ Django được chạy lệnh này)
python admin/manage.py migrate
python admin/manage.py createsuperuser

# Nạp dữ liệu danh mục ban đầu: 34 tỉnh, tổ hợp môn, phương thức xét tuyển
python admin/manage.py seed_danh_muc
```

### 4. Frontend

```powershell
cd frontend
npm install
```

### 5. Crawler

```powershell
cd tools
pip install -e shared
pip install -e crawl-diem-chuan
```

---

## Chạy

Mở **ba** cửa sổ terminal:

```powershell
# 1 — Django (CMS + Ingest API)
cd backend; .\.venv\Scripts\Activate.ps1
python admin/manage.py runserver 8000

# 2 — FastAPI (API đọc)
cd backend; .\.venv\Scripts\Activate.ps1
uvicorn api.main:app --reload --port 8001

# 3 — Next.js
cd frontend
npm run dev
```

| Địa chỉ | Nội dung |
|---|---|
| http://localhost:3000 | Website |
| http://localhost:8000/admin | Trang quản trị dữ liệu |
| http://localhost:8001/docs | Tài liệu API tự sinh |

---

## Chạy crawler

**Luôn chạy thử (`--dry-run`) trước khi chạy thật với một trường mới.** Chế độ này chỉ kiểm tra và báo cảnh báo, không ghi gì vào database.

```powershell
cd tools/crawl-diem-chuan

# Kiểm tra parser với một trường
python run.py --truong BKA --dry-run

# Chạy thật — dữ liệu vào hàng đợi CHỜ DUYỆT, chưa lên website
python run.py --truong BKA

# Chạy toàn bộ trường khai báo trong config/targets.yaml
python run.py --all
```

Sau khi chạy, vào http://localhost:8000/admin → **Ingest** → xem diff và duyệt. Dữ liệu chỉ hiển thị ra website sau khi được duyệt (`verified_at` khác NULL).

---

## Kiểm thử

```powershell
# Backend
cd backend; pytest

# Crawler — dùng HTML snapshot đã lưu, KHÔNG gọi mạng thật
cd tools/crawl-diem-chuan; pytest

# Frontend
cd frontend; npm run test; npm run lint

# Kiểm tra mọi bảng/cột trong database đều có comment (CI sẽ fail nếu thiếu)
cd backend; python admin/manage.py kiem_tra_comment

# Sinh lại từ điển dữ liệu từ comment trong database
python admin/manage.py sinh_tai_lieu_db > ../docs/database.md
```

---

## Kiểm tra SEO — quan trọng nhất

Bài kiểm tra số một: Googlebot phải nhận được **HTML đầy đủ nội dung**, không phải khung rỗng.

```powershell
curl.exe -A "Googlebot" http://localhost:3000/dai-hoc/dai-hoc-bach-khoa-ha-noi/diem-chuan `
  | Select-String "điểm chuẩn"
```

Nếu không thấy bảng điểm trong HTML trả về, trang đó **sẽ không bao giờ được xếp hạng** — dù trên trình duyệt nhìn vẫn bình thường.

---

## Ghi chú cho người mới vào dự án

Đọc theo thứ tự này:

1. [`tracuudiemthi_kientruc.md`](./tracuudiemthi_kientruc.md) mục 3 — **chiến lược dữ liệu và ràng buộc pháp lý**. Đây là phần quyết định dự án làm được gì và không làm được gì.
2. Mục 8 — **Route Manifest**. Hệ thống có ~500.000 URL nhưng chỉ khai báo ~30 pattern; URL thật sinh tự động từ database.
3. `docs/database.md` — từ điển dữ liệu, sinh tự động từ comment trong PostgreSQL.

Ba cạm bẫy hay mắc nhất:

- **Thang điểm khác nhau giữa các phương thức** (THPT 30, HSA 150, TSA 100). Không bao giờ so sánh hay tính trung bình điểm chuẩn giữa hai phương thức khác thang.
- **Dữ liệu `verified_at IS NULL` không được hiển thị ra frontend.** Đó là dữ liệu crawler chưa ai kiểm.
- **Đổi slug phải tạo redirect 301.** Quên là mất toàn bộ thứ hạng SEO của trang đó.
