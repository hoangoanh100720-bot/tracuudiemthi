# fetch-danh-muc — Lấy danh mục nền

Lấy **trường, ngành, tổ hợp môn** từ nguồn chính thức, ghi ra file JSON để Django nạp vào database.

Khác với các project crawler khác trong `tools/`: chạy **vài lần mỗi năm**, không theo mùa, và **không đi qua hàng đợi ingest**.

---

## Vì sao ghi ra file thay vì gửi qua Ingest API

Hàng đợi ingest tồn tại để canh crawler bóc sai bảng của một trường cụ thể — nó so diff **từng bản ghi** với dữ liệu production.

Danh mục nền thì khác hẳn: thay đổi một hai lần mỗi năm, và cái cần soi là **toàn bộ danh sách** chứ không phải từng dòng. File JSON nằm trong git cho đúng thứ đó — mỗi lần chạy lại, `git diff` chỉ ra chính xác trường nào được thêm, ngành nào đổi tên. Đó chính là bước kiểm duyệt cho dữ liệu tham chiếu.

Crawler vẫn **không** chạm vào PostgreSQL. Chỉ lệnh Django đọc file này mới ghi database.

---

## Chạy

```powershell
cd tools/fetch-danh-muc

python run.py --nganh      # ~377 ngành cấp IV      (vài giây)
python run.py --to-hop     # ~232 tổ hợp môn        (vài giây)
python run.py --truong     # 405 cơ sở đào tạo      (~15 phút)
python run.py --all

# Chỉnh logic ghép tỉnh mà không gọi lại cổng Bộ
python run.py --truong --dung-cache
```

Sau đó nạp vào database:

```powershell
cd backend
python admin/manage.py seed_danh_muc_thuc --thu   # xem sẽ thay đổi gì
python admin/manage.py seed_danh_muc_thuc         # ghi thật
```

`--truong` mất ~15 phút vì phải gọi cổng Bộ ~450 lần ở 2 req/s. Kết quả được cache trong `.cache/truong_bo.json`; xoá file đó để lấy mới.

---

## Nguồn dữ liệu

| Dữ liệu | Nguồn | Tính chất |
|---|---|---|
| Mã + tên trường | `tuyensinh.moet.gov.vn/ts/thong-tin` | ⭐ Chính thức |
| Website, email, điện thoại trường | Cùng cổng, endpoint `ViewDetail` | ⭐ Chính thức |
| Tỉnh đặt trụ sở | Wikipedia tiếng Việt | Dữ kiện hành chính công khai |
| Mã + tên ngành cấp IV | Thông tư 09/2022/TT-BGDĐT | ⭐ Chính thức (qua bản HTML đã bóc) |
| Tổ hợp môn | Bảng tổng hợp | Chỉ để **đối chiếu độ phủ** |

**Điểm chuẩn tuyệt đối không lấy từ đây.** Điểm đi theo đường: đề án tuyển sinh của trường → `tools/crawl-de-an`, hoặc trang công bố của trường → `tools/crawl-diem-chuan`. Cả hai đều qua hàng đợi duyệt.

### Cổng Bộ — vì sao phải đào theo tiền tố mã

Endpoint phân trang (`ThongTinPaging`) trả 302 khi gọi từ ngoài trình duyệt, nên không lấy được trang 2 trở đi. Cách vòng qua: tìm theo **tiền tố mã trường**. Mỗi lần trả tối đa 20 bản ghi kèm `TotalRecord`; bucket nào vượt 20 thì đào sâu thêm một ký tự.

Endpoint trả **hai định dạng** tuỳ header: JSON thuần khi có `X-Requested-With: XMLHttpRequest`, HTML nhúng `var lstData = eval([...])` khi không. Code xử lý cả hai.

### Wikipedia — bảng có ô gộp

Bảng Wikipedia gộp ô địa điểm theo chiều dọc: `rowspan="12"` rồi 11 dòng sau không có ô đó nữa. Đọc thô bằng `tr.css('td')` sẽ khiến 11 dòng ấy **lệch một cột** — trường bị gán nhầm tỉnh của dòng khác.

`_bang_thanh_luoi()` khai triển bảng thành lưới chữ nhật trước khi đọc. Đây là phần không được bỏ qua.

---

## Xác định tỉnh — 4 tầng, chắc chắn giảm dần

`universities.province` là `NOT NULL` + `PROTECT`, nên **không có tỉnh thì không nạp được trường**. Đó là ràng buộc đúng: gán sai tỉnh sinh ra URL sai, và đổi URL sau khi Google đã index là mất thứ hạng trang đó.

| `nguon_tinh` | Cách xác định | Số lượng |
|---|---|---|
| `gan-tay` | Người kiểm chứng, ghi trong `truong_tinh_gan_tay.json` | 26 |
| `wikipedia` | Cột Địa điểm / Trụ sở | 239 |
| `dai-hoc-vung` | Trường thành viên đại học vùng (Huế, Đà Nẵng, Thái Nguyên, ĐHQG) | 60 |
| `ten-truong` | Tên trường chứa tên tỉnh | 31 |
| `phan-hieu-tai` | "Phân hiệu … **tại** Kon Tum" | 8 |

**364/405 trường có tỉnh.** 41 trường còn lại gần như toàn bộ là **viện nghiên cứu chỉ đào tạo sau đại học** (Viện Toán học, Viện Chăn nuôi, Viện Dầu khí…) — không tuyển sinh đại học nên nằm ngoài phạm vi site. Để chúng ngoài là đúng, không phải thiếu sót.

`ten-truong` là nhóm đáng ngờ nhất: có "Đại học Hùng Vương" ở cả Phú Thọ lẫn TP.HCM. Cột `nguon_tinh` trong `truong.json` để soi lại nhóm này.

### Thêm tỉnh gán tay

Sửa `backend/admin/apps/catalog/data/truong_tinh_gan_tay.json`:

```json
{ "data": { "XYZ": "Hà Nội" } }
```

File này **người viết, script chỉ đọc** — chạy lại không bao giờ ghi đè, nên công gán tay không mất.

Tên tỉnh có thể là **tên trước sáp nhập 01/07/2025** ("Bình Dương", "Yên Bái"). Lệnh seed tra qua bảng `province_aliases` để quy về tỉnh hiện tại.

---

## Cạm bẫy đã xử lý

**Tên viết hoa toàn bộ.** Cổng Bộ trả `TRƯỜNG ĐẠI HỌC BÁCH KHOA HÀ NỘI`. Để nguyên thì `<h1>` và kết quả tìm kiếm Google đều hiện chữ hoa — trông như spam, giảm tỉ lệ click. `ten_hien_thi()` chuyển về `Trường Đại học Bách khoa Hà Nội`.

Viết hoa đúng tiếng Việt khai theo **cụm** (`_CUM_DANH_TU_CHUNG`), không theo âm tiết rời: thêm `gia` để sửa "Quốc Gia" sẽ đồng thời phá "Gia Lai" thành "gia Lai". Khi có tên Wikipedia thì dùng luôn tên đó — người biên tập chính xác hơn mọi thuật toán.

**Slug trùng.** "Trường Đại học Khoa học" tồn tại ở cả Huế, Thái Nguyên và Đà Nẵng. Lệnh seed gắn mã trường vào đuôi khi trùng.

**Tên môn nhiều biến thể.** `Vật lí`/`Vật lý`, `Địa`/`Địa lí`/`Địa lý`, `GDKT&PL`/`GDKTPL`, cùng vài chục biến thể môn năng khiếu. Nguồn còn lẫn dấu cách không ngắt (U+00A0) — hai chuỗi trông y hệt nhau nhưng khác byte. Xử lý bằng bảng alias tường minh (`ALIAS_MON`), **không** so khớp mờ: gán nhầm môn làm sai toàn bộ công cụ tính điểm xét tuyển.

**Dấu phẩy trong tên môn.** `NK Mầm non 1( kể chuyện, đọc, diễn cảm)` là **một** môn. `_tach_mon()` đếm độ sâu ngoặc thay vì `split(',')`.

---

## Việc còn lại

**`SubjectCombo.subjects` khai `size=3` nhưng M00 có 4 môn** (Ngữ văn, Toán, Đọc diễn cảm, Hát). Postgres không ép kích thước mảng và Django chỉ dùng `size` để validate form, nên vẫn lưu được — nhưng khai báo đang sai so với thực tế. Nên sửa `size=4` hoặc bỏ hẳn.

**2 tổ hợp chưa nạp được**, nằm trong `to_hop_bi_loai.json`:

| Mã | Mô tả | Vì sao |
|---|---|---|
| `K01` | Toán, Văn, Lý/**Hoặc**/Hóa/Sinh/Tin | Môn tự chọn — cần định nghĩa từ đề án trường |
| `Q00` | Tư duy định lượng, Tư duy định tính, Khoa học/Tiếng Anh | Như trên |

Một mã môn duy nhất không biểu diễn được "chọn một trong nhiều". Lấy định nghĩa đúng từ đề án của trường dùng tổ hợp đó rồi thêm tay.

**Danh mục ngành**: bóc được 377/~480 mã. Phần thiếu chủ yếu là mã cấp III (`71490 Khác`) và các ngành thuộc lĩnh vực chưa khai trong `LINH_VUC_CAP_II`. Đối chiếu với PDF gốc (`URL_PDF_GOC` trong `nguon_nganh.py` — bản scan 18 MB, cần OCR qua Gemini) để bổ sung.
