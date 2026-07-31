"""Lấy danh sách tổ hợp môn xét tuyển và ánh xạ tên môn về mã chuẩn.

VỀ NGUỒN — ĐỌC TRƯỚC KHI DÙNG
Không có văn bản nào của Bộ liệt kê đủ mọi tổ hợp: mỗi trường tự công bố tổ hợp
mình dùng trong đề án tuyển sinh, và danh sách toàn quốc chỉ là hợp của tất cả.
Bảng tổng hợp dùng ở đây vì thế là DANH SÁCH ĐỐI CHIẾU ĐỘ PHỦ, không phải nguồn
pháp lý: nó cho biết còn tổ hợp nào chưa gặp, còn định nghĩa chính thức của từng
tổ hợp phải lấy lại từ đề án của trường (giai đoạn C).

Điểm chuẩn TUYỆT ĐỐI không lấy từ nguồn này — xem README.

CẠM BẪY LỚN NHẤT Ở ĐÂY: TÊN MÔN
Cùng một môn được viết đủ kiểu — 'Toán', 'Vật lí' / 'Vật lý', 'Địa' / 'Địa lí' /
'Địa lý', 'GDKT&PL' / 'GDKTPL', và rất nhiều biến thể của môn năng khiếu. Nguồn
còn lẫn cả dấu cách không ngắt (U+00A0) khiến hai chuỗi trông y hệt nhau nhưng
khác nhau về byte. Vì vậy mọi tên đều được chuẩn hoá mạnh tay rồi tra bảng alias
tường minh bên dưới — KHÔNG đoán bằng so khớp mờ, vì gán nhầm môn sẽ làm sai
toàn bộ công cụ tính điểm xét tuyển.
"""

from __future__ import annotations

import logging
import re
import unicodedata

from selectolax.parser import HTMLParser
from shared.http import tai_trang

logger = logging.getLogger(__name__)

URL_BANG = "https://diemthi.tuyensinh247.com/to-hop-mon.html"

_MA_TO_HOP = re.compile(r"^[A-Z]\d{2}$")

# Hầu hết tổ hợp gồm 3 môn, nhưng KHÔNG PHẢI TẤT CẢ: M00 (sư phạm mầm non) có 4
# môn — Ngữ văn, Toán, Đọc diễn cảm, Hát.
#
# ⚠️ catalog.SubjectCombo.subjects khai `size=3`. Postgres không ép kích thước
# mảng và Django chỉ dùng `size` để validate form, nên 4 phần tử vẫn lưu được —
# nhưng khai báo đang sai so với thực tế. Xem README mục "Việc còn lại".
SO_MON_TOI_THIEU = 3
SO_MON_TOI_DA = 4

# =============================================================================
# Ánh xạ tên môn → mã môn
# =============================================================================
# Khoá là tên đã qua `_chuan_hoa_ten_mon()`: bỏ dấu, thường hoá, gộp khoảng trắng.
# Giá trị phải khớp shared.constants.MON_THI ở backend — lệch mã giữa hai nơi
# sẽ tạo dữ liệu rác đúng như cảnh báo đầu file constants.py.
ALIAS_MON = {
    # --- Môn thi tốt nghiệp THPT ---
    "toan": "toan",
    "ngu van": "ngu-van", "van": "ngu-van",
    "vat li": "vat-li", "vat ly": "vat-li", "ly": "vat-li",
    "hoa hoc": "hoa-hoc", "hoa": "hoa-hoc",
    "sinh hoc": "sinh-hoc", "sinh": "sinh-hoc",
    "lich su": "lich-su", "su": "lich-su",
    "dia li": "dia-li", "dia ly": "dia-li", "dia": "dia-li",
    "gdkt&pl": "gdkt-pl", "gdktpl": "gdkt-pl",
    "giao duc kinh te va phap luat": "gdkt-pl", "gdcd": "gdkt-pl",
    "tin hoc": "tin-hoc",
    "cong nghe": "cong-nghe",
    "cong nghe cong nghiep": "cong-nghe-cong-nghiep",
    "cong nghe nong nghiep": "cong-nghe-nong-nghiep",

    # --- Ngoại ngữ ---
    "tieng anh": "tieng-anh", "anh": "tieng-anh",
    "tieng phap": "tieng-phap",
    "tieng nga": "tieng-nga",
    "tieng trung": "tieng-trung",
    "tieng nhat": "tieng-nhat",
    "tieng duc": "tieng-duc",
    "tieng han": "tieng-han",

    # --- Bài thi tổ hợp (tổ hợp xét tuyển đời cũ, trước CT 2018) ---
    "khoa hoc tu nhien": "khoa-hoc-tu-nhien",
    "khoa hoc xa hoi": "khoa-hoc-xa-hoi",

    # --- Phần thi đánh giá năng lực ---
    # Không phải môn THPT, nhưng vài trường ghép thẳng vào tổ hợp nên vẫn cần mã.
    "tu duy dinh luong": "tu-duy-dinh-luong",
    "tu duy dinh tinh": "tu-duy-dinh-tinh",
    "tu duy khoa hoc giai quyet van de": "tu-duy-khoa-hoc",
    "doc hieu": "doc-hieu",

    # --- Năng khiếu: vẽ / mỹ thuật ---
    "ve my thuat": "nk-ve-my-thuat", "ve hinh hoa my thuat": "nk-ve-my-thuat",
    "hinh hoa": "nk-ve-my-thuat", "ve nang khieu": "nk-ve-my-thuat",
    "nang khieu ve nghe thuat 1": "nk-ve-my-thuat",
    "nang khieu ve nghe thuat 2": "nk-ve-trang-tri",
    "trang tri": "nk-ve-trang-tri", "ve trang tri mau": "nk-ve-trang-tri",

    # --- Năng khiếu: âm nhạc ---
    "hat": "nk-hat", "hat - mua": "nk-hat",
    "hat hoac bieu dien nhac cu": "nk-hat",
    "ky xuong am": "nk-ky-xuong-am", "xuong am": "nk-ky-xuong-am",
    "nang khieu am nhac": "nk-am-nhac",
    "nang khieu am nhac 1": "nk-am-nhac", "nang khieu am nhac 2": "nk-ky-xuong-am",

    # --- Năng khiếu: sân khấu, biểu diễn, đọc diễn cảm ---
    "bieu dien nghe thuat": "nk-bieu-dien",
    "nang khieu nghe thuat": "nk-bieu-dien",
    "nang khieu van hoa nghe thuat": "nk-bieu-dien",
    "nang khieu skda 1": "nk-san-khau-dien-anh",
    "nang khieu skda 2": "nk-san-khau-dien-anh",
    "xay dung kich ban su kien": "nk-san-khau-dien-anh",
    "doc dien cam": "nk-doc-dien-cam", "doc ke dien cam": "nk-doc-dien-cam",
    "nang khieu doc dien cam va hat": "nk-doc-dien-cam",

    # --- Năng khiếu: thể dục thể thao, báo chí, mầm non ---
    "nang khieu tdtt": "nk-tdtt",
    "nang khieu the duc the thao": "nk-tdtt",
    "nang khieu bao chi": "nk-bao-chi", "nang kieu bao chi": "nk-bao-chi",
    "nang khieu thuyet trinh": "nk-bao-chi",
    "nang khieu giao duc mam non": "nk-mam-non",
    "nk mam non 1( ke chuyen, doc, dien cam)": "nk-mam-non",
    "nk mam non 2 (hat)": "nk-hat",

    # --- Năng khiếu không nói rõ môn gì ---
    # Trường chỉ ghi "Năng khiếu 1/2" trong đề án. Giữ mã chung thay vì đoán —
    # thí sinh còn phải xem quy định riêng của trường.
    "nang khieu": "nk-chung",
    "nang khieu 1": "nk-chung", "nang khieu 2": "nk-chung-2",
    "nk1": "nk-chung",
}

# Tên môn nguồn ghi mập mờ kiểu "Lý/Hóa/Sinh/Tin" (chọn một trong nhiều môn) hoặc
# "Khoa học/ Tiếng Anh". Không biểu diễn được bằng một mã môn duy nhất → bỏ cả tổ
# hợp và báo cáo, để người phụ trách lấy định nghĩa đúng từ đề án của trường.
_NHIEU_LUA_CHON = re.compile(r"/")

_KHOANG_TRANG = re.compile(r"\s+")


def _chuan_hoa_ten_mon(ten: str) -> str:
    """Đưa tên môn về dạng khoá tra `ALIAS_MON`.

    Xử lý cả dấu cách không ngắt (U+00A0) — nguồn dùng lẫn lộn với dấu cách
    thường, và hai chuỗi trông giống hệt nhau trên màn hình.
    """
    s = unicodedata.normalize("NFKC", ten).replace(" ", " ")
    s = s.replace("Đ", "D").replace("đ", "d")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return _KHOANG_TRANG.sub(" ", s).strip().lower()


def _tach_mon(mo_ta: str) -> list[str]:
    """Tách ô 'Môn chi tiết' thành danh sách tên môn.

    Không tách được bằng `split(',')` đơn thuần: một số tên môn có dấu phẩy nằm
    trong ngoặc đơn — 'NK Mầm non 1( kể chuyện, diễn cảm)' phải là MỘT môn.
    """
    phan: list[str] = []
    hien_tai = ""
    do_sau = 0

    for ky_tu in mo_ta:
        if ky_tu in "([":
            do_sau += 1
        elif ky_tu in ")]":
            do_sau = max(0, do_sau - 1)

        if ky_tu == "," and do_sau == 0:
            phan.append(hien_tai)
            hien_tai = ""
        else:
            hien_tai += ky_tu

    phan.append(hien_tai)
    return [p.strip() for p in phan if p.strip()]


def lay_to_hop() -> tuple[list[dict], list[dict]]:
    """Bóc danh sách tổ hợp môn.

    Returns:
        (tổ hợp hợp lệ, tổ hợp bị loại kèm lý do)
    """
    logger.info("Tải bảng tổ hợp môn...")
    cay = HTMLParser(tai_trang(URL_BANG))

    hop_le: dict[str, dict] = {}
    bi_loai: list[dict] = []
    mon_la: dict[str, str] = {}

    for bang in cay.css("table"):
        for dong in bang.css("tr"):
            o = [x.text(strip=True) for x in dong.css("th,td")]
            if len(o) < 3 or not _MA_TO_HOP.match(o[1]):
                continue

            ma, mo_ta = o[1], o[2]
            if ma in hop_le:
                continue

            ten_mon = _tach_mon(mo_ta)
            if not SO_MON_TOI_THIEU <= len(ten_mon) <= SO_MON_TOI_DA:
                bi_loai.append({
                    "ma": ma, "mo_ta": mo_ta,
                    "ly_do": (
                        f"tách ra {len(ten_mon)} môn, ngoài khoảng "
                        f"{SO_MON_TOI_THIEU}–{SO_MON_TOI_DA} — nhiều khả năng tách chuỗi sai"
                    ),
                })
                continue

            ma_mon: list[str] = []
            loi = ""
            for ten in ten_mon:
                khoa = _chuan_hoa_ten_mon(ten)
                if _NHIEU_LUA_CHON.search(khoa):
                    loi = f"môn {ten!r} là nhiều lựa chọn, cần định nghĩa từ đề án trường"
                    break
                if khoa not in ALIAS_MON:
                    mon_la[khoa] = ten
                    loi = f"chưa có mã cho môn {ten!r}"
                    break
                ma_mon.append(ALIAS_MON[khoa])

            if loi:
                bi_loai.append({"ma": ma, "mo_ta": mo_ta, "ly_do": loi})
                continue

            hop_le[ma] = {
                "ma": ma,
                "mon": ma_mon,
                "mo_ta": mo_ta,
                "nguon_url": URL_BANG,
            }

    ds = sorted(hop_le.values(), key=lambda t: t["ma"])

    logger.info("Tổ hợp môn: %d hợp lệ, %d bị loại", len(ds), len(bi_loai))
    if mon_la:
        logger.warning(
            "%d tên môn chưa có trong ALIAS_MON — bổ sung vào nguon_to_hop.py "
            "rồi chạy lại:\n%s",
            len(mon_la),
            "\n".join(f'    "{k}": "?",  # {v}' for k, v in sorted(mon_la.items())),
        )

    return ds, bi_loai


def ma_mon_da_dung(to_hop: list[dict]) -> set[str]:
    """Tập mã môn thực sự xuất hiện — dùng để đối chiếu với MON_THI ở backend."""
    return {m for t in to_hop for m in t["mon"]}
