"""Parser bóc bảng điểm chuẩn từ HTML.

TRIẾT LÝ THIẾT KẾ
Khoảng 450 trường, mỗi trường một layout. Viết 450 parser riêng là không khả thi
và không bảo trì nổi. Thay vào đó: vài parser dùng chung, tham số hoá bằng YAML
trong config/targets.yaml.

Thêm trường mới = thêm một block YAML. Chỉ khi layout thật sự lạ mới cần parser riêng.

⚠️ SAI ÁNH XẠ CỘT LÀ NGUYÊN NHÂN SỐ 1 GÂY DỮ LIỆU RÁC.
Vì vậy mọi giá trị bóc ra đều đi qua hàm kiểm tra ở dưới, và bất thường được ghi
thành cảnh báo để người duyệt chú ý — chứ không im lặng bỏ qua.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from selectolax.parser import HTMLParser
from shared.slugify_vi import chuan_hoa_ten

logger = logging.getLogger(__name__)


@dataclass
class BanGhiDiemChuan:
    """Một dòng điểm chuẩn đã bóc tách.

    Tên trường khớp với payload mà Ingest API nhận (backend/admin/apps/ingest).
    """

    ma_truong: str
    ma_nganh: str
    ten_nganh: str
    nam: int
    diem: str          # Giữ dạng chuỗi để không mất chữ số thập phân khi qua JSON
    phuong_thuc: str = "thpt"
    to_hop: str | None = None
    chi_tieu: int | None = None
    he_dao_tao: str = ""
    co_so: str = ""
    ghi_chu: str = ""
    nguon_url: str = ""
    canh_bao: list[str] = field(default_factory=list)


# Điểm chuẩn thang 30 hầu như luôn nằm trong 10–30. Ngoài khoảng này gần như
# chắc chắn là bóc nhầm cột (hay gặp nhất: lấy trúng cột chỉ tiêu).
DIEM_MIN = Decimal("5")
DIEM_MAX = Decimal("30")

# ⚠️ RANH GIỚI TỪ (\b) Ở HAI ĐẦU LÀ BẮT BUỘC.
# Thiếu nó, chuỗi "1250" (cột chỉ tiêu bị bóc nhầm) sẽ khớp thành "12" — một
# con số nằm gọn trong khoảng điểm hợp lệ nên lọt qua mọi kiểm tra và âm thầm
# ghi vào database. Có \b thì "1250" không khớp gì cả và sinh cảnh báo.
_RE_DIEM = re.compile(r"\b(\d{1,2}[.,]\d{1,2}|\d{1,2})\b")
_RE_MA_NGANH = re.compile(r"\b(\d{7})\b")
_RE_TO_HOP = re.compile(r"\b([A-DVX]\d{2})\b")


def _doc_diem(text: str) -> tuple[Decimal | None, list[str]]:
    """Bóc điểm số từ một ô bảng.

    Xử lý được cả dấu phẩy thập phân kiểu Việt Nam ("24,5") lẫn dấu chấm.
    """
    text = chuan_hoa_ten(text)
    if not text:
        return None, ["Ô điểm rỗng"]

    khop = _RE_DIEM.search(text)
    if not khop:
        return None, [f"Không tìm thấy số trong ô điểm: {text!r}"]

    try:
        diem = Decimal(khop.group(1).replace(",", "."))
    except InvalidOperation:
        return None, [f"Không đọc được điểm: {text!r}"]

    canh_bao: list[str] = []
    if not (DIEM_MIN <= diem <= DIEM_MAX):
        canh_bao.append(
            f"Điểm {diem} ngoài khoảng hợp lý ({DIEM_MIN}–{DIEM_MAX}) — "
            f"nhiều khả năng bóc nhầm cột. Nguyên văn: {text!r}"
        )

    return diem, canh_bao


def _doc_ma_nganh(text: str) -> tuple[str, list[str]]:
    """Bóc mã ngành 7 chữ số."""
    text = chuan_hoa_ten(text)
    khop = _RE_MA_NGANH.search(text)
    if khop:
        return khop.group(1), []
    # Không có mã ngành vẫn cho qua — một số trường chỉ ghi tên ngành. Người
    # duyệt sẽ đối chiếu bằng tên. Nhưng phải cảnh báo vì thiếu mã thì việc
    # ghép với danh mục ngành sẽ kém chính xác.
    return "", [f"Không tìm thấy mã ngành 7 chữ số trong: {text!r}"]


def _doc_to_hop(text: str) -> list[str]:
    """Bóc danh sách mã tổ hợp. Một ngành thường xét nhiều tổ hợp."""
    return _RE_TO_HOP.findall(chuan_hoa_ten(text).upper())


def _doc_so_nguyen(text: str) -> int | None:
    so = re.sub(r"[^\d]", "", text or "")
    return int(so) if so else None


def parse_table_standard(
    html: str,
    *,
    target: dict,
    nam: int,
) -> list[BanGhiDiemChuan]:
    """Parser cho bảng HTML thông thường — mỗi dòng một ngành.

    Đây là dạng phổ biến nhất, dùng được cho phần lớn trường.

    Cấu hình trong targets.yaml:
        selector: "table.score-table"     # CSS chọn bảng
        cot: { ma_nganh: 0, ten_nganh: 1, to_hop: 2, diem: 3 }
    """
    cay = HTMLParser(html)
    bang = cay.css_first(target["selector"])

    if bang is None:
        logger.error(
            "[%s] Không tìm thấy bảng khớp selector %r — "
            "trường có thể đã đổi layout, cần cập nhật targets.yaml",
            target["ma_truong"], target["selector"],
        )
        return []

    cot = target["cot"]
    ket_qua: list[BanGhiDiemChuan] = []

    for i, dong in enumerate(bang.css("tr")):
        o = dong.css("td")
        if not o:
            continue  # Dòng tiêu đề (chỉ có th)

        # Bỏ qua dòng không đủ cột — thường là dòng gộp tiêu đề nhóm ngành
        so_cot_can = max(cot.values()) + 1
        if len(o) < so_cot_can:
            continue

        # noqa B023: ruff cảnh báo `o` là biến vòng lặp bị bắt trong closure.
        # Ở đây an toàn vì `lay` được gọi hết ngay trong cùng vòng lặp, không
        # lưu lại để gọi sau. Nếu về sau có ai đem `lay` ra ngoài vòng lặp thì
        # cảnh báo này thành lỗi thật — giữ chú thích để biết mà xem lại.
        def lay(ten_cot: str) -> str:
            idx = cot.get(ten_cot)
            return o[idx].text(strip=True) if idx is not None and idx < len(o) else ""  # noqa: B023

        canh_bao: list[str] = []

        diem, cb_diem = _doc_diem(lay("diem"))
        canh_bao.extend(cb_diem)
        if diem is None:
            # Không có điểm thì bản ghi vô nghĩa — bỏ qua, nhưng ghi log để
            # phát hiện nếu cả bảng đều hỏng.
            logger.debug("[%s] Dòng %d: bỏ qua vì không đọc được điểm", target["ma_truong"], i)
            continue

        ma_nganh, cb_ma = _doc_ma_nganh(lay("ma_nganh"))
        canh_bao.extend(cb_ma)

        ten_nganh = chuan_hoa_ten(lay("ten_nganh"))
        if not ten_nganh:
            canh_bao.append("Thiếu tên ngành")

        cac_to_hop = _doc_to_hop(lay("to_hop"))

        # Một ngành xét nhiều tổ hợp → tách thành nhiều bản ghi, vì mỗi tổ hợp
        # là một mức điểm chuẩn độc lập trong mô hình dữ liệu.
        for th in cac_to_hop or [None]:
            ket_qua.append(
                BanGhiDiemChuan(
                    ma_truong=target["ma_truong"],
                    ma_nganh=ma_nganh,
                    ten_nganh=ten_nganh,
                    nam=nam,
                    diem=str(diem),
                    to_hop=th,
                    chi_tieu=_doc_so_nguyen(lay("chi_tieu")),
                    he_dao_tao=chuan_hoa_ten(lay("he_dao_tao")),
                    ghi_chu=chuan_hoa_ten(lay("ghi_chu")),
                    nguon_url=target["url"],
                    canh_bao=list(canh_bao),
                )
            )

    logger.info("[%s] Bóc được %d bản ghi", target["ma_truong"], len(ket_qua))
    return ket_qua


def parse_table_multiyear(
    html: str,
    *,
    target: dict,
    nam: int | None = None,
) -> list[BanGhiDiemChuan]:
    """Parser cho bảng có NHIỀU CỘT NĂM cạnh nhau.

    Một số trường trình bày điểm chuẩn 3–5 năm trong cùng một bảng, mỗi năm một
    cột. Dạng này rất có giá trị: một lần crawl lấy được nhiều năm lịch sử.

    Cấu hình:
        cot: { ma_nganh: 0, ten_nganh: 1 }
        cot_nam_bat_dau: 2
        cac_nam: [2025, 2024, 2023]
    """
    cay = HTMLParser(html)
    bang = cay.css_first(target["selector"])
    if bang is None:
        logger.error("[%s] Không tìm thấy bảng %r", target["ma_truong"], target["selector"])
        return []

    cot = target["cot"]
    bat_dau = target["cot_nam_bat_dau"]
    cac_nam = target["cac_nam"]

    ket_qua: list[BanGhiDiemChuan] = []

    for dong in bang.css("tr"):
        o = dong.css("td")
        if len(o) < bat_dau + len(cac_nam):
            continue

        ma_nganh, cb_ma = _doc_ma_nganh(o[cot["ma_nganh"]].text(strip=True))
        ten_nganh = chuan_hoa_ten(o[cot["ten_nganh"]].text(strip=True))

        for offset, nam_cot in enumerate(cac_nam):
            diem, cb_diem = _doc_diem(o[bat_dau + offset].text(strip=True))
            if diem is None:
                # Ô rỗng ở bảng nhiều năm là bình thường — ngành mới mở thì các
                # năm trước không có dữ liệu. Không cảnh báo.
                continue

            ket_qua.append(
                BanGhiDiemChuan(
                    ma_truong=target["ma_truong"],
                    ma_nganh=ma_nganh,
                    ten_nganh=ten_nganh,
                    nam=nam_cot,
                    diem=str(diem),
                    nguon_url=target["url"],
                    canh_bao=cb_ma + cb_diem,
                )
            )

    logger.info(
        "[%s] Bóc được %d bản ghi qua %d năm",
        target["ma_truong"], len(ket_qua), len(cac_nam),
    )
    return ket_qua


# Bảng tra parser theo tên khai báo trong targets.yaml
PARSERS = {
    "table_standard": parse_table_standard,
    "table_multiyear": parse_table_multiyear,
}
