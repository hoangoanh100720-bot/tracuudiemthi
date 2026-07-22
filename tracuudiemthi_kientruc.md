# Kiến trúc hệ thống — Nền tảng Tra cứu Điểm thi & Tuyển sinh

> Tài liệu kiến trúc tổng thể. Đối tượng đọc: dev triển khai, người vận hành dữ liệu, người phụ trách SEO.
> Cập nhật: 22/07/2026

---

## Mục lục

1. [Tổng quan & mục tiêu](#1-tổng-quan--mục-tiêu)
2. [Phân tích đối thủ & lợi thế cạnh tranh](#2-phân-tích-đối-thủ--lợi-thế-cạnh-tranh)
3. [Chiến lược dữ liệu & ràng buộc pháp lý](#3-chiến-lược-dữ-liệu--ràng-buộc-pháp-lý)
4. [Kiến trúc tổng thể](#4-kiến-trúc-tổng-thể)
5. [Cấu trúc thư mục repo](#5-cấu-trúc-thư-mục-repo)
6. [Cấu hình môi trường — 1 file `.env`](#6-cấu-hình-môi-trường--1-file-env)
7. [Thiết kế cơ sở dữ liệu](#7-thiết-kế-cơ-sở-dữ-liệu)
8. [Route Manifest & URL Generator](#8-route-manifest--url-generator)
9. [Chiến lược SEO kỹ thuật](#9-chiến-lược-seo-kỹ-thuật)
10. [Thiết kế API](#10-thiết-kế-api)
11. [Kiến trúc crawler & luồng ingest](#11-kiến-trúc-crawler--luồng-ingest)
12. [Quy ước comment code & database](#12-quy-ước-comment-code--database)
13. [Hạ tầng, cache & kịch bản chịu tải](#13-hạ-tầng-cache--kịch-bản-chịu-tải)
14. [Lộ trình triển khai & rủi ro](#14-lộ-trình-triển-khai--rủi-ro)

---

## 1. Tổng quan & mục tiêu

### 1.1 Sản phẩm

Nền tảng tra cứu điểm thi và thông tin tuyển sinh Việt Nam, phủ toàn bộ vòng đời của một học sinh:

| Mảng | Nội dung |
|---|---|
| **Đại học / Cao đẳng** | Điểm chuẩn, đề án tuyển sinh, học phí, chỉ tiêu, mã ngành, tổ hợp môn |
| **THPT** | Điểm thi tốt nghiệp, phổ điểm, xếp hạng, thống kê theo tỉnh |
| **Lớp 10** | Điểm chuẩn vào 10 theo từng Sở GD&ĐT |
| **ĐGNL / ĐGTD** | HSA (ĐHQG Hà Nội), TSA (ĐH Bách khoa HN), V-ACT (ĐHQG TP.HCM) |
| **Hướng nghiệp** | Thư viện ngành nghề, trắc nghiệm MBTI/Holland, mức lương tham khảo |

### 1.2 Stack công nghệ

| Tầng | Công nghệ | Lý do |
|---|---|---|
| Frontend | **Next.js 15 App Router** (SSR/ISR) | HTML render sẵn cho Googlebot — bắt buộc để SEO |
| CMS / Ghi | **Django 5 + DRF** | Django Admin tiết kiệm hàng tháng dev CMS nhập liệu |
| API đọc | **FastAPI** (async) | Chịu burst ngày công bố điểm |
| Database | **PostgreSQL 16** | Partition theo năm, `pg_trgm` + `unaccent` cho search tiếng Việt |
| Cache / Queue | **Redis + Celery** | Cache-aside, lịch chạy crawler |
| CDN / WAF | **Cloudflare** | Tuyến phòng thủ đầu tiên ngày cao điểm |
| Crawler | **Python + Scrapy/httpx** | Mỗi loại data = 1 project độc lập trong `tools/` |

### 1.3 Mục tiêu đo được

| Chỉ tiêu | Mốc |
|---|---|
| URL được Google index | ≥ 300.000 trong 12 tháng |
| Core Web Vitals | LCP < 2.5s · INP < 200ms · CLS < 0.1 (p75) |
| Uptime ngày công bố điểm | ≥ 99,9% với ≥ 50.000 RPS |
| Độ sâu crawl | Mọi URL ≤ 3 click từ trang chủ |
| Độ chính xác dữ liệu | 100% bản ghi có `source_url` + `verified_at` |

### 1.4 Bối cảnh thời điểm ⚠️

Hôm nay **22/07/2026**. Điểm thi THPT 2026 đã công bố; **điểm chuẩn ĐH 2026 công bố ~10–13/08/2026** — còn khoảng 3 tuần.

Google cần 2–4 tuần để index và xếp hạng trang mới ⇒ **nội dung phải online trong 7–10 ngày tới** mới kịp đón sóng. Đây là lý do Sprint 0 (mục 14) cắt phạm vi rất mạnh.

Nếu lỡ mùa 2026, cửa sổ lớn kế tiếp: **tháng 3/2027** (đề án tuyển sinh) và **tháng 6/2027** (lớp 10).

---

## 2. Phân tích đối thủ & lợi thế cạnh tranh

### 2.1 Hiện trạng thị trường

| Đối thủ | Điểm mạnh | Lỗ hổng khai thác được |
|---|---|---|
| `diemthi.tuyensinh247.com` | Đầy đủ nhất: 11+ công cụ, điểm chuẩn, đề án, quy đổi điểm | URL đuôi `.html` phẳng, UX cũ, không có trang cho truy vấn long-tail |
| `diemthi.vnexpress.net` | Có data gốc từ Bộ, phổ điểm, top 500, xếp hạng tỉnh | **Chỉ sống ~2 tuần/năm**, không có nội dung evergreen, không có trang trường/ngành |
| `diemthi.hocmai.vn` | Tìm theo điểm, theo học phí, MBTI | Dữ liệu điểm chuẩn mỏng, ít năm lịch sử |
| `tuyensinhso.vn` | Thư viện 299+ ngành | Gần như không cập nhật, nội dung tĩnh |

### 2.2 Ba lợi thế chiến lược

**① Dữ liệu điểm chuẩn lịch sử sâu (10 năm × mọi ngành × mọi phương thức)**
Không đối thủ nào làm đủ. Đây là nội dung *evergreen* — tạo traffic quanh năm, khác hẳn điểm thi cá nhân chỉ sống 2 tuần.

**② Trang long-tail render tĩnh**
Các truy vấn kiểu *"24 điểm khối A00 học trường nào"*, *"25 điểm có đỗ Công nghệ thông tin không"* có volume rất lớn mùa xét tuyển. Đối thủ chỉ trả về **trang tìm kiếm động** → Googlebot không index được. Ta render sẵn với dữ liệu thật ⇒ gần như thắng chắc.

**③ Xử lý đúng việc sáp nhập tỉnh**
Từ 01/07/2025 Việt Nam còn **34 đơn vị hành chính cấp tỉnh** (từ 63). Dữ liệu lịch sử gắn với tỉnh cũ. Đối thủ đang lỗi chỗ này — ta làm bảng ánh xạ + 301 redirect để thu toàn bộ traffic từ tên tỉnh cũ.

---

## 3. Chiến lược dữ liệu & ràng buộc pháp lý

> Đây là rủi ro sống-còn của dự án. Phải tách thành **2 lane pháp lý hoàn toàn khác nhau**.

### 3.1 Lane A — Dữ liệu tổng hợp/công khai ✅ (moat thật sự)

**Phạm vi:** điểm chuẩn, đề án tuyển sinh, chỉ tiêu, mã ngành, tổ hợp, học phí, phổ điểm dạng thống kê, lịch tuyển sinh.

- Là **dữ kiện công khai** do chính các trường công bố → tổng hợp hợp pháp.
- **Không chứa dữ liệu cá nhân** → không vướng Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân.
- Nguồn: website ~450 trường ĐH/CĐ, cổng Bộ GD&ĐT, 34 Sở GD&ĐT.
- **90% giá trị SEO nằm ở đây. Dồn toàn lực vào lane này.**

### 3.2 Lane B — Điểm thi cá nhân theo SBD ⚠️

**Ràng buộc thực tế:**
- Bộ GD&ĐT **chỉ cấp dữ liệu cho cơ quan báo chí**, kèm cam kết *"không sử dụng với mục đích thương mại"*. Site free + quảng cáo là hoạt động thương mại ⇒ khó xin cấp trực tiếp.
- **Scrape hàng loạt cổng tra cứu để dựng DB `SBD → điểm` là rủi ro pháp lý cao**: xử lý dữ liệu cá nhân của ~1,2 triệu thí sinh mà không có sự đồng ý. **Không khuyến nghị.**

**Ba đường hợp pháp, theo thứ tự ưu tiên:**

| # | Cách làm | Đánh giá |
|---|---|---|
| 1 | **Proxy không lưu trữ** — user nhập SBD → backend gọi nguồn chính thức real-time → hiển thị → **không ghi DB** | Có tính năng, không tích trữ PII. Khuyến nghị |
| 2 | **Hợp tác cơ quan báo chí** đã được Bộ cấp data (co-branding, đổi hạ tầng lấy quyền truy cập) | Tốt nhất nếu đàm phán được |
| 3 | **User tự nhập điểm** để dùng công cụ tư vấn | Tốt hơn cho retention: first-party data hợp pháp, có consent |

**Nguyên tắc kiến trúc:** module `score-lookup` là **adapter độc lập**, bật/tắt/đổi nguồn mà không đụng phần còn lại của hệ thống. **Dự án không được phụ thuộc vào việc có data gốc.**

### 3.3 Quy mô dữ liệu

```
1.203.668 thí sinh (2026 — kỷ lục) × ~5 môn ≈ 6.000.000 dòng điểm/năm
10 năm lịch sử                              ≈ 60.000.000 dòng
```

PostgreSQL partition theo năm là đủ. Chưa cần rời khỏi Postgres.

---

## 4. Kiến trúc tổng thể

```
                        ┌──────────────────────────────────────┐
      Người dùng ─────► │   Cloudflare — CDN + WAF + Cache      │
      Googlebot         │   Cache HTML, rate-limit, waiting room│
                        └────────────────┬─────────────────────┘
                                         ▼
                        ┌──────────────────────────────────────┐
                        │  frontend/  — Next.js 15 App Router   │
                        │  • ISR + on-demand revalidate         │
                        │  • generateMetadata + JSON-LD         │
                        │  • RSC, Node runtime                  │
                        └────────────────┬─────────────────────┘
                                         │ HTTP nội bộ (API_INTERNAL_TOKEN)
                                         ▼
        ┌────────────────────────────────────────────────────────────┐
        │                        backend/                             │
        │  ┌──────────────────────┐    ┌──────────────────────────┐  │
        │  │ api/  FastAPI        │    │ admin/  Django + DRF      │  │
        │  │ • READ-ONLY          │    │ • CMS nhập liệu           │  │
        │  │ • Cache-aside Redis  │    │ • Import Excel/CSV        │  │
        │  │ • Internal linking   │    │ • Ingest API + duyệt data │  │
        │  │ • Route params API   │    │ • Nguồn sự thật migration │  │
        │  └──────────┬───────────┘    └────────┬─────────────────┘  │
        └─────────────┼─────────────────────────┼────────────────────┘
                      │ đọc                     │ ghi
                      ▼                         ▼
        ┌─────────────────────┐       ┌─────────────────────┐
        │ PostgreSQL replica  │◄──────│ PostgreSQL primary  │
        │ (phục vụ FastAPI)   │ repl. │ partition by year   │
        └─────────────────────┘       └──────────┬──────────┘
                                                 ▲ Ingest API (HTTP)
                                                 │ KHÔNG kết nối DB trực tiếp
                        ┌────────────────────────┴──────────────────┐
                        │  tools/ — mỗi loại data = 1 project riêng  │
                        │  crawl-diem-chuan · crawl-truong ·         │
                        │  crawl-nganh · crawl-de-an · crawl-lop10 · │
                        │  crawl-dgnl · crawl-hoc-phi · crawl-pho-diem│
                        └───────────────────────────────────────────┘
```

### 4.1 Vì sao hybrid Django + FastAPI

- **95% traffic là đọc** (Googlebot + user tra cứu) → FastAPI async xử lý burst tốt.
- **Nhập liệu là việc thủ công nặng hàng tuần** (điểm chuẩn, đề án) → Django Admin có sẵn, tiết kiệm hàng tháng công sức dev CMS.

**Ràng buộc bắt buộc để tránh hỗn loạn:**

| Quy tắc | Chi tiết |
|---|---|
| Một database duy nhất | Cả hai service dùng chung 1 PostgreSQL |
| Django là nguồn sự thật của schema | **Chỉ Django chạy migration.** FastAPI dùng SQLAlchemy 2.0 map vào bảng có sẵn, không tự tạo bảng |
| FastAPI read-only | Kết nối bằng DB user chỉ có quyền `SELECT`. Ràng buộc ở tầng database, không chỉ ở code |
| tools/ không chạm DB | Mọi ghi đi qua Ingest API của Django |

---

## 5. Cấu trúc thư mục repo

```
e:\tracuudiemthi\
├── .env                        # ⭐ FILE DUY NHẤT cấu hình FE + BE + tools
├── .env.example                # Template commit lên git (.env vào .gitignore)
├── Makefile                    # Lệnh tắt: make dev, make migrate, make seed
├── README.md                   # Hướng dẫn cài đặt native (KHÔNG dùng Docker)
├── tracuudiemthi_kientruc.md   # Tài liệu này
│
├── frontend/                   # ══════ Next.js 15 App Router ══════
│   ├── src/app/
│   │   ├── (marketing)/        # gioi-thieu, nguon-du-lieu, lien-he
│   │   ├── dai-hoc/[slug]/
│   │   ├── nganh-hoc/[slug]/
│   │   ├── to-hop-mon/[ma]/
│   │   ├── diem-thi-thpt/[nam]/
│   │   ├── lop-10/[tinh]/
│   │   ├── cong-cu/            # Client Component — noindex
│   │   └── sitemaps/           # Route handler trả sitemap index
│   ├── src/components/
│   ├── src/lib/
│   │   ├── api.ts              # Client gọi FastAPI (type sinh từ OpenAPI)
│   │   ├── env.ts              # ⭐ Validate env bằng zod, fail-fast
│   │   └── seo/
│   │       ├── routes.manifest.ts   # ⭐ Nguồn sự thật của toàn bộ route (mục 8)
│   │       ├── metadata.ts          # Helper generateMetadata
│   │       └── jsonld.ts            # Builder cho từng loại schema.org
│   ├── next.config.ts          # ⭐ Nạp ../.env (xem mục 6.2)
│   └── package.json
│
├── backend/                    # ══════════ Python ══════════
│   ├── admin/                  # Django + DRF — CMS, migration, ingest
│   │   ├── config/settings.py  # ⭐ Đọc ../../.env qua django-environ
│   │   ├── apps/
│   │   │   ├── catalog/        # provinces, universities, majors, combos
│   │   │   ├── admissions/     # benchmark_scores, schemes, conversions
│   │   │   ├── exams/          # score_distributions, aptitude
│   │   │   ├── highschool/     # lớp 10
│   │   │   ├── ingest/         # ⭐ Nhận data từ tools/ + hàng đợi duyệt
│   │   │   └── seo/            # redirects, meta overrides, sitemap job
│   │   └── manage.py
│   ├── api/                    # FastAPI — read-only
│   │   ├── main.py
│   │   ├── core/config.py      # ⭐ pydantic-settings đọc ../../.env
│   │   ├── models/             # SQLAlchemy 2.0 — KHÔNG migration
│   │   ├── routers/
│   │   └── services/
│   │       ├── cache.py        # Cache-aside Redis
│   │       ├── linking.py      # Internal-linking engine (mục 9.5)
│   │       └── route_params.py # Cấp param cho URL generator (mục 8.3)
│   ├── shared/                 # Dùng chung admin/ và api/
│   │   ├── constants.py        # Mã tổ hợp, phương thức xét tuyển
│   │   └── slugify_vi.py       # Chuẩn hoá slug tiếng Việt (tools/ cũng dùng)
│   ├── pyproject.toml
│   └── tests/
│
├── tools/                      # ═══ MỖI LOẠI DATA = 1 PROJECT RIÊNG ═══
│   ├── shared/                 # Thư viện chung (cài dạng editable package)
│   │   ├── http.py             # Session, retry, rate-limit, User-Agent
│   │   ├── ingest_client.py    # ⭐ Đẩy data về backend/admin/apps/ingest
│   │   ├── parser.py           # Chuẩn hoá điểm, tên trường, mã ngành
│   │   ├── diff.py             # So với lần trước → chỉ gửi thay đổi
│   │   └── report.py           # Log + tỉ lệ parse thành công
│   ├── crawl-diem-chuan/       # Ưu tiên #1
│   │   ├── spiders/            # 1 file/trường hoặc /nhóm layout giống nhau
│   │   ├── config/targets.yaml # ⭐ Khai báo URL + selector từng trường
│   │   ├── tests/fixtures/     # HTML snapshot — test không gọi mạng thật
│   │   ├── run.py
│   │   └── README.md           # Nguồn, tần suất, cách thêm trường mới
│   ├── crawl-truong/           # Hồ sơ trường: mã, địa chỉ, website, logo
│   ├── crawl-nganh/            # Danh mục ngành + mã ngành cấp 7
│   ├── crawl-de-an/            # Đề án tuyển sinh (PDF → text → structured)
│   ├── crawl-hoc-phi/          # Học phí, chỉ tiêu
│   ├── crawl-lop10/            # Điểm chuẩn lớp 10 — 34 Sở GD&ĐT
│   ├── crawl-dgnl/             # HSA, TSA, V-ACT
│   ├── crawl-pho-diem/         # Phổ điểm thống kê (KHÔNG có PII)
│   └── README.md               # Bảng tổng hợp: project nào crawl gì, lịch chạy
│
└── docs/
    ├── database.md             # ⭐ Từ điển dữ liệu SINH TỰ ĐỘNG từ DB comment
    ├── seo-checklist.md
    └── data-sources.md         # Nguồn từng loại data + căn cứ pháp lý
```

### 5.1 Vì sao mỗi crawler là một project riêng

Mỗi loại dữ liệu có **mùa vụ, nguồn và đặc thù kỹ thuật khác hẳn nhau**:

| Project | Nguồn | Mùa chạy | Đặc thù |
|---|---|---|---|
| `crawl-diem-chuan` | ~450 site trường | **Mỗi giờ, 10–20/08** | Bùng nổ ngắn, mỗi trường một layout |
| `crawl-de-an` | PDF của trường | Tháng 3–4 | Cần PDF/OCR — dependency nặng |
| `crawl-lop10` | 34 Sở GD&ĐT | Tháng 6–7 | Lệch pha hoàn toàn với ĐH |
| `crawl-nganh` | Thông tư Bộ GD&ĐT | 1–2 lần/năm | Gần như tĩnh |
| `crawl-pho-diem` | Cổng Bộ GD&ĐT | Tháng 7 | Dữ liệu thống kê, khối lượng lớn |

**Lợi ích của việc tách:**
- Crawler điểm chuẩn hỏng **không kéo sập** crawler lớp 10.
- Dependency cô lập — PDF parser nặng chỉ cài cho `crawl-de-an`.
- Deploy, scale, đặt lịch độc lập.
- Người mới đọc `tools/README.md` là biết ngay ai crawl cái gì.

---

## 6. Cấu hình môi trường — 1 file `.env`

### 6.1 Nội dung `.env` (đặt ở thư mục gốc)

```bash
# ============================================================
# .env — Cấu hình dùng chung cho frontend, backend và tools
#
# QUY ƯỚC TIỀN TỐ:
#   POSTGRES_ / REDIS_  → hạ tầng, dùng chung
#   DJANGO_             → chỉ backend/admin
#   API_                → chỉ backend/api
#   CRAWLER_            → chỉ tools/
#   NEXT_PUBLIC_        → ⚠️ LỘ RA TRÌNH DUYỆT — tuyệt đối không để bí mật
# ============================================================

# ---------- Hạ tầng dùng chung ----------
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=tracuudiemthi
POSTGRES_USER=app
POSTGRES_PASSWORD=doi_mat_khau_nay
POSTGRES_REPLICA_HOST=localhost      # FastAPI đọc từ replica
REDIS_URL=redis://localhost:6379/0

# ---------- backend/admin (Django) ----------
DJANGO_SECRET_KEY=
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# ---------- backend/api (FastAPI) ----------
API_PORT=8001
API_CACHE_TTL=3600
API_INTERNAL_TOKEN=                  # Frontend gọi API nội bộ bằng token này

# ---------- tools/ (crawler) ----------
CRAWLER_INGEST_URL=http://localhost:8000/api/ingest/
CRAWLER_INGEST_TOKEN=
CRAWLER_RATE_LIMIT=2                 # req/giây/domain — tôn trọng site trường
CRAWLER_USER_AGENT=TraCuuDiemThiBot/1.0 (+https://domain.vn/bot)

# ---------- frontend (Next.js) ----------
# Biến server-side — KHÔNG lộ ra browser
API_INTERNAL_URL=http://localhost:8001
REVALIDATE_SECRET=                   # Django gọi để on-demand revalidate
# Biến public — ⚠️ inline vào JS bundle, ai cũng đọc được
NEXT_PUBLIC_SITE_URL=http://localhost:3000
NEXT_PUBLIC_GA_ID=
NEXT_PUBLIC_ADSENSE_CLIENT=
```

### 6.2 Cách từng thành phần nạp file này

> Đây là phần **có bẫy kỹ thuật thật**, làm sai sẽ mất nhiều giờ debug.

**Django** — `django-environ`, trỏ lên 2 cấp:
```python
# backend/admin/config/settings.py
env = environ.Env()
environ.Env.read_env(BASE_DIR.parent.parent / ".env")
```

**FastAPI** — `pydantic-settings`, có validate kiểu:
```python
# backend/api/core/config.py
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parents[3] / ".env",
        extra="ignore",   # Bỏ qua biến của FE/tools nằm cùng file
    )
```

**tools/** — mỗi project dùng chung `tools/shared/config.py`, cũng trỏ về `.env` gốc.

**Next.js** — ⚠️ Next **không tự đọc `.env` nằm ngoài thư mục `frontend/`**. Phải nạp thủ công:
```ts
// frontend/next.config.ts
import { config } from "dotenv";
import path from "node:path";

config({ path: path.resolve(__dirname, "../.env") });

export default {
  // Biến NEXT_PUBLIC_* PHẢI liệt kê tường minh thì mới được inline vào bundle.
  // Thiếu dòng nào ở đây → biến đó là undefined ở phía client, dù .env có giá trị.
  env: {
    NEXT_PUBLIC_SITE_URL: process.env.NEXT_PUBLIC_SITE_URL!,
    NEXT_PUBLIC_GA_ID: process.env.NEXT_PUBLIC_GA_ID!,
    NEXT_PUBLIC_ADSENSE_CLIENT: process.env.NEXT_PUBLIC_ADSENSE_CLIENT!,
  },
};
```

> **Không dùng Docker.** Toàn bộ dự án chạy native: PostgreSQL và Redis cài trực tiếp trên máy, Python dùng venv, frontend dùng npm. Lý do là mọi thành phần đều đọc cùng một `.env` bằng đường dẫn tương đối tới gốc repo — thêm một lớp container chỉ làm phức tạp việc ánh xạ đường dẫn mà không đem lại lợi ích gì ở quy mô này. Xem `README.md` để biết cách cài đặt.

### 6.3 🔒 Đánh đổi bảo mật của việc dùng chung 1 file

Tiến trình build frontend sẽ **nhìn thấy** `POSTGRES_PASSWORD`. Giá trị này không lọt vào bundle (chỉ `NEXT_PUBLIC_*` mới bị inline), nhưng vì vậy bắt buộc:

1. **Không bao giờ** đặt bí mật dưới tiền tố `NEXT_PUBLIC_`.
2. `frontend/src/lib/env.ts` dùng **zod** khai báo whitelist biến FE được phép đọc, fail-fast khi thiếu.
3. Production dùng secret manager inject vào `.env` lúc deploy — không commit.
4. CI grep bundle production để chắc chắn không rò rỉ (mục 14.3).

---

## 7. Thiết kế cơ sở dữ liệu

### 7.1 Sơ đồ quan hệ

```
provinces ──┬──< universities ──< university_majors >── majors ──> major_fields
            │                          │
            │                          └──< benchmark_scores ─┬─> admission_methods
            │                                                 └─> subject_combos
            ├──< highschools ──< hs_benchmark_scores
            └──< province_stats

province_aliases ──> provinces          (301 redirect tỉnh cũ → mới)
universities ──< admission_schemes
universities ──< score_conversions      (quy đổi điểm giữa phương thức, 2026+)
aptitude_exams ──< aptitude_scores ──> universities
```

### 7.2 Bảng danh mục

```sql
-- 34 đơn vị hành chính cấp tỉnh (sau sáp nhập 01/07/2025)
provinces(
  id, name, slug, code,
  merged_into_id,      -- Tỉnh cũ trỏ tới tỉnh mới sau sáp nhập
  is_active            -- false = tỉnh cũ, chỉ dùng để redirect
)

-- Ánh xạ slug tỉnh cũ → tỉnh hiện tại, phục vụ 301 redirect
province_aliases(old_slug, province_id)

universities(
  id, code, name, short_name, slug, province_id,
  type,                -- dai-hoc | cao-dang | hoc-vien
  is_public, website, logo, founded_year, description_md
)

majors(id, code, name, slug, field_id, description_md)  -- mã ngành cấp 7
major_fields(id, name, slug)                            -- nhóm ngành
subject_combos(id, code, subjects[], slug)              -- A00 = [Toán, Lý, Hóa]
admission_methods(id, code, name, slug)                 -- THPT | học bạ | ĐGNL | ...
```

### 7.3 Bảng dữ liệu lõi

```sql
university_majors(id, university_id, major_id, campus, program_type)

-- ⚠️ BẢNG LỚN NHẤT — PARTITION BY year
benchmark_scores(
  id, university_major_id, year, method_id, combo_id,
  score, note, quota,
  source_url,          -- Bắt buộc: link công bố gốc
  verified_at          -- NULL = chưa duyệt, KHÔNG hiển thị ra frontend
)

admission_schemes(
  id, university_id, year, quota_total,
  tuition_min, tuition_max, doc_url, content_md
)

-- Quy đổi điểm tương đương giữa các phương thức (quy chế 2026)
score_conversions(id, university_id, year, from_method, to_method, ranges jsonb)
```

### 7.4 Bảng thống kê (không chứa PII)

```sql
score_distributions(year, subject, score, count, province_id)
province_stats(year, province_id, subject, avg_score, rank)
```

### 7.5 Lớp 10 & ĐGNL

```sql
highschools(id, name, slug, province_id, type)
hs_benchmark_scores(highschool_id, year, score, quota)
aptitude_exams(id, code, name)                     -- HSA, TSA, V-ACT
aptitude_scores(exam_id, year, university_id, benchmark)
```

### 7.6 Bảng vận hành SEO

```sql
url_redirects(from_path, to_path, status_code, created_at)
page_meta_overrides(path, title, description, noindex)
```

### 7.7 Index & tối ưu

| Mục đích | Index |
|---|---|
| Search tiếng Việt không dấu | `pg_trgm` + `unaccent` trên `universities.name`, `majors.name` — cho phép gõ "bach khoa" ra "Bách Khoa" |
| Tra điểm chuẩn theo trường | `(university_major_id, year DESC)` |
| Long-tail "X điểm khối Y" | `(combo_id, year, score)` |
| Lọc data chưa duyệt | Partial index `WHERE verified_at IS NOT NULL` |

> **Ghi chú:** `pg_trgm` + `unaccent` đủ dùng cho giai đoạn 1. Chỉ cân nhắc Meilisearch/Typesense khi search trở thành nút thắt thực sự.

### 7.8 Bắt buộc: comment ngay trong PostgreSQL

Django 4.2+ hỗ trợ `db_comment` — comment nằm **thật trong Postgres**, đọc được bằng `\d+` hoặc `information_schema`:

```python
# backend/admin/apps/admissions/models.py
class BenchmarkScore(models.Model):
    """Điểm chuẩn trúng tuyển của một ngành, theo năm và phương thức xét tuyển.

    Bảng lớn nhất hệ thống (~450 trường × 30 ngành × 10 năm × N phương thức).
    Được partition theo cột `year` — xem migration 00XX_partition_benchmark.py.
    """

    class Meta:
        db_table = "benchmark_scores"
        db_table_comment = "Điểm chuẩn ĐH/CĐ theo ngành, năm và phương thức xét tuyển"

    score = models.DecimalField(
        max_digits=5, decimal_places=2,
        db_comment="Điểm chuẩn theo thang của phương thức tương ứng. "
                   "LƯU Ý: thang điểm KHÁC NHAU giữa các phương thức "
                   "(THPT thang 30, ĐGNL HSA thang 150, TSA thang 100) "
                   "→ luôn đọc kèm method_id, KHÔNG so sánh trực tiếp.",
    )
    verified_at = models.DateTimeField(
        null=True,
        db_comment="Thời điểm admin xác nhận. NULL = data từ crawler chưa duyệt, "
                   "KHÔNG được hiển thị ra frontend.",
    )
```

**Nguyên tắc:** `db_comment` giải thích *ý nghĩa nghiệp vụ và cạm bẫy*, không lặp lại tên cột. Ví dụ `score` ở trên là điển hình — người đọc schema không biết thang điểm khác nhau sẽ tính toán sai.

`docs/database.md` được **sinh tự động** từ `information_schema.columns` ⇒ từ điển dữ liệu luôn khớp schema thật, không bao giờ lỗi thời.

---

## 8. Route Manifest & URL Generator

> **Nguyên tắc thiết kế:** Hệ thống có ~500.000 URL. Tài liệu này **không liệt kê chúng**.
> Thay vào đó ta khai báo **~30 route pattern**, và URL thật được **sinh ra tự động** từ database.

### 8.1 Nguyên tắc URL

- Không đuôi `.html`, không querystring cho trang cần index.
- Slug tiếng Việt không dấu, sinh bằng `backend/shared/slugify_vi.py`.
- Phân cấp nông: **tối đa 3 tầng**.
- Slug đổi ⇒ ghi vào `url_redirects` và trả 301. Không bao giờ để URL chết.

### 8.2 Route Manifest — nguồn sự thật duy nhất

Toàn bộ route khai báo tại `frontend/src/lib/seo/routes.manifest.ts`. File này được **3 nơi cùng đọc**: `generateStaticParams`, sitemap generator, và internal-linking engine ⇒ không bao giờ lệch nhau.

```ts
/**
 * Khai báo toàn bộ route pattern của hệ thống.
 * URL thật KHÔNG liệt kê ở đây — chúng được sinh từ DB qua Route Params API (8.3).
 */
export type RouteDef = {
  id: string;          // Khớp với key của Route Params API
  pattern: string;     // Ví dụ: /dai-hoc/[slug]/diem-chuan
  estimate: string;    // Công thức ước lượng số URL — để dự trù, không phải giá trị thật
  render: "static" | "isr" | "dynamic";
  revalidate?: number; // Giây. Chỉ dùng khi render = "isr"
  index: boolean;      // false ⇒ gắn noindex, không đưa vào sitemap
  minRows: number;     // Ngưỡng chống thin content (8.5)
  priority: number;    // Ưu tiên trong sitemap 0.0–1.0
  phase: 0 | 1 | 2 | 3 | 4;  // Sprint bật route này
};
```

### 8.3 Bảng route

| id | pattern | Ước lượng | Render | Index | minRows | Phase |
|---|---|---|---|---|---|---|
| `home` | `/` | 1 | isr 1h | ✓ | 0 | 0 |
| `dc-hub` | `/diem-chuan` | 1 | isr 1h | ✓ | 0 | 0 |
| `dc-nam` | `/diem-chuan/[nam]` | ~10 | isr 1h | ✓ | 20 | 0 |
| `truong` | `/dai-hoc/[slug]` | ~450 | isr 24h | ✓ | 1 | 0 |
| `truong-dc` | `/dai-hoc/[slug]/diem-chuan` | ~450 | isr 1h | ✓ | 3 | 0 |
| `truong-dc-nam` | `/dai-hoc/[slug]/diem-chuan/[nam]` | 450 × 10 | isr 6h | ✓ | 3 | 1 |
| `truong-nganh` | `/dai-hoc/[slug]/nganh/[nganh]` | 450 × ~30 | isr 24h | ✓ | 1 | 1 |
| `truong-hp` | `/dai-hoc/[slug]/hoc-phi` | ~450 | isr 24h | ✓ | 1 | 2 |
| `truong-da` | `/dai-hoc/[slug]/de-an-tuyen-sinh` | ~450 | isr 24h | ✓ | 1 | 2 |
| `nganh-hub` | `/nganh-hoc` | 1 | isr 24h | ✓ | 0 | 0 |
| `nganh` | `/nganh-hoc/[slug]` | ~500 | isr 24h | ✓ | 1 | 0 |
| `nganh-dc` | `/nganh-hoc/[slug]/diem-chuan` | ~500 | isr 1h | ✓ | 3 | 1 |
| `nganh-truong` | `/nganh-hoc/[slug]/truong-dao-tao` | ~500 | isr 24h | ✓ | 3 | 1 |
| `to-hop` | `/to-hop-mon/[ma]` | ~40 | isr 24h | ✓ | 1 | 0 |
| `to-hop-nganh` | `/to-hop-mon/[ma]/nganh` | ~40 | isr 24h | ✓ | 3 | 1 |
| **`lt-diem-khoi`** | `/[diem]-diem-khoi-[tohop]-hoc-truong-nao` | 16 × 40 ≈ 640 | isr 6h | ✓ | 5 | 1 |
| **`lt-diem-nganh`** | `/[diem]-diem-co-do-[nganh]-khong` | ~2.000 | isr 6h | ✓ | 5 | 1 |
| `nganh-tinh` | `/nganh-[nganh]-o-[tinh]` | ngành × 34 | isr 24h | ✓ | 3 | 2 |
| `truong-tinh` | `/truong-dai-hoc-o-[tinh]` | 34 | isr 24h | ✓ | 3 | 1 |
| `thpt-nam` | `/diem-thi-thpt/[nam]` | ~10 | isr 1h | ✓ | 1 | 4 |
| `thpt-phodiem` | `/diem-thi-thpt/[nam]/pho-diem/[mon]` | 10 × ~11 | isr 6h | ✓ | 1 | 4 |
| `thpt-xephang` | `/diem-thi-thpt/[nam]/xep-hang` | ~10 | isr 1h | ✓ | 1 | 4 |
| `thpt-tinh` | `/diem-thi-thpt/[nam]/tinh/[tinh]` | 10 × 34 | isr 6h | ✓ | 1 | 4 |
| `lop10-dc` | `/lop-10/[tinh]/diem-chuan/[nam]` | 34 × 10 | isr 6h | ✓ | 3 | 3 |
| `lop10-truong` | `/lop-10/[tinh]/truong/[slug]` | ~2.000 | isr 24h | ✓ | 1 | 3 |
| `dgnl` | `/danh-gia-nang-luc/[ky-thi]` | 3 | isr 24h | ✓ | 1 | 3 |
| `nghe-nghiep` | `/nghe-nghiep/[slug]` | ~300 | isr 24h | ✓ | 1 | 2 |
| `cong-cu` | `/cong-cu/[slug]` | ~8 | static | ✗ | 0 | 1 |
| `tra-cuu` | `/tra-cuu-diem-thi` | 1 | dynamic | ✗ | 0 | 4 |

> **Cách đọc bảng:** cột "Ước lượng" là *công thức dự trù*, không phải số URL thật. Số thật do generator đếm từ DB tại thời điểm chạy.

### 8.4 Route Params API — nguồn sinh URL

Backend cấp param cho generator qua endpoint phân trang (con trỏ, không offset — vì tập dữ liệu lớn):

```
GET /internal/seo/route-params/{route_id}?cursor=<token>&limit=5000
```

```jsonc
{
  "route_id": "truong-dc",
  "items": [
    { "params": { "slug": "dai-hoc-bach-khoa-ha-noi" },
      "lastmod": "2026-08-12T09:14:00Z", "rows": 47 }
  ],
  "next_cursor": "eyJpZCI6MTIzNH0=",
  "total_estimate": 448
}
```

Mỗi route có một **query builder** tương ứng trong `backend/api/services/route_params.py`. Thêm route mới = thêm 1 khai báo trong manifest + 1 query builder. **Không sửa code generator.**

### 8.5 Chống thin content — tự động

Trường `rows` trong response là số dòng dữ liệu thật của trang đó. Generator áp quy tắc:

```
rows < minRows  ⇒  gắn noindex, KHÔNG đưa vào sitemap
rows ≥ minRows  ⇒  index bình thường, đưa vào sitemap
```

> ⚠️ Đây là cơ chế **bắt buộc**. Publish 500.000 trang rỗng cùng lúc là cách nhanh nhất để Google đánh giá toàn site là chất lượng thấp. Trang chỉ được index khi đã có dữ liệu thật.

### 8.6 Quy trình generator

```
┌─────────────────┐
│ routes.manifest │  (~30 khai báo)
└────────┬────────┘
         ▼
┌──────────────────────┐   Route Params API
│  Generator (Celery)  │◄────────────────────  PostgreSQL
│  1. Đọc manifest     │   phân trang cursor
│  2. Gọi API từng id  │
│  3. Lọc thin content │
│  4. Sinh sitemap     │
│  5. Ping IndexNow    │
└──────────┬───────────┘
           ▼
   ┌───────────────────────────────┐
   │ Object storage                │
   │  /sitemaps/index.xml          │
   │  /sitemaps/truong-1.xml  ...  │  50.000 URL/file
   └───────────────────────────────┘
```

**Lịch chạy:** hằng đêm (full) + on-demand khi admin duyệt data mới (chỉ route bị ảnh hưởng).

**Rollout theo đợt:** Không bật hết route một lúc. Cột `phase` quyết định Sprint nào bật route nào — vừa để Google hấp thụ dần, vừa để phát hiện sớm nếu một nhóm trang bị đánh giá kém.

### 8.7 Ví dụ dùng manifest trong Next.js

```ts
// frontend/src/app/dai-hoc/[slug]/diem-chuan/page.tsx
// URL: /dai-hoc/[slug]/diem-chuan
// Render: ISR, revalidate 1h (mùa cao điểm điểm chuẩn thay đổi liên tục)

import { getRoute, fetchRouteParams } from "@/lib/seo/routes.manifest";

const route = getRoute("truong-dc");
export const revalidate = route.revalidate;

export async function generateStaticParams() {
  // Chỉ pre-render top 100 trường có traffic cao nhất.
  // Phần còn lại sinh on-demand ở request đầu tiên rồi cache lại.
  return fetchRouteParams("truong-dc", { limit: 100 });
}
```

---

## 9. Chiến lược SEO kỹ thuật

### 9.1 Chiến lược render

| Loại trang | Chiến lược | Lý do |
|---|---|---|
| Trang dữ liệu (điểm chuẩn, trường, ngành) | **ISR** + on-demand revalidate | HTML sẵn cho Googlebot, data mới lên trong vài giây khi admin duyệt |
| Trang công cụ (tính điểm, tra SBD) | Client Component + `noindex` | Tương tác, không có giá trị SEO |
| Trang hub | ISR 1–24h | Ổn định, đổi ít |

> ⚠️ **Không dùng pure SSR cho trang traffic cao.** Ngày công bố điểm sẽ sập. ISR + Cloudflare cache là bắt buộc.

### 9.2 Metadata

- `generateMetadata()` cho mọi route.
- Title ≤ 60 ký tự, **có năm động**: `Điểm chuẩn ĐH Bách khoa Hà Nội 2026 — Tất cả ngành`.
- Description ≤ 155 ký tự, **sinh từ dữ liệu thật** (điểm cao nhất/thấp nhất, số ngành) — không dùng template rỗng.
- `canonical` tuyệt đối trên mọi trang. Trang phân trang canonical về **chính nó**, không về trang 1.

### 9.3 Structured Data (JSON-LD)

| Phạm vi | Schema |
|---|---|
| Toàn site | `Organization`, `WebSite` + `SearchAction` (sitelinks searchbox) |
| Mọi trang | `BreadcrumbList` |
| Trang trường | `CollegeOrUniversity` (+ `address`, `foundingDate`, `url`) |
| Trang ngành | `Course` + `ItemList` |
| Bảng điểm chuẩn | `Dataset` + `Table` |
| Trang có FAQ | `FAQPage` — sinh tự động từ data: *"Điểm chuẩn X năm 2026 là bao nhiêu?"* |
| Bài viết | `Article` + `author` + `dateModified` |

### 9.4 Sitemap & Indexing

- **Sitemap index** phân mảnh 50.000 URL/file, tách theo section.
- `lastmod` lấy **chính xác từ `updated_at` trong DB** — không dùng `now()`. Google phát hiện và giảm tin cậy.
- Sinh bằng Celery job ghi ra object storage, **không sinh runtime**.
- **IndexNow** + **Google Indexing API** ping ngay khi có điểm chuẩn mới ⇒ index trong vài phút thay vì vài ngày. Cực kỳ quan trọng ngày 10–13/08.
- `robots.txt`: chặn `/tra-cuu-*`, `/api/`, `/*?utm_`; cho phép toàn bộ trang dữ liệu.

### 9.5 Internal linking engine

Ở quy mô 500k trang, đây là yếu tố **quyết định thắng thua** — thường bị bỏ qua.

`backend/api/services/linking.py` sinh block liên kết theo ngữ cảnh trên mọi trang:

- "Trường có điểm chuẩn tương đương" (±0.5 điểm, cùng ngành)
- "Ngành khác cùng trường" · "Trường khác cùng ngành" · "Trường cùng tỉnh"
- "Điểm chuẩn ngành X các năm trước"

**Mục tiêu:** mọi trang ≤ 3 click từ trang chủ, crawl budget phân bổ hợp lý, không có trang mồ côi.

### 9.6 Core Web Vitals

| Vấn đề | Xử lý |
|---|---|
| **Quảng cáo phá CLS** (kẻ thù số 1) | Reserve fixed height cho mọi ad slot; lazy-load ad dưới fold; **không dùng auto-ads** chèn giữa nội dung |
| Font | `next/font` self-host (Be Vietnam Pro), `display: swap` |
| Bảng điểm chuẩn dài | Render 50 dòng đầu server-side, phần còn lại virtualize ở client |
| Ảnh logo trường | `next/image` + AVIF/WebP; `priority` chỉ cho LCP element |

### 9.7 E-E-A-T

- Trang **"Nguồn dữ liệu"** nêu rõ trích từ đâu + link tới công bố gốc của trường.
- Mọi bảng dữ liệu hiển thị *"Cập nhật: {dateModified}"* + badge nguồn.
- Trang tác giả / ban biên tập; `Organization` schema có `sameAs` mạng xã hội.

### 9.8 Xử lý sáp nhập tỉnh

```
/truong-dai-hoc-o-ha-tay  ──301──►  /truong-dai-hoc-o-ha-noi
```

Bảng `province_aliases` cấp dữ liệu cho middleware redirect của Next.js. Thu toàn bộ traffic từ tên tỉnh cũ mà đối thủ đang bỏ lỡ.

---

## 10. Thiết kế API

### 10.1 Nguyên tắc

- FastAPI **chỉ đọc** — DB user chỉ có quyền `SELECT`.
- Mọi ghi đi qua Django (admin UI hoặc Ingest API).
- Frontend gọi API nội bộ bằng `API_INTERNAL_TOKEN`, không expose ra public.
- Type của frontend **sinh tự động từ OpenAPI schema** ⇒ đổi API mà quên sửa FE sẽ fail lúc build.

### 10.2 Nhóm endpoint

**Công khai — phục vụ render trang**
```
GET  /v1/universities                    # Lọc: tỉnh, loại, công/tư
GET  /v1/universities/{slug}
GET  /v1/universities/{slug}/benchmarks  # Lọc: năm, phương thức, tổ hợp
GET  /v1/universities/{slug}/majors
GET  /v1/majors  ·  /v1/majors/{slug}
GET  /v1/majors/{slug}/universities
GET  /v1/combos  ·  /v1/combos/{ma}
GET  /v1/benchmarks/search               # score, combo, year → danh sách ngành
GET  /v1/exams/{nam}/distribution        # Phổ điểm
GET  /v1/highschools/{tinh}/benchmarks   # Lớp 10
GET  /v1/search                          # unaccent + pg_trgm
```

**Nội bộ — phục vụ SEO & vận hành**
```
GET  /internal/seo/route-params/{route_id}   # Cấp param cho generator (8.4)
GET  /internal/linking/{page_type}/{id}      # Block liên kết nội bộ
POST /internal/revalidate                    # Django gọi khi duyệt data
```

**Ingest — trên Django, không phải FastAPI**
```
POST /api/ingest/{data_type}/    # tools/ đẩy data vào hàng đợi chờ duyệt
GET  /api/ingest/status/{job_id}
```

### 10.3 Caching

Cache-aside với Redis, TTL theo `API_CACHE_TTL`:

| Loại dữ liệu | TTL | Ghi chú |
|---|---|---|
| Điểm chuẩn (mùa cao điểm) | 5 phút | 10–20/08 |
| Điểm chuẩn (thường) | 1 giờ | |
| Hồ sơ trường/ngành | 24 giờ | |
| Kết quả search | 10 phút | |

Invalidate theo tag khi admin duyệt data mới; đồng thời trigger on-demand revalidate ở Next.js.

---

## 11. Kiến trúc crawler & luồng ingest

### 11.1 Luồng dữ liệu

```
   Website trường
        │  (1) crawl — tôn trọng robots.txt, rate-limit 2 req/s
        ▼
┌──────────────────────┐
│ tools/crawl-*        │
│  • parse             │
│  • chuẩn hoá         │
│  • diff với lần trước│
└──────────┬───────────┘
           │ (2) POST /api/ingest/  ⚠️ KHÔNG kết nối DB trực tiếp
           ▼
┌──────────────────────────────────┐
│ Django ingest — hàng đợi chờ duyệt│
│  • validate schema               │
│  • phát hiện bất thường          │
│    (điểm nhảy > 3, ngành lạ...)  │
│  • verified_at = NULL            │
└──────────┬───────────────────────┘
           │ (3) Admin xem diff & duyệt
           ▼
┌──────────────────────────────────┐
│ Bảng production                  │
│  • verified_at = now()           │
│  • trigger revalidate + IndexNow │
└──────────────────────────────────┘
```

### 11.2 Vì sao crawler không được ghi thẳng DB

Chỉ cần **một trường đổi layout** là parser sai, và dữ liệu sai lên thẳng production. Với loại site này, **uy tín dữ liệu chính là thứ giữ chân người dùng** — mất một lần là mất lâu dài. Bước duyệt thủ công là bảo hiểm rẻ nhất.

Ràng buộc kỹ thuật: dữ liệu có `verified_at IS NULL` **không bao giờ** xuất hiện trên frontend. Cần test riêng cho ràng buộc này.

### 11.3 Cấu hình mục tiêu khai báo

Mỗi crawler khai báo mục tiêu bằng YAML thay vì hard-code:

```yaml
# tools/crawl-diem-chuan/config/targets.yaml
- ma_truong: BKA
  ten: Đại học Bách khoa Hà Nội
  url: https://ts.hust.edu.vn/diem-chuan
  parser: table_standard        # Parser dùng chung cho layout dạng bảng
  selector: "table.score-table"
  kiem_tra_lan_cuoi: 2026-07-20
  phu_trach: data-team
```

Thêm trường mới = thêm 1 block YAML. Chỉ khi layout thật sự lạ mới cần viết parser riêng.

### 11.4 Chuẩn đạo đức crawl

- Tôn trọng `robots.txt`.
- Rate-limit **2 req/giây/domain** (`CRAWLER_RATE_LIMIT`).
- User-Agent khai báo rõ danh tính + URL liên hệ.
- Chạy giờ thấp điểm, trừ mùa cao điểm điểm chuẩn.
- Lưu `source_url` cho mọi bản ghi để truy vết ngược.

### 11.5 Test crawler

Dùng **HTML snapshot đã lưu** trong `tests/fixtures/`, **không gọi mạng thật trong CI**. Khi trường đổi layout, test fail ngay lập tức thay vì âm thầm ghi dữ liệu rác.

---

## 12. Quy ước comment code & database

Toàn bộ comment viết **tiếng Việt** — đây là dự án domain Việt Nam; thuật ngữ như *tổ hợp môn*, *nguyện vọng*, *điểm sàn* dịch sang tiếng Anh sẽ khó hiểu hơn.

### 12.1 Database

Xem mục [7.8](#78-bắt-buộc-comment-ngay-trong-postgresql). Tóm tắt:
- **Mọi bảng** có `db_table_comment`; **mọi cột** có `db_comment`.
- Comment giải thích *ý nghĩa nghiệp vụ và cạm bẫy*, không lặp lại tên cột.
- CI fail nếu có bảng/cột thiếu comment.
- `docs/database.md` sinh tự động từ `information_schema`.

### 12.2 Python

- **Docstring** cho mọi model, service, spider — nêu *mục đích và nguồn dữ liệu*, không mô tả lại code.
- Mỗi spider bắt buộc có docstring đầu file: nguồn URL, tần suất chạy, ngày kiểm tra layout gần nhất, người phụ trách.
- Comment inline chỉ ở chỗ có **lý do phi hiển nhiên** — ví dụ xử lý tỉnh sáp nhập, quy tắc làm tròn điểm.

```python
def quy_doi_diem(diem: Decimal, tu_pt: str, sang_pt: str, nam: int) -> Decimal:
    """Quy đổi điểm giữa hai phương thức xét tuyển theo quy chế 2026.

    Dùng nội suy tuyến tính trên các khoảng điểm do từng trường công bố
    (bảng score_conversions.ranges). Phương thức gốc luôn là điểm thi THPT.

    LƯU Ý: mỗi trường công bố bảng quy đổi RIÊNG — không có công thức chung
    toàn quốc. Luôn truyền đúng university_id.
    """
```

### 12.3 TypeScript / Next.js

- JSDoc cho hàm SEO (`generateMetadata`, JSON-LD builder) — ghi rõ *loại schema.org* và *vì sao chọn*.
- Mỗi `page.tsx` mở đầu bằng comment: URL pattern, chiến lược render, `revalidate` bao lâu và **tại sao** (xem ví dụ 8.7).
- Comment `// SEO:` đánh dấu mọi đoạn ảnh hưởng thứ hạng, để không bị refactor nhầm.

### 12.4 SQL migration

Migration thủ công (partition, index) phải có comment giải thích *tại sao* cần index đó và ước tính chi phí lưu trữ.

---

## 13. Hạ tầng, cache & kịch bản chịu tải

### 13.1 Các tầng cache

```
Trình duyệt (Cache-Control)
   └─► Cloudflare edge  (s-maxage + stale-while-revalidate)   ← mục tiêu hit > 95%
         └─► Next.js ISR cache
               └─► Redis (cache-aside)
                     └─► PostgreSQL replica
```

### 13.2 Chuẩn bị cho ngày công bố điểm

Ngày công bố điểm là bài test sinh tử: hàng triệu request trong 1–2 giờ. **Chuẩn bị từ Sprint 0**, không phải sát ngày:

| Biện pháp | Chi tiết |
|---|---|
| Cloudflare cache | Cache mọi trang dữ liệu; tỉ lệ hit mục tiêu > 95% |
| Read replica | FastAPI chỉ đọc replica; primary chỉ nhận ghi từ Django |
| Redis cache-aside | Cho các truy vấn nóng |
| Static fallback | Trang HTML thuần để switch sang nếu app tier quá tải |
| Rate limit | Đặt ở tầng Cloudflare, **không** ở app |
| Waiting room | Bật khi vượt ngưỡng, thay vì để sập toàn hệ thống |

### 13.3 Môi trường

| Môi trường | Mục đích |
|---|---|
| `local` | Native — PostgreSQL + Redis cài trên máy, Python venv, npm. Không Docker |
| `staging` | Bản sao production, dữ liệu ẩn danh; **chạy Lighthouse CI** |
| `production` | Có replica, CDN, secret manager |

### 13.4 Giám sát

- **Uptime & CWV thật** (không chỉ lab): Search Console Core Web Vitals report.
- **Cảnh báo dữ liệu:** crawler có tỉ lệ parse thành công < 90% ⇒ báo ngay.
- **Cảnh báo SEO:** số URL index giảm đột ngột, tăng lỗi 404/soft-404.

---

## 14. Lộ trình triển khai & rủi ro

### 14.1 Lộ trình

**Sprint 0 — 3 tuần tới (chạy đua mùa điểm chuẩn 2026)** 🔥
Mục tiêu: **có trang online và được index trước 10/08**.

1. Scaffold repo đúng cấu trúc mục 5 (chạy native, không Docker). Xác minh **cả 4 thành phần đọc được `.env` gốc** trước khi viết logic.
2. Schema + migration cho `provinces`, `universities`, `majors`, `subject_combos`, `benchmark_scores`, `university_majors` — **kèm `db_comment` đầy đủ ngay từ migration đầu** (bổ sung sau sẽ không ai làm).
3. `tools/crawl-diem-chuan` + `tools/shared` + Ingest API. **Chỉ crawler này**, các project khác để Sprint 2.
4. Seed dữ liệu: điểm chuẩn **2021–2025 của top 100 trường hot nhất**. Không cần đủ 450 trường ngay.
5. Ship route phase 0 (xem bảng 8.3): `dc-hub`, `truong`, `truong-dc`, `nganh`, `to-hop`.
6. Sitemap + JSON-LD + IndexNow + Search Console + GA4. **Submit ngay.**
7. Django Admin đủ để nhập điểm chuẩn 2026 nhanh trong ngày 10–13/08, **kể cả khi crawler hỏng**.

**Sprint 1 — tháng 8–9**
- Route phase 1, trọng tâm là **long-tail** `lt-diem-khoi` và `lt-diem-nganh` — đánh trúng mùa chọn nguyện vọng.
- Công cụ: tính điểm xét tuyển, tính điểm học bạ, quy đổi điểm giữa các phương thức 2026.
- Internal linking engine.
- Mở rộng đủ 450 trường.

**Sprint 2 — tháng 10–12 (mùa thấp điểm, xây nền)**
- Mở rộng `tools/`: `crawl-truong`, `crawl-nganh`, `crawl-de-an`, `crawl-hoc-phi`.
- Đề án tuyển sinh, học phí, chỉ tiêu.
- Module hướng nghiệp: MBTI, Holland, thư viện nghề nghiệp.
- Blog/tin tuyển sinh — nội dung evergreen giữ traffic mùa thấp.

**Sprint 3 — tháng 1–3/2027**
- Mảng **lớp 10** (34 tỉnh) — kịp mùa tháng 6.
- Mảng **ĐGNL/ĐGTD** (HSA, TSA, V-ACT).
- Tài khoản người dùng: lưu nguyện vọng, theo dõi trường, thông báo khi có điểm chuẩn.

**Sprint 4 — tháng 4–6/2027**
- Module tra cứu điểm thi (Lane B, adapter proxy không lưu trữ).
- Phổ điểm, xếp hạng, so sánh tỉnh.
- Load test + waiting room.
- **Bật quảng cáo sau khi CWV đã xanh** — không sớm hơn.

### 14.2 Bảng rủi ro

| Rủi ro | Mức | Giảm thiểu |
|---|---|---|
| Không có dữ liệu điểm thi cá nhân | Cao | Đặt moat ở Lane A; Lane B chỉ là tính năng phụ. Dự án không phụ thuộc |
| Lỡ mùa điểm chuẩn 2026 | Cao | Sprint 0 cắt phạm vi tối đa — top 100 trường, online trong 7–10 ngày |
| Google coi 500k trang là thin content | Cao | Ngưỡng `minRows` tự động `noindex` (8.5); roll-out theo `phase`, không publish hết một lần |
| Quảng cáo phá Core Web Vitals | Trung bình | Reserve height; chỉ bật ads ở Sprint 4 sau khi CWV xanh |
| Crawler bị chặn / trường đổi layout | Trung bình | Diff-detection + test bằng HTML snapshot + fallback nhập tay qua Django Admin |
| Dữ liệu sai → mất uy tín | Cao | `source_url` + `verified_at` bắt buộc; workflow duyệt 2 bước; `verified_at IS NULL` không ra frontend |
| Rò rỉ bí mật qua `.env` dùng chung | Trung bình | Quy ước tiền tố + zod whitelist + CI grep bundle production |

### 14.3 Tiêu chí nghiệm thu

**SEO — quan trọng nhất**
- `curl` trang bất kỳ với `User-Agent: Googlebot` ⇒ HTML trả về **phải chứa đầy đủ bảng điểm**, không phải shell rỗng. Đây là test số 1.
- Google Rich Results Test pass cho từng loại schema.
- Sitemap: `lastmod` khớp `updated_at`; không có URL 404/redirect trong sitemap.
- Lighthouse CI trong pipeline: **fail build** nếu Performance < 90 hoặc CLS > 0.1.
- Script kiểm tra crawl depth: mọi URL ≤ 3 click từ `/`.

**Chức năng**
- pytest cho FastAPI (contract test mọi endpoint); pytest-django cho admin/import.
- Playwright E2E: tra điểm chuẩn theo trường → theo ngành → công cụ tính điểm.
- Test import: nạp file Excel điểm chuẩn thật, assert số dòng + phát hiện trùng lặp.
- Test redirect: slug tỉnh cũ → 301 sang tỉnh mới.

**Cấu hình & cấu trúc**
- Xoá 1 biến bất kỳ khỏi `.env` ⇒ cả 4 thành phần **fail-fast kèm tên biến thiếu**, không chạy im lặng với `undefined`.
- Grep bundle JS production: **không** chứa `POSTGRES_PASSWORD`, `API_INTERNAL_TOKEN`, `CRAWLER_INGEST_TOKEN`.
- Mỗi project trong `tools/` chạy độc lập: `cd tools/crawl-diem-chuan && python run.py --dry-run`.
- Dữ liệu `verified_at IS NULL` không xuất hiện trên frontend — có test riêng.

**Comment**
- CI kiểm tra mọi bảng và mọi cột trong Postgres đều có comment; thiếu ⇒ fail build.
- `docs/database.md` sinh lại từ `information_schema` và so với bản commit; lệch ⇒ fail (chống tài liệu lỗi thời).

**Tải**
- k6/Locust mô phỏng 50.000 RPS lên trang điểm chuẩn **trước ngày 10/08**.

---

## Phụ lục — Tham chiếu nhanh

| Mục | Giá trị |
|---|---|
| Thí sinh THPT 2026 | 1.203.668 (kỷ lục) |
| Số tỉnh sau sáp nhập 01/07/2025 | 34 (từ 63) |
| Trường ĐH/CĐ | ~450 |
| Ngành đào tạo | ~500 |
| Tổ hợp môn | ~40 |
| Môn thi THPT 2026 | 4 môn — Toán, Văn bắt buộc + 2 tự chọn |
| Điểm chuẩn ĐH 2026 công bố | ~10–13/08/2026 |
| Ước tính tổng URL | ~500.000 (sinh tự động, không liệt kê) |
