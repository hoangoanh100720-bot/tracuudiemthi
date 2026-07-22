# tools/ — Crawler

Mỗi loại dữ liệu là **một project riêng**. Tất cả dùng chung thư viện `shared/`.

## Vì sao tách riêng từng project

Các loại dữ liệu lệch pha mùa vụ hoàn toàn và có đặc thù kỹ thuật rất khác nhau:

| Project | Nguồn | Mùa chạy | Đặc thù | Trạng thái |
|---|---|---|---|---|
| `crawl-diem-chuan` | ~450 site trường | **Mỗi giờ, 10–20/08** | Bùng nổ ngắn, mỗi trường một layout | ✅ Sprint 0 |
| `crawl-de-an` | PDF của trường | Tháng 3–4 | Cần Gemini OCR, dependency nặng | ✅ Sprint 2 |
| `crawl-truong` | Site trường | 1–2 lần/năm | Hồ sơ trường, gần như tĩnh | ⏳ Sprint 2 |
| `crawl-nganh` | Thông tư Bộ GD&ĐT | 1–2 lần/năm | Danh mục ngành cấp IV | ⏳ Sprint 2 |
| `crawl-hoc-phi` | Site trường | Tháng 3–5 | Nhiều đơn vị tính khác nhau | ⏳ Sprint 2 |
| `crawl-lop10` | 34 Sở GD&ĐT | Tháng 6–7 | Lệch pha hoàn toàn với ĐH | ⏳ Sprint 3 |
| `crawl-dgnl` | HSA, TSA, V-ACT | Tháng 3–6 | Thang điểm riêng từng kỳ thi | ⏳ Sprint 3 |
| `crawl-pho-diem` | Cổng Bộ GD&ĐT | Tháng 7 | Thống kê, khối lượng lớn | ⏳ Sprint 4 |

**Lợi ích của việc tách:** crawler điểm chuẩn hỏng không kéo sập crawler lớp 10; dependency cô lập (PDF/OCR nặng chỉ cài cho `crawl-de-an`); deploy và đặt lịch độc lập.

---

## Ràng buộc kiến trúc bắt buộc

> **Crawler KHÔNG được kết nối trực tiếp vào PostgreSQL.**

Mọi dữ liệu đi qua Ingest API của Django → vào hàng đợi chờ duyệt → người duyệt xác nhận → mới lên website.

Lý do: chỉ cần **một** trường đổi layout là parser bóc sai cột. Nếu ghi thẳng database, dữ liệu sai lên production ngay lập tức. Với site tra cứu, uy tín dữ liệu là thứ giữ chân người dùng — mất một lần là mất lâu dài.

---

## Cài đặt

```powershell
cd tools
pip install -e shared
pip install -e crawl-diem-chuan
```

Cấu hình đọc từ `.env` ở **gốc repo** — cùng file mà backend và frontend dùng.

---

## Chạy

**Luôn `--dry-run` trước khi chạy thật với một trường mới.**

```powershell
cd crawl-diem-chuan
python run.py --truong BKA --dry-run    # kiểm tra parser, không ghi gì
python run.py --truong BKA              # chạy thật → vào hàng đợi duyệt
python run.py --all                     # toàn bộ trường trong targets.yaml
```

Sau đó vào http://localhost:8000/admin → **Ingest** → xem diff → duyệt.

---

## Thêm một trường mới vào `crawl-diem-chuan`

1. Mở trang điểm chuẩn của trường, xem cấu trúc HTML.
2. Thêm block vào `config/targets.yaml`:
   ```yaml
   - ma_truong: XYZ
     ten: Đại học XYZ
     url: https://xyz.edu.vn/diem-chuan
     parser: table_standard
     selector: "table.diem"
     cot: { ma_nganh: 0, ten_nganh: 1, to_hop: 2, diem: 3 }
     kiem_tra_lan_cuoi: 2026-07-22
     phu_trach: ten-ban
   ```
3. Chạy `python run.py --truong XYZ --dry-run`, đọc kỹ cảnh báo.
4. Lưu HTML snapshot vào `tests/fixtures/xyz.html` để CI phát hiện khi layout đổi.
5. Chạy thật, rồi vào Django Admin duyệt.

Chỉ khi layout thật sự lạ mới cần viết parser riêng trong `spiders/`.

---

## Gemini API — dùng cho OCR đề án PDF

`crawl-de-an` dùng Gemini để bóc bảng từ PDF (nhiều đề án là **file scan**, không có lớp text nào để đọc bằng thư viện PDF thông thường).

**Xoay vòng nhiều key** để tránh hết quota — khai báo trong `.env`:

```bash
GEMINI_API_KEYS=key1,key2,key3
```

Cơ chế trong [`shared/gemini_pool.py`](shared/gemini_pool.py):

| Tình huống | Xử lý |
|---|---|
| HTTP 429 (hết quota) | Key đó nghỉ `GEMINI_COOLDOWN_SECONDS` giây, chuyển key kế tiếp |
| HTTP 401/403 (key sai) | Loại vĩnh viễn trong phiên chạy — thử lại cũng vô ích |
| HTTP 5xx (lỗi Google) | Lùi dần rồi thử lại, không đổi key |
| Hết sạch key khả dụng | Dừng, báo rõ thời gian chờ và gợi ý thêm key |

Thêm key chỉ cần nối vào biến môi trường, **không sửa code**. Log chỉ hiện 4 ký tự cuối của key.

Cuối mỗi mẻ, crawler in thống kê pool — nếu thấy nhiều key ở trạng thái cooldown thì nên thêm key.

---

## Chuẩn đạo đức crawl

Các trường đại học thường chạy website trên hạ tầng yếu. Crawl mạnh tay có thể làm chậm hoặc sập site của họ.

- Tôn trọng `robots.txt`
- Giới hạn **2 request/giây/domain** (`CRAWLER_RATE_LIMIT`) — ép ở tầng `shared/http.py` để không crawler nào quên
- User-Agent khai báo rõ danh tính và URL liên hệ
- Chạy giờ thấp điểm, trừ mùa cao điểm điểm chuẩn
- Lưu `source_url` cho mọi bản ghi để truy vết ngược

---

## Kiểm thử

Test dùng **HTML snapshot đã lưu**, không gọi mạng thật trong CI. Khi trường đổi layout, test fail ngay thay vì âm thầm ghi dữ liệu rác.

```powershell
cd crawl-diem-chuan
pytest
```
