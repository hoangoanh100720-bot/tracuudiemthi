"""Bóc tách đề án tuyển sinh dạng PDF bằng Gemini.

VÌ SAO CẦN GEMINI THAY VÌ THƯ VIỆN PDF THÔNG THƯỜNG
Đề án tuyển sinh của các trường có ba dạng, và chỉ dạng đầu là thư viện PDF
thông thường xử lý được:

  1. PDF có lớp text  → pdfplumber đọc được, nhưng bảng biểu thường vỡ cấu trúc
  2. PDF scan ảnh     → không có text nào để đọc, bắt buộc phải OCR
  3. PDF bảng phức tạp→ ô gộp nhiều dòng, tiêu đề nhiều tầng, chú thích chen giữa

Gemini xử lý được cả ba và hiểu được ngữ cảnh tiếng Việt ("chỉ tiêu", "tổ hợp
xét tuyển"), nên trích xuất chính xác hơn nhiều so với OCR thuần rồi tự parse.

XOAY VÒNG KEY
Một đợt crawl phải xử lý hàng trăm file, mỗi file vài chục trang — dùng một key
sẽ đụng trần quota giữa chừng. GeminiPool tự xoay vòng qua nhiều key, xem
tools/shared/gemini_pool.py.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass

from shared.gemini_pool import GeminiPool, GeminiRequestFailed

logger = logging.getLogger(__name__)


# Nhiệt độ 0 và yêu cầu trả JSON thuần — đây là việc TRÍCH XUẤT, không phải
# sáng tác. Model tuyệt đối không được suy diễn thêm con số không có trong file.
PROMPT = """Bạn đang đọc một bản đề án tuyển sinh đại học của Việt Nam.

Trích xuất thông tin sau và trả về JSON THUẦN, không kèm giải thích, không bọc
trong khối mã markdown:

{
  "nam_tuyen_sinh": <số nguyên, ví dụ 2026>,
  "tong_chi_tieu": <số nguyên hoặc null>,
  "hoc_phi_thap_nhat": <số nguyên, ĐỒNG/NĂM HỌC, hoặc null>,
  "hoc_phi_cao_nhat": <số nguyên, ĐỒNG/NĂM HỌC, hoặc null>,
  "cac_nganh": [
    {
      "ma_nganh": "<mã ngành 7 chữ số, dạng chuỗi>",
      "ten_nganh": "<tên ngành>",
      "chi_tieu": <số nguyên hoặc null>,
      "to_hop": ["A00", "A01"],
      "he_dao_tao": "<Đại trà | Chất lượng cao | ... , rỗng nếu không ghi>"
    }
  ]
}

QUY TẮC BẮT BUỘC:
1. Chỉ lấy thông tin CÓ THẬT trong tài liệu. Không suy đoán, không điền số
   phỏng chừng. Không tìm thấy thì để null.
2. Học phí phải quy về ĐỒNG MỘT NĂM HỌC. Tài liệu có thể ghi theo tháng, theo
   kỳ hoặc theo tín chỉ — hãy quy đổi và nếu không đủ dữ kiện để quy đổi chắc
   chắn thì để null.
3. Mã ngành giữ nguyên dạng chuỗi, kể cả khi bắt đầu bằng số 0.
4. Mã tổ hợp viết hoa (A00, D01...).
5. Nếu tài liệu không phải đề án tuyển sinh, trả về: {"loi": "khong_phai_de_an"}
"""


@dataclass
class KetQuaOCR:
    """Kết quả bóc tách một file đề án."""

    nam_tuyen_sinh: int | None
    tong_chi_tieu: int | None
    hoc_phi_thap_nhat: int | None
    hoc_phi_cao_nhat: int | None
    cac_nganh: list[dict]
    canh_bao: list[str]

    @property
    def dang_ngo(self) -> bool:
        """True khi kết quả có dấu hiệu bất thường, cần người rà kỹ hơn."""
        return bool(self.canh_bao) or not self.cac_nganh


def _boc_json(text: str) -> dict:
    """Lấy JSON từ phản hồi của model.

    Dù prompt đã yêu cầu JSON thuần, model vẫn thỉnh thoảng bọc trong ```json.
    Xử lý cả hai trường hợp thay vì để hỏng cả mẻ vì mấy ký tự thừa.
    """
    text = text.strip()

    khoi_ma = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if khoi_ma:
        text = khoi_ma.group(1)

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise GeminiRequestFailed(
            f"Model không trả về JSON hợp lệ: {text[:300]}"
        ) from exc


def _kiem_tra(data: dict) -> list[str]:
    """Phát hiện dấu hiệu bất thường trong kết quả bóc tách.

    OCR không bao giờ chính xác 100%. Mục tiêu là hướng sự chú ý của người rà
    soát vào đúng chỗ đáng ngờ, chứ không phải tự động chấp nhận hay từ chối.
    """
    canh_bao: list[str] = []

    nam = data.get("nam_tuyen_sinh")
    if nam is not None and not (2015 <= nam <= 2030):
        canh_bao.append(f"Năm tuyển sinh bất thường: {nam}")

    # Học phí đại học Việt Nam thực tế nằm trong khoảng ~10 triệu đến ~800 triệu
    # một năm. Ngoài khoảng này gần như chắc chắn là nhầm đơn vị (lấy số theo
    # tháng hoặc theo tín chỉ mà tưởng là theo năm).
    for khoa in ("hoc_phi_thap_nhat", "hoc_phi_cao_nhat"):
        hp = data.get(khoa)
        if hp is not None and not (5_000_000 <= hp <= 1_000_000_000):
            canh_bao.append(
                f"{khoa} = {hp:,} đ/năm — ngoài khoảng hợp lý, "
                "có thể nhầm đơn vị (tháng/kỳ/tín chỉ)"
            )

    nganh = data.get("cac_nganh") or []
    if not nganh:
        canh_bao.append("Không bóc được ngành nào — kiểm tra lại file nguồn")

    for n in nganh:
        ma = str(n.get("ma_nganh", ""))
        # Mã ngành cấp IV của Bộ GD&ĐT luôn có 7 chữ số
        if ma and not re.fullmatch(r"\d{7}", ma):
            canh_bao.append(f"Mã ngành không đúng 7 chữ số: {ma!r} ({n.get('ten_nganh')})")

    return canh_bao


def boc_tach_de_an(pdf_bytes: bytes, *, pool: GeminiPool, ten_file: str = "") -> KetQuaOCR:
    """Bóc tách một file đề án tuyển sinh.

    Args:
        pdf_bytes: Nội dung file PDF.
        pool: Pool key Gemini. Tạo một lần cho cả mẻ rồi truyền vào —
            tạo mới mỗi file sẽ mất trạng thái cooldown và làm hỏng việc xoay vòng.
        ten_file: Tên file, chỉ dùng để ghi log.

    Returns:
        Kết quả bóc tách kèm danh sách cảnh báo.

    Raises:
        GeminiRequestFailed: model không trả được kết quả dùng được.
        GeminiPoolExhausted: hết key khả dụng.
    """
    logger.info("Bóc tách %s (%.1f MB)", ten_file or "PDF", len(pdf_bytes) / 1_048_576)

    text = pool.generate(PROMPT, pdf_bytes=pdf_bytes)
    data = _boc_json(text)

    if data.get("loi") == "khong_phai_de_an":
        raise GeminiRequestFailed(f"{ten_file}: file không phải đề án tuyển sinh")

    canh_bao = _kiem_tra(data)
    if canh_bao:
        logger.warning("%s: %d cảnh báo", ten_file, len(canh_bao))
        for cb in canh_bao[:5]:
            logger.warning("  ⚠️  %s", cb)

    return KetQuaOCR(
        nam_tuyen_sinh=data.get("nam_tuyen_sinh"),
        tong_chi_tieu=data.get("tong_chi_tieu"),
        hoc_phi_thap_nhat=data.get("hoc_phi_thap_nhat"),
        hoc_phi_cao_nhat=data.get("hoc_phi_cao_nhat"),
        cac_nganh=data.get("cac_nganh") or [],
        canh_bao=canh_bao,
    )
