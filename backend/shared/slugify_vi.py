"""Chuẩn hoá chuỗi tiếng Việt thành slug URL.

Dùng chung cho cả ba nơi — backend/admin, backend/api và tools/ — để slug sinh ra
ở crawler LUÔN khớp với slug Django lưu trong DB. Nếu mỗi nơi tự viết một hàm,
crawler sẽ tạo bản ghi trùng ("dai-hoc-bach-khoa" vs "đại-học-bách-khoa").

Ví dụ:
    >>> slugify_vi("Đại học Bách khoa Hà Nội")
    'dai-hoc-bach-khoa-ha-noi'
    >>> slugify_vi("Kỹ thuật Điện – Điện tử")
    'ky-thuat-dien-dien-tu'
"""

from __future__ import annotations

import re
import unicodedata

# Chữ Đ/đ không phân rã được bằng Unicode NFD (nó là ký tự độc lập, không phải
# D + dấu gạch ngang), nên phải thay thủ công TRƯỚC khi chuẩn hoá.
_DAC_BIET = {
    "Đ": "D",
    "đ": "d",
}

# Các loại gạch ngang và nháy "thông minh" hay gặp khi copy từ Word/PDF của các
# trường. Không xử lý sẽ ra slug lỗi kiểu "dien-–-dien-tu".
#
# Dùng escape Unicode thay vì ký tự trực tiếp: các ký tự này trông gần giống
# nhau trong editor (– và — và -) nên viết thẳng rất dễ nhầm và cực khó soi khi
# review code.
_DAU_CAU_LA = str.maketrans(
    {
        "–": "-",  # – en dash
        "—": "-",  # — em dash
        "‐": "-",  # ‐ hyphen
        "‑": "-",  # ‑ non-breaking hyphen
        "‘": "",   # ' nháy đơn trái
        "’": "",   # ' nháy đơn phải
        "“": "",   # " nháy kép trái
        "”": "",   # " nháy kép phải
    }
)

_KHONG_PHAI_CHU = re.compile(r"[^a-z0-9]+")
_GACH_THUA = re.compile(r"-{2,}")


def bo_dau(text: str) -> str:
    """Bỏ toàn bộ dấu tiếng Việt, giữ nguyên chữ cái Latin cơ bản."""
    for goc, thay in _DAC_BIET.items():
        text = text.replace(goc, thay)

    # NFD tách ký tự có dấu thành chữ gốc + dấu kết hợp, sau đó loại bỏ
    # mọi ký tự thuộc nhóm Mn (Mark, nonspacing) chính là các dấu.
    phan_ra = unicodedata.normalize("NFD", text)
    return "".join(c for c in phan_ra if unicodedata.category(c) != "Mn")


def slugify_vi(text: str, max_length: int = 120) -> str:
    """Chuyển chuỗi tiếng Việt thành slug an toàn cho URL.

    Args:
        text: Chuỗi gốc, ví dụ tên trường lấy từ website.
        max_length: Độ dài tối đa. Cắt theo ranh giới từ, không cắt giữa chừng
            để slug vẫn đọc được.

    Returns:
        Slug chỉ gồm [a-z0-9-], không có gạch thừa ở đầu/cuối.
    """
    if not text:
        return ""

    text = text.translate(_DAU_CAU_LA)
    text = bo_dau(text)
    text = text.lower()
    text = _KHONG_PHAI_CHU.sub("-", text)
    text = _GACH_THUA.sub("-", text).strip("-")

    if len(text) <= max_length:
        return text

    # Cắt tại dấu gạch gần nhất trước giới hạn để không tạo ra từ cụt.
    cat = text[:max_length].rsplit("-", 1)[0]
    return cat or text[:max_length]


def chuan_hoa_ten(text: str) -> str:
    """Chuẩn hoá tên hiển thị: gộp khoảng trắng, bỏ khoảng trắng thừa.

    KHÔNG bỏ dấu — dùng cho tên hiển thị, không phải slug. Crawler nên gọi hàm
    này trước khi gửi dữ liệu về ingest, vì HTML từ site các trường thường dính
    &nbsp; và xuống dòng lung tung.
    """
    if not text:
        return ""
    text = text.replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()
