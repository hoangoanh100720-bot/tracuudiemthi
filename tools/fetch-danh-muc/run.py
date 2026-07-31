"""Lấy danh mục nền từ nguồn chính thức và ghi ra file JSON cho Django nạp.

    python run.py --truong          # 405 cơ sở đào tạo (cổng Bộ + tỉnh từ Wikipedia)
    python run.py --nganh           # ~480 ngành cấp IV (Thông tư 09/2022)
    python run.py --to-hop          # tổ hợp môn xét tuyển
    python run.py --all             # cả ba

VÌ SAO GHI RA FILE THAY VÌ GỬI QUA INGEST API
Hàng đợi ingest tồn tại để canh crawler bóc sai bảng của một trường cụ thể — nó
so diff từng bản ghi với dữ liệu production. Danh mục nền thì khác hẳn: thay đổi
một hai lần mỗi năm, và cái cần soi là TOÀN BỘ danh sách chứ không phải từng
dòng. File JSON nằm trong git cho đúng thứ đó: mỗi lần chạy lại, `git diff` chỉ
ra chính xác trường nào được thêm, ngành nào đổi tên. Đó chính là bước kiểm
duyệt cho dữ liệu tham chiếu.

Crawler vẫn KHÔNG chạm vào PostgreSQL. Chỉ lệnh Django đọc file này mới ghi DB.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import date
from pathlib import Path

# tools/shared cài đặt dưới tên package `shared`, trùng tên với backend/shared.
# Trong venv có cả hai, backend thắng và mọi import `shared.http` sẽ hỏng. Đặt
# thư mục tools/ lên đầu sys.path để chắc chắn lấy đúng thư viện của crawler.
THU_MUC_TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(THU_MUC_TOOLS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from nguon_nganh import lay_nganh  # noqa: E402
from nguon_to_hop import lay_to_hop, ma_mon_da_dung  # noqa: E402
from nguon_truong import (  # noqa: E402
    gop_nguon,
    lay_dia_diem_tu_wikipedia,
    lay_lien_he_tu_bo,
    lay_truong_tu_bo,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-7s %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("fetch-danh-muc")

# Django đọc từ đây. Nằm trong app catalog vì đây là dữ liệu của app đó, và để
# lệnh seed không phải biết gì về cấu trúc thư mục tools/.
THU_MUC_DATA = THU_MUC_TOOLS.parent / "backend" / "admin" / "apps" / "catalog" / "data"


def ghi_json(ten_file: str, du_lieu, *, mo_ta: str) -> None:
    """Ghi file JSON có metadata truy vết nguồn.

    `_meta` là bắt buộc: sáu tháng nữa nhìn lại phải biết ngay file này lấy từ
    đâu và lúc nào, nếu không sẽ không ai dám cập nhật nó.
    """
    THU_MUC_DATA.mkdir(parents=True, exist_ok=True)
    duong_dan = THU_MUC_DATA / ten_file

    goi = {
        "_meta": {
            "mo_ta": mo_ta,
            "sinh_ngay": date.today().isoformat(),
            "sinh_boi": "tools/fetch-danh-muc/run.py",
            "so_ban_ghi": len(du_lieu),
        },
        "data": du_lieu,
    }

    # sort_keys + indent để diff giữa hai lần chạy chỉ hiện thay đổi thật, không
    # hiện xáo trộn thứ tự.
    duong_dan.write_text(
        json.dumps(goi, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    logger.info("→ %s (%d bản ghi)", duong_dan.relative_to(THU_MUC_TOOLS.parent), len(du_lieu))


# Duyệt cổng Bộ mất vài phút ở 2 req/s. Cache lại để lần chạy sau — thường chỉ
# để chỉnh logic ghép tỉnh — không phải gõ cửa cổng Bộ thêm lần nữa.
THU_MUC_CACHE = Path(__file__).resolve().parent / ".cache"


def _nap_cache(ten: str) -> list[dict] | None:
    duong_dan = THU_MUC_CACHE / ten
    if not duong_dan.exists():
        return None
    logger.info("Dùng lại cache %s (xoá file này để lấy mới)", duong_dan.name)
    return json.loads(duong_dan.read_text(encoding="utf-8"))


def _luu_cache(ten: str, du_lieu: list[dict]) -> None:
    THU_MUC_CACHE.mkdir(exist_ok=True)
    (THU_MUC_CACHE / ten).write_text(
        json.dumps(du_lieu, ensure_ascii=False), encoding="utf-8"
    )


def _doc_tinh_gan_tay() -> dict[str, str]:
    """Đọc tỉnh do người gán tay cho các trường tự động không xác định được.

    File này KHÔNG do script sinh ra — người viết, script chỉ đọc. Vì vậy nó
    không bao giờ bị ghi đè khi chạy lại, và công gán tay không mất đi.
    """
    duong_dan = THU_MUC_DATA / "truong_tinh_gan_tay.json"
    if not duong_dan.exists():
        return {}

    bang = json.loads(duong_dan.read_text(encoding="utf-8")).get("data", {})
    logger.info("Đọc %d tỉnh gán tay từ %s", len(bang), duong_dan.name)
    return bang


def chay_truong(dung_cache: bool = False) -> None:
    logger.info("=== TRƯỜNG / CƠ SỞ ĐÀO TẠO ===")

    truong = _nap_cache("truong_bo.json") if dung_cache else None
    if truong is None:
        truong = lay_truong_tu_bo()
        if not truong:
            logger.error("Không lấy được trường nào — cổng Bộ đã đổi cấu trúc?")
            return
        lay_lien_he_tu_bo(truong)
        _luu_cache("truong_bo.json", truong)

    dia_diem = lay_dia_diem_tu_wikipedia()
    khop, chua_khop = gop_nguon(truong, dia_diem, _doc_tinh_gan_tay())

    ghi_json(
        "truong.json",
        khop,
        mo_ta=(
            "Cơ sở đào tạo. Mã + tên: cổng tuyển sinh Bộ GD&ĐT "
            "(tuyensinh.moet.gov.vn/ts/thong-tin). Địa điểm: Wikipedia tiếng Việt."
        ),
    )
    ghi_json(
        "truong_chua_khop.json",
        chua_khop,
        mo_ta=(
            "Trường có trên cổng Bộ nhưng chưa xác định được tỉnh. "
            "Điền 'dia_diem_tho' rồi chuyển sang truong.json — KHÔNG đoán tỉnh."
        ),
    )


def chay_nganh() -> None:
    logger.info("=== NGÀNH ĐÀO TẠO ===")
    nganh, linh_vuc = lay_nganh()
    ghi_json(
        "nganh.json",
        nganh,
        mo_ta="Danh mục thống kê ngành đào tạo cấp IV — Thông tư 09/2022/TT-BGDĐT",
    )
    ghi_json(
        "linh_vuc_nganh.json",
        linh_vuc,
        mo_ta="Lĩnh vực đào tạo cấp II, suy ra từ chữ số thứ 2–3 của mã ngành",
    )


def chay_to_hop() -> None:
    logger.info("=== TỔ HỢP MÔN ===")
    to_hop, bi_loai = lay_to_hop()
    ghi_json(
        "to_hop.json",
        to_hop,
        mo_ta=(
            "Tổ hợp môn xét tuyển. Danh sách đối chiếu độ phủ — định nghĩa chính "
            "thức của từng tổ hợp lấy lại từ đề án tuyển sinh của trường."
        ),
    )
    if bi_loai:
        ghi_json(
            "to_hop_bi_loai.json",
            bi_loai,
            mo_ta="Tổ hợp không bóc được tự động, cần đối chiếu đề án trường rồi thêm tay",
        )

    logger.info("Mã môn đã dùng (%d): %s", len(ma_mon_da_dung(to_hop)),
                ", ".join(sorted(ma_mon_da_dung(to_hop))))


def main() -> int:
    bo_phan_tich = argparse.ArgumentParser(
        description="Lấy danh mục nền từ nguồn chính thức",
    )
    bo_phan_tich.add_argument("--truong", action="store_true", help="Cơ sở đào tạo")
    bo_phan_tich.add_argument("--nganh", action="store_true", help="Ngành đào tạo cấp IV")
    bo_phan_tich.add_argument("--to-hop", action="store_true", help="Tổ hợp môn xét tuyển")
    bo_phan_tich.add_argument("--all", action="store_true", help="Cả ba")
    bo_phan_tich.add_argument(
        "--dung-cache",
        action="store_true",
        help="Dùng lại danh sách trường đã tải trong .cache/ thay vì gọi lại cổng Bộ",
    )
    args = bo_phan_tich.parse_args()

    if not (args.truong or args.nganh or args.to_hop or args.all):
        bo_phan_tich.print_help()
        return 1

    viec = []
    if args.all or args.nganh:
        viec.append(chay_nganh)
    if args.all or args.to_hop:
        viec.append(chay_to_hop)
    # Trường chạy cuối: lâu nhất (~450 request vào cổng Bộ ở 2 req/s).
    if args.all or args.truong:
        viec.append(lambda: chay_truong(dung_cache=args.dung_cache))

    for ham in viec:
        ten = getattr(ham, "__name__", "chay_truong")
        try:
            ham()
        except Exception:
            logger.exception("%s thất bại — các nguồn khác vẫn chạy tiếp", ten)

    logger.info(
        "Xong. Xem `git diff backend/admin/apps/catalog/data/` để soi thay đổi, "
        "rồi nạp vào DB bằng: python admin/manage.py seed_danh_muc_thuc"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
