"""Lấy danh mục thống kê ngành đào tạo cấp IV (Thông tư 09/2022/TT-BGDĐT).

CẤU TRÚC MÃ NGÀNH (Điều 4 Thông tư 09/2022)
    7  48  02  01
    │  │   │   └── cấp IV: ngành trong nhóm ngành
    │  │   └────── cấp III: nhóm ngành đào tạo
    │  └────────── cấp II: lĩnh vực đào tạo
    └───────────── cấp I: trình độ (7 = đại học, 8 = thạc sĩ, 9 = tiến sĩ)

Nhờ vậy suy ra được nhóm ngành cha từ chính mã ngành — không cần nguồn riêng cho
bảng `major_fields`.

⚠️ MÃ NGÀNH PHẢI LÀ CHUỖI, không bao giờ là số. Mã có thể bắt đầu bằng 0 và
không bao giờ dùng để tính toán.

VỀ NGUỒN
Văn bản gốc là PDF SCAN 18 MB (datafiles.chinhphu.vn), phải OCR mới đọc được —
xem URL_PDF_GOC bên dưới. Bản HTML dùng ở đây đã được bóc sẵn thành bảng sạch,
nên lấy HTML trước cho nhanh; đối chiếu với PDF gốc là việc của bước kiểm định
riêng (`--doi-chieu-pdf`, cần GEMINI_API_KEYS).
"""

from __future__ import annotations

import logging
import re

from selectolax.parser import HTMLParser
from shared.http import tai_trang

logger = logging.getLogger(__name__)

# Văn bản gốc — giữ ở đây để mọi bản ghi truy được về nguồn pháp lý.
URL_VAN_BAN = (
    "https://thuvienphapluat.vn/van-ban/Giao-duc/"
    "Thong-tu-09-2022-TT-BGDDT-Danh-muc-thong-ke-nganh-dao-tao-giao-duc-dai-hoc-516993.aspx"
)
URL_PDF_GOC = "https://datafiles.chinhphu.vn/cpp/files/vbpq/2022/06/09-bgddt.pdf"

# Bảng HTML đã bóc sẵn từ Phụ lục của Thông tư.
URL_BANG = "https://dpe.edu.vn/danh-muc-nganh-nghe-dao-tao-dai-hoc/"

_MA_NGANH = re.compile(r"^\d{7}$")

# Tên lĩnh vực đào tạo (cấp II) theo Phụ lục Thông tư 09/2022. Dùng để đặt tên
# cho `major_fields` — nguồn HTML chỉ có tên nhóm nằm rải rác trong dòng tiêu đề
# nên không tin được, còn danh sách này là cố định và tra cứu được.
LINH_VUC_CAP_II = {
    "14": "Khoa học giáo dục và đào tạo giáo viên",
    "21": "Nghệ thuật",
    "22": "Nhân văn",
    "31": "Khoa học xã hội và hành vi",
    "32": "Báo chí và thông tin",
    "34": "Kinh doanh và quản lý",
    "38": "Pháp luật",
    "42": "Khoa học sự sống",
    "44": "Khoa học tự nhiên",
    "46": "Toán và thống kê",
    "48": "Máy tính và công nghệ thông tin",
    "51": "Công nghệ kỹ thuật",
    "52": "Kỹ thuật",
    "54": "Sản xuất và chế biến",
    "58": "Kiến trúc và xây dựng",
    "62": "Nông, lâm nghiệp và thuỷ sản",
    "64": "Thú y",
    "72": "Sức khoẻ",
    "76": "Dịch vụ xã hội",
    "81": "Du lịch, khách sạn, thể thao và dịch vụ cá nhân",
    "84": "Dịch vụ vận tải",
    "85": "Môi trường và bảo vệ môi trường",
    "86": "An ninh, quốc phòng",
}


def _o_van_ban(dong) -> list[str]:
    return [o.text(strip=True) for o in dong.css("th,td")]


def lay_nganh() -> tuple[list[dict], list[dict]]:
    """Bóc danh mục ngành cấp IV.

    Returns:
        (danh sách ngành, danh sách nhóm ngành cấp II)
    """
    logger.info("Tải bảng danh mục ngành...")
    cay = HTMLParser(tai_trang(URL_BANG))

    nganh: dict[str, dict] = {}
    bo_qua = 0

    for bang in cay.css("table"):
        for dong in bang.css("tr"):
            o = _o_van_ban(dong)
            if len(o) < 2:
                continue

            ma, ten = o[0].strip(), o[1].strip()

            # Dòng tiêu đề nhóm ('Mã ngành | Tên ngành') lặp lại nhiều lần
            # giữa bảng — bỏ qua bằng cách chỉ nhận mã đúng 7 chữ số.
            if not _MA_NGANH.match(ma):
                if ma and ma.lower() not in ("mã ngành", ""):
                    bo_qua += 1
                continue

            if not ten:
                logger.warning("Mã %s không có tên ngành — bỏ qua", ma)
                continue

            cap_ii = ma[1:3]
            if cap_ii not in LINH_VUC_CAP_II:
                logger.warning(
                    "Mã %s (%s) thuộc lĩnh vực cấp II %r chưa có trong danh sách "
                    "— kiểm tra lại, có thể Thông tư đã bổ sung lĩnh vực mới",
                    ma, ten, cap_ii,
                )
                continue

            # Ghi chú cột 3–4 của nguồn: ngành bổ sung sau, ngành hết hiệu lực.
            ghi_chu = " · ".join(x for x in o[2:4] if x) if len(o) > 2 else ""

            if ma in nganh and nganh[ma]["ten"] != ten:
                logger.warning(
                    "Mã %s xuất hiện hai lần với tên khác nhau: %r vs %r",
                    ma, nganh[ma]["ten"], ten,
                )
                continue

            nganh[ma] = {
                "ma": ma,
                "ten": ten,
                "ma_linh_vuc": cap_ii,
                "ghi_chu": ghi_chu,
                "nguon_url": URL_VAN_BAN,
            }

    ds_nganh = sorted(nganh.values(), key=lambda n: n["ma"])

    # Chỉ xuất lĩnh vực thật sự có ngành — tạo bản ghi rỗng cho 24 lĩnh vực rồi
    # để trống là cách nhanh nhất tạo ra trang thin content bị Google phạt.
    co_dung = {n["ma_linh_vuc"] for n in ds_nganh}
    ds_linh_vuc = [
        {"ma": ma, "ten": ten}
        for ma, ten in sorted(LINH_VUC_CAP_II.items())
        if ma in co_dung
    ]

    logger.info(
        "Danh mục ngành: %d ngành thuộc %d lĩnh vực (%d dòng không phải mã ngành, đã bỏ)",
        len(ds_nganh), len(ds_linh_vuc), bo_qua,
    )

    if len(ds_nganh) < 300:
        logger.error(
            "Chỉ bóc được %d ngành — danh mục thật có ~480. Nguồn đã đổi layout?",
            len(ds_nganh),
        )

    return ds_nganh, ds_linh_vuc
