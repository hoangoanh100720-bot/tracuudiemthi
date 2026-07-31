"""Hằng số nghiệp vụ dùng chung cho toàn hệ thống.

Đặt ở đây thay vì rải trong từng app, vì cả Django, FastAPI và các crawler trong
tools/ đều cần cùng một bộ mã. Lệch mã giữa các nơi sẽ tạo dữ liệu rác.
"""

from __future__ import annotations

from decimal import Decimal

# =============================================================================
# Môn thi
# =============================================================================

MON_THI = {
    "toan": "Toán",
    "ngu-van": "Ngữ văn",
    "vat-li": "Vật lí",
    "hoa-hoc": "Hoá học",
    "sinh-hoc": "Sinh học",
    "lich-su": "Lịch sử",
    "dia-li": "Địa lí",
    "gdkt-pl": "Giáo dục kinh tế và pháp luật",
    "tin-hoc": "Tin học",
    "cong-nghe": "Công nghệ",
    "cong-nghe-cong-nghiep": "Công nghệ công nghiệp",
    "cong-nghe-nong-nghiep": "Công nghệ nông nghiệp",
    "tieng-anh": "Tiếng Anh",
}

# Ngoại ngữ ngoài tiếng Anh. Cần cho các tổ hợp D02–D06, D63–D65...
# Thiếu nhóm này thì ~30 tổ hợp không nạp được vào subject_combos.
NGOAI_NGU_KHAC = {
    "tieng-nga": "Tiếng Nga",
    "tieng-phap": "Tiếng Pháp",
    "tieng-trung": "Tiếng Trung",
    "tieng-duc": "Tiếng Đức",
    "tieng-nhat": "Tiếng Nhật",
    "tieng-han": "Tiếng Hàn",
}

# Bài thi tổ hợp của chương trình cũ (trước CT GDPT 2018). Vẫn xuất hiện trong
# một số tổ hợp xét tuyển và trong dữ liệu điểm chuẩn các năm trước 2025.
BAI_THI_TO_HOP = {
    "khoa-hoc-tu-nhien": "Khoa học tự nhiên",
    "khoa-hoc-xa-hoi": "Khoa học xã hội",
}

# Phần thi của các kỳ đánh giá năng lực/tư duy. KHÔNG phải môn THPT, nhưng vài
# trường ghép thẳng vào tổ hợp xét tuyển nên vẫn cần mã để lưu được.
PHAN_THI_DGNL = {
    "tu-duy-dinh-luong": "Tư duy định lượng",
    "tu-duy-dinh-tinh": "Tư duy định tính",
    "tu-duy-khoa-hoc": "Tư duy khoa học / Giải quyết vấn đề",
    "doc-hieu": "Đọc hiểu",
}

# Môn năng khiếu — do TỪNG TRƯỜNG tự tổ chức thi, không có trong kỳ thi THPT.
#
# ⚠️ Không quy đổi và không so sánh điểm năng khiếu giữa hai trường: cùng tên
# "Năng khiếu 1" nhưng nội dung thi và thang điểm hoàn toàn khác nhau. Nhiều
# trường còn nhân hệ số 2 cho môn năng khiếu.
MON_NANG_KHIEU = {
    "nk-ve-my-thuat": "Vẽ mỹ thuật / Hình hoạ",
    "nk-ve-trang-tri": "Vẽ trang trí",
    "nk-am-nhac": "Năng khiếu âm nhạc",
    "nk-hat": "Hát",
    "nk-ky-xuong-am": "Ký xướng âm",
    "nk-doc-dien-cam": "Đọc diễn cảm",
    "nk-bieu-dien": "Biểu diễn nghệ thuật",
    "nk-san-khau-dien-anh": "Năng khiếu sân khấu - điện ảnh",
    "nk-tdtt": "Năng khiếu thể dục thể thao",
    "nk-bao-chi": "Năng khiếu báo chí",
    "nk-mam-non": "Năng khiếu giáo dục mầm non",
    # Trường chỉ ghi "Năng khiếu 1/2" trong đề án, không nói rõ thi gì.
    "nk-chung": "Năng khiếu 1",
    "nk-chung-2": "Năng khiếu 2",
}

# Toàn bộ mã môn hợp lệ có thể xuất hiện trong subject_combos.subjects.
# Dùng để kiểm tra dữ liệu nạp vào — mã lạ nghĩa là nguồn hoặc parser sai.
TAT_CA_MON = {
    **MON_THI,
    **NGOAI_NGU_KHAC,
    **BAI_THI_TO_HOP,
    **PHAN_THI_DGNL,
    **MON_NANG_KHIEU,
}

# Kỳ thi tốt nghiệp THPT từ 2025 (Chương trình GDPT 2018): 4 môn.
# Toán + Ngữ văn bắt buộc, cộng 2 môn tự chọn.
MON_BAT_BUOC = ("toan", "ngu-van")


# =============================================================================
# Tổ hợp xét tuyển
# =============================================================================
# Danh sách rút gọn các tổ hợp phổ biến nhất. Bộ đầy đủ (~40) nạp từ DB —
# đây chỉ là seed ban đầu và dùng cho test.

TO_HOP_PHO_BIEN: dict[str, tuple[str, ...]] = {
    "A00": ("toan", "vat-li", "hoa-hoc"),
    "A01": ("toan", "vat-li", "tieng-anh"),
    "B00": ("toan", "hoa-hoc", "sinh-hoc"),
    "C00": ("ngu-van", "lich-su", "dia-li"),
    "D01": ("toan", "ngu-van", "tieng-anh"),
    "D07": ("toan", "hoa-hoc", "tieng-anh"),
}


# =============================================================================
# Phương thức xét tuyển
# =============================================================================

class PhuongThuc:
    """Mã phương thức xét tuyển.

    THPT là *phương thức gốc* theo quy chế 2026 — mọi phương thức khác đều được
    các trường công bố bảng quy đổi về thang điểm THPT để so sánh công bằng.
    """

    THPT = "thpt"
    HOC_BA = "hoc-ba"
    DGNL_HSA = "dgnl-hsa"      # ĐHQG Hà Nội
    DGNL_VACT = "dgnl-vact"    # ĐHQG TP.HCM
    DGTD_TSA = "dgtd-tsa"      # ĐH Bách khoa Hà Nội
    CHUNG_CHI_QT = "chung-chi-quoc-te"
    KET_HOP = "ket-hop"
    TUYEN_THANG = "tuyen-thang"


TEN_PHUONG_THUC = {
    PhuongThuc.THPT: "Điểm thi tốt nghiệp THPT",
    PhuongThuc.HOC_BA: "Học bạ THPT",
    PhuongThuc.DGNL_HSA: "Đánh giá năng lực HSA",
    PhuongThuc.DGNL_VACT: "Đánh giá năng lực V-ACT",
    PhuongThuc.DGTD_TSA: "Đánh giá tư duy TSA",
    PhuongThuc.CHUNG_CHI_QT: "Chứng chỉ quốc tế",
    PhuongThuc.KET_HOP: "Xét tuyển kết hợp",
    PhuongThuc.TUYEN_THANG: "Tuyển thẳng",
}

# ⚠️ CẠM BẪY QUAN TRỌNG NHẤT CỦA HỆ THỐNG
# Mỗi phương thức có thang điểm KHÁC NHAU. Không bao giờ so sánh, sắp xếp hay
# tính trung bình điểm chuẩn giữa hai phương thức khác thang mà chưa quy đổi.
# Giao diện luôn phải hiển thị điểm kèm tên phương thức.
THANG_DIEM: dict[str, Decimal] = {
    PhuongThuc.THPT: Decimal("30"),
    PhuongThuc.HOC_BA: Decimal("30"),
    PhuongThuc.DGNL_HSA: Decimal("150"),
    PhuongThuc.DGNL_VACT: Decimal("1200"),
    PhuongThuc.DGTD_TSA: Decimal("100"),
}


# =============================================================================
# Loại cơ sở đào tạo
# =============================================================================

class LoaiTruong:
    DAI_HOC = "dai-hoc"
    HOC_VIEN = "hoc-vien"
    CAO_DANG = "cao-dang"


# =============================================================================
# Hằng số vận hành
# =============================================================================

# Số tỉnh/thành sau sáp nhập ngày 01/07/2025 (từ 63 xuống 34).
# Dữ liệu lịch sử vẫn gắn với tỉnh cũ → xem bảng province_aliases.
SO_TINH_HIEN_TAI = 34

# Khoảng năm có dữ liệu. Dùng để chặn năm vô lý lọt vào từ crawler.
NAM_MIN = 2015
NAM_MAX = 2030

# Ngưỡng cảnh báo bất thường khi ingest: điểm chuẩn của cùng một ngành nhảy quá
# nhiều so với năm trước thường là dấu hiệu parser bóc nhầm cột.
NGUONG_CANH_BAO_NHAY_DIEM = Decimal("3.0")
