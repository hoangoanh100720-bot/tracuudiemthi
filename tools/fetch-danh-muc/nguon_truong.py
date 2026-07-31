"""Lấy danh sách cơ sở đào tạo từ cổng tuyển sinh Bộ GD&ĐT, làm giàu bằng Wikipedia.

VÌ SAO HAI NGUỒN
Cổng Bộ là nguồn DUY NHẤT đúng về mã trường — mã này thí sinh dùng để đăng ký
nguyện vọng, và là khoá đối chiếu tin cậy nhất giữa mọi nguồn dữ liệu khác của
dự án. Nhưng cổng chỉ trả về mã + tên, không có tỉnh.

`universities.province` là NOT NULL + PROTECT, nên không có tỉnh thì không nạp
được trường. Wikipedia bù đúng chỗ thiếu đó (bảng có cột Địa điểm / Trụ sở),
và là dữ kiện hành chính công khai nên dùng được thoải mái.

Trường nào không khớp được Wikipedia sẽ nằm trong `truong_chua_khop.json` để gán
tỉnh tay — KHÔNG đoán bừa. Gán sai tỉnh sinh ra URL sai, và sửa URL sau khi
Google đã index đồng nghĩa với mất thứ hạng của trang đó.
"""

from __future__ import annotations

import json
import logging
import re
import string

from chuan_hoa import bo_chu_thich, khoa_doi_chieu, lam_sach_dia_diem, ten_hien_thi
from selectolax.parser import HTMLParser
from shared.http import gui_form, tai_trang

logger = logging.getLogger(__name__)

# =============================================================================
# Nguồn 1 — Cổng tuyển sinh Bộ GD&ĐT (chính thức)
# =============================================================================
# Trang /ts/thong-tin có hai tab: Sở GD&ĐT (Type=0) và cơ sở đào tạo (Type=1).
# Danh sách được nhúng thẳng vào HTML trả về dưới dạng `var lstData = eval([...])`
# nên không cần chạy JavaScript.
#
# ⚠️ Endpoint phân trang (`ThongTinPaging`) trả 302 về trang lỗi khi gọi từ ngoài
# trình duyệt, nên KHÔNG lấy được trang 2 trở đi. Cách vòng qua: tìm kiếm theo
# TIỀN TỐ MÃ. Mỗi lần trả tối đa 20 bản ghi kèm `TotalRecord` — bucket nào vượt
# 20 thì đào sâu thêm một ký tự.
URL_TRANG = "https://tuyensinh.moet.gov.vn/ts/thong-tin"
URL_TIM = "https://tuyensinh.moet.gov.vn/ts/ThongTinTruong/SearchData?Length=14"

SO_BAN_GHI_MOI_TRANG = 20
# Mã trường của Bộ là 3 ký tự, gồm cả chữ và số (BKA, QSB, C12...).
KY_TU_MA = string.ascii_uppercase + string.digits

_LST_DATA = re.compile(r"var\s+lstData\s*=\s*eval\((\[.*?\])\)\s*;", re.DOTALL)

# =============================================================================
# Nguồn 2 — Wikipedia tiếng Việt (bổ sung tỉnh/thành)
# =============================================================================
URL_WIKI = (
    "https://vi.wikipedia.org/w/api.php?action=parse"
    "&page=Danh%20s%C3%A1ch%20tr%C6%B0%E1%BB%9Dng%20%C4%91%E1%BA%A1i%20h%E1%BB%8Dc"
    "%2C%20h%E1%BB%8Dc%20vi%E1%BB%87n%20v%C3%A0%20cao%20%C4%91%E1%BA%B3ng%20t%E1%BA"
    "%A1i%20Vi%E1%BB%87t%20Nam&prop=text&format=json&formatversion=2"
)

# Tiêu đề cột thay đổi theo từng bảng (31 bảng, đặt tên không thống nhất), nên
# dò theo tiêu đề thay vì theo chỉ số cột. Chỉ số cột sẽ hỏng ngay khi ai đó
# thêm một cột vào một bảng bất kỳ.
COT_TEN = ("tên trường", "đơn vị thành viên", "đơn vị trực thuộc")
# ⚠️ KHÔNG thêm "đơn vị quản lý" vào đây: cột đó chứa tên bộ chủ quản
# ("Bộ Công Thương"), không phải địa danh. Cột "UBND" thì ngược lại — nội dung
# là tên tỉnh nên dùng được.
COT_DIA_DIEM = ("địa điểm", "trụ sở chính", "trụ sở", "ubnd")

# =============================================================================
# Nguồn 3 — suy từ chính tên trường
# =============================================================================
# Wikipedia không phủ hết 405 trường. Ba nhóm dưới đây suy được tỉnh từ tên một
# cách CHẮC CHẮN, không phải đoán mò:
#
#   1. Trường thành viên của đại học vùng — "TRƯỜNG ĐẠI HỌC LUẬT, ĐẠI HỌC HUẾ"
#      đóng tại Huế theo định nghĩa của mô hình đại học vùng.
#   2. Phân hiệu — "Phân hiệu Đại học Đà Nẵng tại Kon Tum" nói thẳng địa điểm.
#   3. Tên trường chứa tên tỉnh — "TRƯỜNG CAO ĐẲNG SƯ PHẠM NGHỆ AN".
#
# Nhóm 3 yếu nhất (có "Đại học Hùng Vương" ở cả Phú Thọ lẫn TP.HCM), nên mọi bản
# ghi đều mang theo `nguon_tinh` để người duyệt biết cái nào cần soi lại.

# Khoá đối chiếu của đại học vùng/quốc gia → tỉnh đặt trụ sở.
DAI_HOC_VUNG = {
    "hue": "Huế",
    "da nang": "Đà Nẵng",
    "thai nguyen": "Thái Nguyên",
    "quoc gia ha noi": "Hà Nội",
    "quoc gia thanh pho ho chi minh": "TP.HCM",
    "quoc gia tp ho chi minh": "TP.HCM",
}

# Tên tỉnh/thành xuất hiện trong tên trường. Gồm cả tên TRƯỚC sáp nhập
# 01/07/2025 (Hà Tây, Bắc Kạn, Yên Bái...) vì tên trường thường không đổi theo.
#
# ⚠️ Danh sách này chỉ để PHÁT HIỆN tên tỉnh trong chuỗi. Việc quy tên cũ về
# tỉnh hiện tại là của lệnh seed phía Django, nơi có bảng `province_aliases`.
TEN_TINH_NHAN_DANG = (
    "Hà Nội", "TP.HCM", "Hồ Chí Minh", "Hải Phòng", "Đà Nẵng", "Cần Thơ", "Huế",
    "Tuyên Quang", "Lào Cai", "Thái Nguyên", "Phú Thọ", "Bắc Ninh", "Hưng Yên",
    "Ninh Bình", "Quảng Trị", "Quảng Ngãi", "Gia Lai", "Khánh Hòa", "Lâm Đồng",
    "Đắk Lắk", "Đồng Nai", "Tây Ninh", "Vĩnh Long", "Đồng Tháp", "Cà Mau",
    "An Giang", "Điện Biên", "Lai Châu", "Sơn La", "Lạng Sơn", "Quảng Ninh",
    "Thanh Hóa", "Nghệ An", "Hà Tĩnh", "Cao Bằng",
    # Tên trước sáp nhập — vẫn còn trong tên nhiều trường
    "Hà Tây", "Thừa Thiên Huế", "Bà Rịa - Vũng Tàu", "Vũng Tàu", "Bình Dương",
    "Hà Nam", "Nam Định", "Vĩnh Phúc", "Hòa Bình", "Bắc Giang", "Hải Dương",
    "Thái Bình", "Yên Bái", "Hà Giang", "Bắc Kạn", "Quảng Nam", "Kon Tum",
    "Bình Định", "Phú Yên", "Ninh Thuận", "Bình Thuận", "Đắk Nông",
    "Bình Phước", "Long An", "Bến Tre", "Trà Vinh", "Tiền Giang", "Bạc Liêu",
    "Sóc Trăng", "Hậu Giang", "Kiên Giang", "Quảng Bình",
)


def _boc_danh_sach(noi_dung: str) -> tuple[list[dict], int]:
    """Lấy danh sách cơ sở đào tạo và tổng số bản ghi từ phản hồi của cổng Bộ.

    Cổng trả về HAI định dạng tuỳ header:
      - có `X-Requested-With: XMLHttpRequest` → JSON thuần `{"ListItem": [...]}`
      - không có                             → HTML nhúng `var lstData = eval([...])`

    Xử lý cả hai để script không gãy nếu cổng đổi cách phản hồi. `TotalRecord`
    nằm trong TỪNG bản ghi (không phải ở cấp gói) — đây là cách ASP.NET cũ hay
    gắn kèm, nhìn thừa nhưng là thứ duy nhất cho biết còn bao nhiêu bản ghi chưa
    lấy được.
    """
    data: list[dict] = []

    try:
        goi = json.loads(noi_dung)
        if isinstance(goi, dict) and isinstance(goi.get("ListItem"), list):
            data = goi["ListItem"]
    except json.JSONDecodeError:
        khop = _LST_DATA.search(noi_dung)
        if khop is not None:
            try:
                data = json.loads(khop.group(1))
            except json.JSONDecodeError as exc:
                logger.error("lstData không phải JSON hợp lệ: %s", exc)
                return [], 0

    if not data:
        return [], 0

    tong = data[0].get("TotalRecord") or len(data)
    return data, tong


def _tim_theo_tien_to(tien_to: str) -> tuple[list[dict], int]:
    """Gọi cổng Bộ với một tiền tố mã, trả về (bản ghi, tổng số khớp)."""
    noi_dung = gui_form(
        URL_TIM,
        {"Type": "1", "Code": tien_to, "Name": ""},
        referer=URL_TRANG,
    )
    return _boc_danh_sach(noi_dung)


def lay_truong_tu_bo() -> list[dict]:
    """Duyệt toàn bộ cơ sở đào tạo trên cổng Bộ bằng cách đào theo tiền tố mã.

    Đệ quy: gọi với tiền tố 1 ký tự; bucket nào có nhiều hơn 20 kết quả thì
    không thể lấy hết trong một lần → đào tiếp với tiền tố dài thêm một ký tự.

    Thực tế 405 trường rải trên 36 ký tự đầu nên đa số bucket dưới 20; chỉ vài
    bucket phải đào sâu. Tổng khoảng 40–80 request, chạy ở 2 req/s.
    """
    thu_duoc: dict[str, dict] = {}

    def dao(tien_to: str) -> None:
        ds, tong = _tim_theo_tien_to(tien_to)
        moi = 0
        for r in ds:
            ma = (r.get("MA") or "").strip()
            ten = (r.get("TEN_DON_VI") or "").strip()
            if ma and ten and ma not in thu_duoc:
                # `Id` là khoá nội bộ của cổng Bộ, cần để gọi ViewDetail lấy
                # website. Không lưu vào database — chỉ dùng trong lúc crawl.
                thu_duoc[ma] = {"ma": ma, "ten": ten, "id_bo": r.get("Id") or ""}
                moi += 1

        logger.info(
            "  [%s] %d/%d bản ghi (%d mới, tổng đã có %d)",
            tien_to or "*", len(ds), tong, moi, len(thu_duoc),
        )

        if tong <= SO_BAN_GHI_MOI_TRANG:
            return

        # Bucket đầy → còn bản ghi chưa thấy, đào sâu thêm một ký tự.
        if len(tien_to) >= 3:
            logger.warning(
                "Tiền tố %r vẫn đầy ở độ dài 3 — mã trường dài hơn 3 ký tự? "
                "Có %d bản ghi có thể bị bỏ sót.",
                tien_to, tong - len(ds),
            )
            return

        for ky_tu in KY_TU_MA:
            dao(tien_to + ky_tu)

    logger.info("Duyệt cổng Bộ GD&ĐT theo tiền tố mã trường...")
    for ky_tu in KY_TU_MA:
        dao(ky_tu)

    ds = sorted(thu_duoc.values(), key=lambda t: t["ma"])
    logger.info("Cổng Bộ: thu được %d cơ sở đào tạo", len(ds))
    return ds


def _bang_thanh_luoi(bang) -> list[list[str]]:
    """Khai triển một bảng HTML thành lưới chữ nhật, xử lý rowspan/colspan.

    ⚠️ ĐÂY LÀ PHẦN KHÔNG ĐƯỢC BỎ QUA. Bảng Wikipedia gộp ô địa điểm theo chiều
    dọc: 'Hà Nội' khai rowspan="12" rồi 11 dòng sau KHÔNG có ô đó nữa. Đọc thô
    bằng `tr.css('td')` sẽ khiến 11 dòng ấy lệch một cột — tên trường bị đọc
    thành ô viết tắt, và địa điểm thì mất.

    Bỏ qua bước này thì kết quả không chỉ thiếu mà còn SAI: trường bị gán nhầm
    tỉnh của dòng khác, và sai tỉnh nghĩa là sai URL.
    """
    luoi: list[list[str]] = []
    # {chỉ số dòng: {chỉ số cột: nội dung}} — ô bị gộp dọc chờ sẵn ở dòng sau.
    treo: dict[int, dict[int, str]] = {}

    for i, dong in enumerate(bang.css("tr")):
        hang: list[str] = []
        cot = 0

        # noqa B023: `i` và `hang` là biến vòng lặp bị bắt trong closure. An
        # toàn vì `dat_o_treo` chỉ được gọi trong chính vòng lặp này, ngay sau
        # khi định nghĩa — không có chuyện gọi trễ với giá trị cũ.
        def dat_o_treo() -> None:
            nonlocal cot
            while cot in treo.get(i, {}):  # noqa: B023
                hang.append(treo[i][cot])  # noqa: B023
                cot += 1

        dat_o_treo()

        for o in dong.css("th,td"):
            noi_dung = o.text(strip=True)
            try:
                so_dong = max(1, int(o.attributes.get("rowspan") or 1))
                so_cot = max(1, int(o.attributes.get("colspan") or 1))
            except ValueError:
                so_dong = so_cot = 1

            for _ in range(so_cot):
                hang.append(noi_dung)
                for d in range(1, so_dong):
                    treo.setdefault(i + d, {})[cot] = noi_dung
                cot += 1
                dat_o_treo()

        luoi.append(hang)

    return luoi


URL_CHI_TIET = "https://tuyensinh.moet.gov.vn/ts/ThongTinTruong/ViewDetail"

# Trong modal chi tiết, mỗi cặp là <label>Nhãn:</label> rồi tới <div> giá trị.
_NHAN_GIA_TRI = re.compile(
    r"<label[^>]*>\s*([^<:]+):\s*</label>\s*<div[^>]*>(.*?)</div>",
    re.DOTALL | re.IGNORECASE,
)
_THE_HTML = re.compile(r"<[^>]+>")


def _lay_truong(du_lieu: dict[str, str], *nhan: str) -> str:
    """Lấy giá trị theo nhãn, thử lần lượt các biến thể tên nhãn."""
    for n in nhan:
        gia_tri = du_lieu.get(n, "").strip()
        if gia_tri:
            return gia_tri
    return ""


def lay_lien_he_tu_bo(truong: list[dict]) -> None:
    """Bổ sung website/email/điện thoại chính thức, sửa TẠI CHỖ vào `truong`.

    `universities.website` là gốc để crawler dò trang điểm chuẩn, nên lấy được
    từ chính cổng Bộ là tốt nhất — không phải đoán domain hay tra Google.

    Một trường lỗi KHÔNG được làm dừng cả mẻ: 405 request, hỏng vài cái là
    chuyện thường, và website là thông tin bổ sung chứ không phải bắt buộc.
    """
    logger.info("Lấy thông tin liên hệ của %d trường từ cổng Bộ...", len(truong))
    so_co_web = so_loi = 0

    for i, t in enumerate(truong, 1):
        if not t.get("id_bo"):
            continue
        try:
            html = gui_form(
                URL_CHI_TIET,
                {"Id": t["id_bo"], "LOAI_HO_TRO": "1"},
                referer=URL_TRANG,
            )
        except Exception as exc:
            logger.warning("[%s] Không lấy được chi tiết: %s", t["ma"], exc)
            so_loi += 1
            continue

        truong_du_lieu = {
            _THE_HTML.sub("", nhan).strip().lower(): _THE_HTML.sub("", gia_tri).strip()
            for nhan, gia_tri in _NHAN_GIA_TRI.findall(html)
        }

        # Nhãn trong modal không cố định giữa các trường (có/không dấu, hoa
        # thường khác nhau), nên dò theo nhiều biến thể thay vì một khoá cứng.
        t["website"] = _lay_truong(truong_du_lieu, "website")
        t["email"] = _lay_truong(truong_du_lieu, "email")
        t["dien_thoai"] = _lay_truong(truong_du_lieu, "điện thoại", "đt", "sđt")
        t["dia_chi"] = _lay_truong(truong_du_lieu, "địa chỉ", "trụ sở")

        if t["website"]:
            so_co_web += 1
        if i % 50 == 0:
            logger.info("  ...%d/%d (%d có website)", i, len(truong), so_co_web)

    logger.info(
        "Liên hệ: %d/%d trường có website, %d lỗi",
        so_co_web, len(truong), so_loi,
    )


def lay_dia_diem_tu_wikipedia() -> dict[str, tuple[str, str]]:
    """Trả về ánh xạ {khoá đối chiếu: (địa điểm thô, tên viết đúng chuẩn)}.

    Lấy luôn cả tên gốc của Wikipedia vì nó đã viết hoa đúng quy tắc tiếng Việt
    ('Trường Đại học Bách khoa Hà Nội'). Cổng Bộ trả tên VIẾT HOA TOÀN BỘ, mà
    không thuật toán nào khôi phục đúng được cách viết hoa tên riêng tiếng Việt
    — 'BÁCH KHOA' phải thành 'Bách khoa' còn 'KHOA HỌC TỰ NHIÊN' thành 'Khoa học
    Tự nhiên'. Dùng tên người đã biên tập là chính xác hơn mọi heuristic.

    Khoá trùng (các trường thành viên cùng tên ở nhiều đại học vùng) bị LOẠI
    khỏi kết quả thay vì lấy cái đầu tiên — thà không có tỉnh và phải gán tay
    còn hơn gán nhầm 'Trường Đại học Khoa học' của Huế vào Thái Nguyên.
    """
    logger.info("Tải bảng trường từ Wikipedia...")
    goi = json.loads(tai_trang(URL_WIKI))
    cay = HTMLParser(goi["parse"]["text"])

    ket_qua: dict[str, tuple[str, str]] = {}
    trung: set[str] = set()
    so_bang = 0

    for bang in cay.css("table.wikitable"):
        luoi = _bang_thanh_luoi(bang)
        if len(luoi) < 2:
            continue

        tieu_de = [t.lower() for t in luoi[0]]
        i_ten = next((i for i, t in enumerate(tieu_de) if t in COT_TEN), None)
        i_dd = next((i for i, t in enumerate(tieu_de) if t in COT_DIA_DIEM), None)
        if i_ten is None or i_dd is None:
            continue

        so_bang += 1
        for hang in luoi[1:]:
            if max(i_ten, i_dd) >= len(hang):
                continue

            ten_wiki = bo_chu_thich(hang[i_ten])
            khoa = khoa_doi_chieu(hang[i_ten])
            dia_diem = lam_sach_dia_diem(hang[i_dd])
            if not khoa or not dia_diem:
                continue

            if khoa in ket_qua and ket_qua[khoa][0] != dia_diem:
                trung.add(khoa)
            ket_qua[khoa] = (dia_diem, ten_wiki)

    for khoa in trung:
        ket_qua.pop(khoa, None)

    logger.info(
        "Wikipedia: %d bảng có cột địa điểm, %d tên duy nhất (%d tên trùng đã loại)",
        so_bang, len(ket_qua), len(trung),
    )
    return ket_qua


_PHAN_HIEU_TAI = re.compile(r"\b(?:tại|ở)\s+([A-ZĐÀ-Ỹ][^,()]{2,30})", re.IGNORECASE)


def _suy_tinh_tu_ten(ten: str) -> tuple[str, str]:
    """Suy tỉnh từ tên trường. Trả về (tỉnh, cách suy). Rỗng nếu không suy được.

    Thứ tự ưu tiên phản ánh độ chắc chắn giảm dần — luôn dừng ở quy tắc chắc
    chắn nhất khớp được.
    """
    khoa = khoa_doi_chieu(ten)

    # 1. Trường thành viên / phân hiệu của đại học vùng.
    #    Xét trước "tại X" vì "Phân hiệu Đại học Huế tại Quảng Trị" phải ra
    #    Quảng Trị chứ không phải Huế → nên thực ra phải xét SAU. Xem dưới.
    tai = _PHAN_HIEU_TAI.search(ten)
    if tai:
        ung_vien = tai.group(1).strip().rstrip(".")
        for tinh in TEN_TINH_NHAN_DANG:
            if khoa_doi_chieu(tinh) == khoa_doi_chieu(ung_vien):
                return tinh, "phan-hieu-tai"

    # 2. Thành viên đại học vùng — chỉ khi tên KẾT THÚC bằng tên đại học vùng,
    #    tránh bắt nhầm trường chỉ nhắc tới tên thành phố ở giữa.
    for goc, tinh in DAI_HOC_VUNG.items():
        if khoa.endswith("dai hoc " + goc) or khoa.endswith(goc) and "dai hoc" in khoa:
            return tinh, "dai-hoc-vung"

    # 3. Tên trường chứa tên tỉnh. Duyệt tên dài trước để "Thừa Thiên Huế"
    #    không bị "Huế" cướp mất.
    for tinh in sorted(TEN_TINH_NHAN_DANG, key=len, reverse=True):
        if khoa_doi_chieu(tinh) in khoa:
            return tinh, "ten-truong"

    return "", ""


def gop_nguon(
    truong_bo: list[dict],
    dia_diem: dict[str, tuple[str, str]],
    tinh_gan_tay: dict[str, str] | None = None,
) -> tuple[list[dict], list[dict]]:
    """Ghép địa điểm vào danh sách trường của Bộ.

    Thứ tự ưu tiên, chắc chắn giảm dần:
      1. `tinh_gan_tay`  — người đã kiểm chứng, ghi đè tất cả
      2. Wikipedia       — dữ kiện đã qua biên tập
      3. Suy từ tên      — đại học vùng > phân hiệu "tại X" > tên chứa tên tỉnh

    Mỗi bản ghi mang `nguon_tinh` để người duyệt biết cái nào cần soi lại —
    'ten-truong' là nhóm đáng ngờ nhất.

    Returns:
        (khớp, chưa khớp) — bản ghi chưa khớp thiếu tỉnh nên không nạp được vào
        `universities` (cột NOT NULL + PROTECT), phải gán tay.
    """
    tinh_gan_tay = tinh_gan_tay or {}
    khop: list[dict] = []
    chua: list[dict] = []
    thong_ke: dict[str, int] = {}

    for t in truong_bo:
        khoa = khoa_doi_chieu(t["ten"])
        tu_wiki = dia_diem.get(khoa)

        # `ten` giữ nguyên văn của Bộ để truy vết; `ten_hien_thi` là thứ lên
        # website. Ưu tiên tên Wikipedia (người biên tập viết hoa đúng), chỉ khi
        # không có mới suy bằng thuật toán.
        ban_ghi = {
            **t,
            "khoa_doi_chieu": khoa,
            "ten_hien_thi": tu_wiki[1] if tu_wiki else ten_hien_thi(t["ten"]),
        }

        if t["ma"] in tinh_gan_tay:
            dd, nguon = tinh_gan_tay[t["ma"]], "gan-tay"
        elif tu_wiki:
            dd, nguon = tu_wiki[0], "wikipedia"
        else:
            dd, nguon = _suy_tinh_tu_ten(t["ten"])

        if dd:
            thong_ke[nguon] = thong_ke.get(nguon, 0) + 1
            khop.append({**ban_ghi, "dia_diem_tho": dd, "nguon_tinh": nguon})
        else:
            chua.append({**ban_ghi, "dia_diem_tho": "", "nguon_tinh": ""})

    logger.info(
        "Ghép nguồn: %d/%d trường có tỉnh (%.0f%%), %d cần gán tay",
        len(khop), len(truong_bo), len(khop) / max(len(truong_bo), 1) * 100, len(chua),
    )
    for nguon, so in sorted(thong_ke.items(), key=lambda x: -x[1]):
        logger.info("    %-16s %d", nguon, so)

    return khop, chua
