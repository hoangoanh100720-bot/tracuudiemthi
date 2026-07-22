"""Crawler đề án tuyển sinh — tải PDF từ website trường và bóc tách bằng Gemini.

MÙA CHẠY: tháng 3–4 hằng năm, khi các trường công bố đề án cho năm tuyển sinh mới.

Cách chạy:
    python run.py --truong BKA --dry-run     # thử một trường, không ghi gì
    python run.py --truong BKA               # chạy thật
    python run.py --all                      # toàn bộ trường trong targets.yaml
    python run.py --all --tu-file ./pdfs     # dùng PDF đã tải sẵn, không crawl

⚠️ LUÔN chạy --dry-run trước với một trường mới. OCR không bao giờ chính xác
100%, và dữ liệu học phí sai sẽ khiến người dùng ra quyết định sai.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import yaml

from shared.gemini_pool import GeminiPool, GeminiPoolExhausted, GeminiRequestFailed
from shared.http import tai_file
from shared.ingest_client import IngestError, gui_du_lieu

from ocr import boc_tach_de_an

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-7s %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("crawl-de-an")

THU_MUC = Path(__file__).parent
FILE_TARGETS = THU_MUC / "config" / "targets.yaml"


def nap_targets() -> list[dict]:
    """Đọc danh sách trường cần crawl."""
    if not FILE_TARGETS.exists():
        logger.error("Không tìm thấy %s", FILE_TARGETS)
        sys.exit(1)
    with FILE_TARGETS.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or []


def xu_ly_mot_truong(target: dict, pool: GeminiPool, dry_run: bool) -> list[dict]:
    """Tải và bóc tách đề án của một trường.

    Returns:
        Danh sách bản ghi sẵn sàng gửi về Ingest API. Rỗng nếu thất bại —
        một trường hỏng KHÔNG được làm dừng cả mẻ.
    """
    ma = target["ma_truong"]
    url = target["url_de_an"]

    try:
        logger.info("[%s] Tải %s", ma, url)
        pdf = tai_file(url)
    except Exception as exc:
        logger.error("[%s] Không tải được PDF: %s", ma, exc)
        return []

    try:
        kq = boc_tach_de_an(pdf, pool=pool, ten_file=f"{ma}.pdf")
    except GeminiPoolExhausted:
        # Hết key là lỗi TOÀN CỤC, không phải lỗi của riêng trường này —
        # ném lên để dừng cả mẻ, chạy tiếp cũng chỉ hỏng thêm.
        raise
    except GeminiRequestFailed as exc:
        logger.error("[%s] Bóc tách thất bại: %s", ma, exc)
        return []

    if kq.dang_ngo:
        logger.warning(
            "[%s] Kết quả đáng ngờ (%d cảnh báo, %d ngành) — cần rà kỹ khi duyệt",
            ma, len(kq.canh_bao), len(kq.cac_nganh),
        )

    return [
        {
            "ma_truong": ma,
            "nam": kq.nam_tuyen_sinh,
            "tong_chi_tieu": kq.tong_chi_tieu,
            "hoc_phi_thap_nhat": kq.hoc_phi_thap_nhat,
            "hoc_phi_cao_nhat": kq.hoc_phi_cao_nhat,
            "cac_nganh": kq.cac_nganh,
            "nguon_url": url,
            # Chuyển kèm cảnh báo của OCR để người duyệt thấy ngay trong
            # Django Admin, không phải tự đoán chỗ nào đáng ngờ.
            "canh_bao_ocr": kq.canh_bao,
        }
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Crawl đề án tuyển sinh")
    nhom = parser.add_mutually_exclusive_group(required=True)
    nhom.add_argument("--truong", help="Mã trường, ví dụ BKA")
    nhom.add_argument("--all", action="store_true", help="Toàn bộ trường trong targets.yaml")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ kiểm tra, không ghi gì vào hàng đợi duyệt",
    )
    args = parser.parse_args()

    targets = nap_targets()
    if args.truong:
        targets = [t for t in targets if t["ma_truong"] == args.truong]
        if not targets:
            logger.error("Không có trường %s trong targets.yaml", args.truong)
            return 1

    # Tạo pool MỘT LẦN cho cả mẻ. Tạo mới mỗi file sẽ mất trạng thái cooldown
    # của từng key và việc xoay vòng trở nên vô nghĩa.
    try:
        pool = GeminiPool.from_env()
    except GeminiPoolExhausted as exc:
        logger.error("%s", exc)
        return 1

    tat_ca: list[dict] = []
    so_loi = 0

    for t in targets:
        try:
            tat_ca.extend(xu_ly_mot_truong(t, pool, args.dry_run))
        except GeminiPoolExhausted as exc:
            logger.error("Dừng mẻ: %s", exc)
            break
        except Exception:
            logger.exception("[%s] Lỗi không lường trước", t.get("ma_truong"))
            so_loi += 1

    # Thống kê pool — cho biết có cần thêm key hay không.
    tk = pool.thong_ke()
    logger.info(
        "Gemini pool: %d key (khả dụng %d, cooldown %d, bị loại %d)",
        tk["tong_key"], tk["kha_dung"], tk["dang_cooldown"], tk["bi_loai"],
    )
    if tk["dang_cooldown"] > 0:
        logger.warning(
            "Có key dính giới hạn quota — cân nhắc thêm key vào GEMINI_API_KEYS "
            "để mẻ sau chạy nhanh hơn"
        )

    if not tat_ca:
        logger.warning("Không có bản ghi nào để gửi")
        return 1 if so_loi else 0

    try:
        gui_du_lieu(
            "de-an",
            tat_ca,
            source="crawl-de-an",
            dry_run=args.dry_run,
        )
    except IngestError as exc:
        logger.error("Gửi dữ liệu thất bại: %s", exc)
        return 1

    if not args.dry_run:
        logger.info(
            "Xong. Dữ liệu đang CHỜ DUYỆT — vào /admin để rà và duyệt "
            "trước khi lên website."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
