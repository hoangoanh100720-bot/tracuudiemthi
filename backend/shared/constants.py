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
    "tieng-anh": "Tiếng Anh",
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
