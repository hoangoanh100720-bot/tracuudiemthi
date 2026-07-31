"""Chuẩn hoá chuỗi để đối chiếu dữ liệu giữa các nguồn.

VÌ SAO CẦN RIÊNG MỘT MODULE
Cùng một trường, cổng Bộ ghi "TRƯỜNG ĐẠI HỌC BÁCH KHOA HÀ NỘI" còn Wikipedia ghi
"Đại học Bách khoa Hà Nội". So sánh chuỗi thô sẽ trượt gần như toàn bộ. Ở đây gom
mọi phép chuẩn hoá lại một chỗ để hai nguồn được xử lý bằng ĐÚNG một cách — nếu
mỗi nơi tự chuẩn hoá một kiểu thì tỉ lệ khớp phụ thuộc vào thứ tự gọi hàm, và
bug loại đó cực khó phát hiện.

⚠️ Đây là chuẩn hoá để ĐỐI CHIẾU, không phải để hiển thị. Tên lưu vào database
luôn là tên gốc từ cổng Bộ.
"""

from __future__ import annotations

import re
import unicodedata

# Chữ Đ/đ không phân rã được bằng Unicode NFD (là ký tự độc lập chứ không phải
# D + dấu), nên phải thay thủ công TRƯỚC khi chuẩn hoá. Cùng cách xử lý với
# backend/shared/slugify_vi.py — hai nơi phải cho ra kết quả giống nhau.
_DAC_BIET = {"Đ": "D", "đ": "d"}

# Tiền tố mô tả loại hình, không giúp phân biệt trường này với trường kia.
# Bỏ đi để "TRƯỜNG ĐẠI HỌC X" khớp được với "Đại học X" và "ĐH X".
_TIEN_TO_BO = (
    "truong dai hoc",
    "truong cao dang",
    "hoc vien",
    "dai hoc",
    "cao dang",
    "truong",
)

# Viết tắt các trường hay dùng lẫn lộn với dạng đầy đủ.
_VIET_TAT = {
    r"\bdh\b": "dai hoc",
    r"\bcd\b": "cao dang",
    r"\bhv\b": "hoc vien",
    r"\btp\b": "thanh pho",
    r"\bhcm\b": "ho chi minh",
    r"\btphcm\b": "thanh pho ho chi minh",
    r"\bhn\b": "ha noi",
}

_KHOANG_TRANG = re.compile(r"\s+")
_KHONG_PHAI_CHU = re.compile(r"[^a-z0-9\s]+")
# Chú thích Wikipedia dạng [8], [ghi chú 2] — dính vào tên sẽ phá mọi phép khớp.
_CHU_THICH_WIKI = re.compile(r"\[[^\]]{1,20}\]")


def bo_chu_thich(text: str) -> str:
    """Bỏ chú thích Wikipedia dạng [8], [ghi chú 2] còn dính trong tên."""
    return _KHOANG_TRANG.sub(" ", _CHU_THICH_WIKI.sub("", text)).strip()


def bo_dau(text: str) -> str:
    """Bỏ toàn bộ dấu tiếng Việt, giữ chữ cái Latin cơ bản."""
    for goc, thay in _DAC_BIET.items():
        text = text.replace(goc, thay)
    phan_ra = unicodedata.normalize("NFD", text)
    return "".join(c for c in phan_ra if unicodedata.category(c) != "Mn")


def khoa_doi_chieu(ten: str) -> str:
    """Rút một tên trường về dạng khoá dùng để so khớp giữa các nguồn.

    Ví dụ — cả ba dạng dưới đây đều cho ra 'bach khoa ha noi':
        'TRƯỜNG ĐẠI HỌC BÁCH KHOA HÀ NỘI'
        'Đại học Bách khoa Hà Nội'
        'ĐH Bách Khoa Hà Nội[3]'

    ⚠️ Khoá này CÓ THỂ trùng giữa hai trường khác nhau — điển hình là các trường
    thành viên cùng tên trong đại học vùng ('Trường Đại học Khoa học' có ở cả
    Huế, Thái Nguyên và Đà Nẵng). Nơi gọi phải xử lý trường hợp khoá trùng chứ
    không được giả định khoá là duy nhất.
    """
    s = _CHU_THICH_WIKI.sub(" ", ten)
    s = bo_dau(s).lower()
    s = _KHONG_PHAI_CHU.sub(" ", s)
    s = _KHOANG_TRANG.sub(" ", s).strip()

    for mau, thay in _VIET_TAT.items():
        s = re.sub(mau, thay, s)

    # Bỏ tiền tố loại hình. Lặp vì có tên chứa nhiều tầng:
    # "Trường Đại học Bách khoa" → bỏ "truong dai hoc" → "bach khoa"
    doi = True
    while doi:
        doi = False
        for tien_to in _TIEN_TO_BO:
            if s.startswith(tien_to + " "):
                s = s[len(tien_to) + 1 :]
                doi = True
                break

    return _KHOANG_TRANG.sub(" ", s).strip()


# Từ luôn viết thường khi không đứng đầu tên. Chủ yếu là hư từ và các từ trong
# cụm định danh loại hình ("Trường Đại học", KHÔNG phải "Trường Đại Học").
_TU_VIET_THUONG = {
    "và", "của", "tại", "ở", "các", "về", "cho", "với", "theo",
    "thuộc", "trực", "cơ", "sở", "phân", "hiệu",
}

# Danh từ chung ghép nhiều âm tiết. Tiếng Việt chỉ viết hoa âm tiết ĐẦU của
# danh từ chung: 'Bách khoa', không phải 'Bách Khoa'.
#
# ⚠️ Khai theo CỤM chứ không theo âm tiết rời. Âm tiết rời luôn mơ hồ — thêm
# 'gia' để sửa 'Quốc Gia' sẽ đồng thời phá 'Gia Lai' thành 'gia Lai'. Cụm thì
# không bao giờ nhập nhằng.
_CUM_DANH_TU_CHUNG = (
    # Cụm định danh loại hình phải nằm ở đây, không phải ở _TU_VIET_THUONG:
    # 'đẳng' viết thường chỉ khi đứng sau 'cao', còn 'học' chỉ khi sau 'đại'.
    "đại học", "cao đẳng", "học viện", "trung cấp", "quốc dân",
    "bách khoa", "kinh tế", "quốc gia", "quốc tế", "kỹ thuật", "sư phạm",
    "giáo dục", "công nghệ", "công nghiệp", "nông nghiệp", "lâm nghiệp",
    "ngư nghiệp", "thương mại", "ngoại thương", "ngoại ngữ", "ngoại giao",
    "y dược", "y khoa", "dược khoa", "luật khoa", "mỹ thuật", "nghệ thuật",
    "văn hóa", "văn hoá", "thể thao", "thể dục", "du lịch", "hàng hải",
    "hàng không", "giao thông", "vận tải", "xây dựng", "kiến trúc", "mỏ địa chất",
    "thủy lợi", "thuỷ lợi", "thủy sản", "thuỷ sản", "tài chính", "ngân hàng",
    "kế toán", "kiểm toán", "quản trị", "quản lý", "hành chính", "chính trị",
    "khoa học", "tự nhiên", "xã hội", "nhân văn", "ngôn ngữ", "báo chí",
    "tuyên truyền", "lao động", "nội vụ", "tài nguyên", "môi trường",
    "bưu chính", "viễn thông", "điện lực", "dầu khí", "cơ điện", "cơ khí",
    "hóa học", "hoá học", "sinh học", "thực phẩm", "dệt may", "thời trang",
    "an ninh", "cảnh sát", "quân sự", "quốc phòng", "biên phòng", "hậu cần",
    "nhân dân", "công an",
    "quân y", "phòng cháy", "chữa cháy", "chính sách", "phát triển",
    "nghiên cứu", "đào tạo", "bồi dưỡng", "cộng đồng", "dân lập", "tư thục",
    "mật mã", "đo đạc", "bản đồ", "khí tượng", "thủy văn", "thuỷ văn",
    "chăn nuôi", "thú y", "dinh dưỡng", "sức khỏe", "sức khoẻ", "nghề nghiệp",
    "mầm non", "tiểu học", "trung ương", "địa chất", "khoáng sản", "vật liệu",
    "điện tử", "tin học", "tự động", "sáng tạo", "đổi mới", "hữu nghị",
    "hợp tác", "hội nhập", "toán học", "vật lý", "vật lí", "địa lý", "địa lí",
    "lịch sử", "triết học", "tâm lý", "tâm lí", "xây lắp", "trắc địa",
)

# Viết tắt phải giữ nguyên chữ hoa — title-case sẽ biến thành 'Tp.hcm', 'Rmit'.
_VIET_TAT_GIU = {
    "TP", "TP.", "HCM", "TP.HCM", "ĐHQG", "ĐHQGHN", "CNTT", "KHXH", "NV",
    "KHTN", "II", "III", "IV", "I", "-", "–",
    "RMIT", "FPT", "CMC", "TDTU", "PTIT", "SIU", "BUV", "AUV", "VNU", "USTH",
    "PHENIKAA", "FULBRIGHT", "VIETTEL", "EVN", "TNU", "UEH", "UEF", "HUTECH",
}


def ten_hien_thi(ten_hoa: str) -> str:
    """Đưa tên viết HOA TOÀN BỘ của cổng Bộ về dạng đọc được trên website.

        'TRƯỜNG ĐẠI HỌC BÁCH KHOA HÀ NỘI' → 'Trường Đại học Bách khoa Hà Nội'

    Cổng Bộ trả tên viết hoa toàn bộ. Để nguyên thì tiêu đề trang, thẻ <h1> và
    kết quả tìm kiếm của Google đều hiện chữ hoa — trông như spam và làm giảm
    tỉ lệ click.

    Chỉ xử lý tên viết hoa toàn bộ; tên đã có chữ thường thì giữ nguyên vì đó là
    cách trường tự viết, thường đúng hơn mọi quy tắc tự động.
    """
    if ten_hoa != ten_hoa.upper():
        return ten_hoa.strip()

    tu = ten_hoa.split()
    ket_qua: list[str] = []
    # Đánh dấu vị trí phải viết thường vì là âm tiết SAU của một cụm danh từ
    # chung. Tính trước cho cả chuỗi rồi mới duyệt — quyết định này phụ thuộc
    # vào từ đứng trước, không thể suy từ một từ đơn lẻ.
    trong_cum: set[int] = set()
    thuong_het = [t.lower().strip(".,()-–") for t in tu]

    for cum in _CUM_DANH_TU_CHUNG:
        am_tiet = cum.split()
        for i in range(len(thuong_het) - len(am_tiet) + 1):
            if thuong_het[i : i + len(am_tiet)] == am_tiet:
                trong_cum.update(range(i + 1, i + len(am_tiet)))

    for i, t in enumerate(tu):
        loi = t.strip(".,()-–")
        if loi.upper() in _VIET_TAT_GIU:
            ket_qua.append(t)
            continue

        thuong = t.lower()
        # Từ đầu tiên luôn viết hoa, kể cả khi thuộc nhóm viết thường.
        if i > 0 and (thuong.strip(".,()") in _TU_VIET_THUONG or i in trong_cum):
            ket_qua.append(thuong)
            continue

        # Viết hoa chữ CÁI đầu tiên, không phải ký tự đầu tiên: '(đại' phải
        # thành '(Đại'. Bỏ qua bước này thì mọi từ mở đầu bằng dấu ngoặc đều
        # mất chữ hoa.
        vi_tri = next((j for j, c in enumerate(thuong) if c.isalpha()), None)
        if vi_tri is None:
            ket_qua.append(thuong)
        else:
            ket_qua.append(
                thuong[:vi_tri] + thuong[vi_tri].upper() + thuong[vi_tri + 1 :]
            )

    return " ".join(ket_qua)


def lam_sach_dia_diem(text: str) -> str:
    """Rút gọn ô 'Địa điểm' của Wikipedia về một tên tỉnh/thành duy nhất.

    Ô này rất lộn xộn trong thực tế:
        'Hà Nội'
        'Thành phố Hồ Chí Minh[12]'
        'Hà Nội, Thanh Hóa, Nghệ An'   ← trường nhiều cơ sở
        'Thừa Thiên Huế'               ← tên trước sáp nhập 01/07/2025

    Quy ước: lấy địa điểm ĐẦU TIÊN, coi đó là trụ sở chính — khớp với ý nghĩa
    của cột `universities.province` (cơ sở khác ghi ở UniversityMajor.campus).

    KHÔNG ánh xạ tên tỉnh cũ sang tỉnh mới ở đây. Việc đó thuộc về lệnh seed
    phía Django, nơi có sẵn bảng `province_aliases` với 37 ánh xạ — nhân bản
    logic sang tools/ là cách chắc chắn nhất để hai bên lệch nhau về sau.
    """
    s = _CHU_THICH_WIKI.sub("", text)
    s = s.split(",")[0].split(" và ")[0].split("/")[0]
    return _KHOANG_TRANG.sub(" ", s).strip(" -–—.").strip()
