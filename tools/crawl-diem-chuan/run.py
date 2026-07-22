"""Crawler điểm chuẩn đại học — project quan trọng nhất trong tools/.

MÙA CHẠY: 10–20/08 hằng năm, chạy mỗi giờ. Đây là cửa sổ vàng — các trường công
bố điểm chuẩn rải rác trong ngày và ai lên dữ liệu trước sẽ chiếm được traffic.

Cách chạy:
    python run.py --truong BKA --dry-run   # kiểm tra parser, KHÔNG ghi gì
    python run.py --truong BKA             # chạy thật → vào hàng đợi duyệt
    python run.py --all                    # toàn bộ trường trong targets.yaml
    python run.py --all --nam 2026         # ép năm cụ thể

⚠️ LUÔN chạy --dry-run trước với một trường mới, và đọc kỹ phần cảnh báo.
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

import yaml

from shared.http import tai_trang
from shared.ingest_client import IngestError, gui_du_lieu

from parsers import PARSERS, BanGhiDiemChuan

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-7s %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("crawl-diem-chuan")

THU_MUC = Path(__file__).parent
FILE_TARGETS = THU_MUC / "config" / "targets.yaml"


def nap_targets() -> list[dict]:
    if not FILE_TARGETS.exists():
        logger.error("Không tìm thấy %s", FILE_TARGETS)
        sys.exit(1)
    with FILE_TARGETS.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or []


def canh_bao_target_cu(target: dict) -> None:
    """Nhắc khi cấu hình một trường đã lâu không được kiểm.

    Website các trường đổi layout không báo trước. Trường quá 6 tháng chưa xác
    nhận nên soi lại TRƯỚC mùa cao điểm, chứ không phải phát hiện lúc đang chạy
    đua ngày 10/08.
    """
    ngay = target.get("kiem_tra_lan_cuoi")
    if not ngay:
        return
    try:
        d = ngay if isinstance(ngay, datetime) else datetime.fromisoformat(str(ngay))
        so_ngay = (datetime.now() - d.replace(tzinfo=None)).days
        if so_ngay > 180:
            logger.warning(
                "[%s] Cấu hình đã %d ngày chưa kiểm lại — layout có thể đã đổi",
                target["ma_truong"], so_ngay,
            )
    except (ValueError, TypeError):
        pass


def xu_ly_mot_truong(target: dict, nam: int) -> list[BanGhiDiemChuan]:
    """Crawl và bóc tách điểm chuẩn của một trường.

    Returns:
        Danh sách bản ghi. Rỗng nếu thất bại — một trường hỏng KHÔNG được làm
        dừng cả mẻ, nhất là trong ngày cao điểm khi 450 trường cùng cần chạy.
    """
    ma = target["ma_truong"]
    canh_bao_target_cu(target)

    parser = PARSERS.get(target["parser"])
    if parser is None:
        logger.error(
            "[%s] Parser %r chưa tồn tại. Các parser có sẵn: %s",
            ma, target["parser"], ", ".join(PARSERS),
        )
        return []

    try:
        logger.info("[%s] Tải %s", ma, target["url"])
        html = tai_trang(target["url"], encoding=target.get("encoding"))
    except Exception as exc:
        logger.error("[%s] Không tải được trang: %s", ma, exc)
        return []

    try:
        ds = parser(html, target=target, nam=nam)
    except Exception:
        logger.exception("[%s] Parser lỗi — kiểm tra lại ánh xạ cột trong targets.yaml", ma)
        return []

    if not ds:
        logger.warning(
            "[%s] Không bóc được bản ghi nào. Trường chưa công bố, "
            "hoặc layout đã đổi và selector không còn khớp.",
            ma,
        )
        return []

    # Thống kê cảnh báo. Tỉ lệ cao bất thường gần như luôn là ánh xạ cột sai —
    # tốt hơn là dừng lại sửa cấu hình còn hơn đẩy cả nghìn dòng rác vào hàng đợi.
    so_co_cb = sum(1 for b in ds if b.canh_bao)
    if so_co_cb:
        ty_le = so_co_cb / len(ds) * 100
        muc = logger.error if ty_le > 30 else logger.warning
        muc(
            "[%s] %d/%d bản ghi có cảnh báo (%.0f%%)%s",
            ma, so_co_cb, len(ds), ty_le,
            " — NGHI NGỜ SAI ÁNH XẠ CỘT, kiểm tra targets.yaml" if ty_le > 30 else "",
        )

    return ds


def main() -> int:
    parser = argparse.ArgumentParser(description="Crawl điểm chuẩn đại học")
    nhom = parser.add_mutually_exclusive_group(required=True)
    nhom.add_argument("--truong", help="Mã trường, ví dụ BKA")
    nhom.add_argument("--all", action="store_true", help="Toàn bộ trường trong targets.yaml")
    parser.add_argument(
        "--nam",
        type=int,
        default=datetime.now().year,
        help="Năm tuyển sinh (mặc định: năm hiện tại)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ kiểm tra và in cảnh báo, KHÔNG ghi vào hàng đợi duyệt",
    )
    args = parser.parse_args()

    targets = nap_targets()
    if args.truong:
        targets = [t for t in targets if t["ma_truong"] == args.truong]
        if not targets:
            logger.error("Không có trường %s trong targets.yaml", args.truong)
            return 1

    logger.info(
        "Bắt đầu: %d trường, năm %d%s",
        len(targets), args.nam, " [DRY-RUN]" if args.dry_run else "",
    )

    tat_ca: list[dict] = []
    so_thanh_cong = so_that_bai = 0

    for t in targets:
        ds = xu_ly_mot_truong(t, args.nam)
        if ds:
            so_thanh_cong += 1
            # Chuyển dataclass thành dict, bỏ trường canh_bao vì Ingest API tự
            # kiểm tra lại phía server — không tin cảnh báo do client gửi lên.
            tat_ca.extend(
                {k: v for k, v in b.__dict__.items() if k != "canh_bao"} for b in ds
            )
        else:
            so_that_bai += 1

    logger.info(
        "Crawl xong: %d trường thành công, %d thất bại, %d bản ghi",
        so_thanh_cong, so_that_bai, len(tat_ca),
    )

    if not tat_ca:
        logger.warning("Không có bản ghi nào để gửi")
        return 1

    try:
        gui_du_lieu(
            "diem-chuan",
            tat_ca,
            source=f"crawl-diem-chuan/{args.truong or 'all'}",
            dry_run=args.dry_run,
        )
    except IngestError as exc:
        logger.error("Gửi dữ liệu thất bại: %s", exc)
        return 1

    if args.dry_run:
        logger.info("DRY-RUN xong — không có gì được ghi. Đọc kỹ cảnh báo ở trên.")
    else:
        logger.info(
            "Xong. Dữ liệu đang CHỜ DUYỆT tại http://localhost:8000/admin/ingest/ingestjob/ "
            "— chưa hiển thị trên website cho tới khi được duyệt."
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
