"""Client đẩy dữ liệu từ crawler về Ingest API của Django.

⚠️ RÀNG BUỘC KIẾN TRÚC QUAN TRỌNG
Crawler KHÔNG được kết nối trực tiếp vào PostgreSQL. Mọi dữ liệu phải đi qua
Ingest API để vào hàng đợi chờ người duyệt.

Lý do: chỉ cần MỘT trường đổi layout là parser bóc sai, và nếu ghi thẳng DB thì
dữ liệu sai sẽ lên production ngay lập tức. Với loại site này, uy tín dữ liệu
chính là thứ giữ chân người dùng — mất một lần là mất lâu dài.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import asdict, dataclass, is_dataclass
from typing import Any

import httpx

from .config import settings

logger = logging.getLogger(__name__)


class IngestError(RuntimeError):
    """Ingest API từ chối lô dữ liệu."""


@dataclass
class KetQuaIngest:
    """Kết quả xử lý một lô."""

    job_id: str
    so_ban_ghi_nhan: int
    so_ban_ghi_moi: int
    so_ban_ghi_thay_doi: int
    so_canh_bao: int
    canh_bao: list[str]

    def tom_tat(self) -> str:
        return (
            f"job={self.job_id} · nhận {self.so_ban_ghi_nhan} "
            f"(mới {self.so_ban_ghi_moi}, đổi {self.so_ban_ghi_thay_doi}) "
            f"· {self.so_canh_bao} cảnh báo"
        )


def _chuyen_thanh_dict(item: Any) -> dict:
    """Chấp nhận cả dataclass lẫn dict để spider viết cho gọn."""
    if is_dataclass(item) and not isinstance(item, type):
        return asdict(item)
    if isinstance(item, dict):
        return item
    raise TypeError(f"Bản ghi phải là dict hoặc dataclass, nhận được {type(item)}")


def gui_du_lieu(
    data_type: str,
    records: Iterable[Any],
    *,
    source: str,
    dry_run: bool = False,
    batch_size: int = 500,
    timeout: float = 60.0,
) -> list[KetQuaIngest]:
    """Gửi dữ liệu đã crawl về Ingest API.

    Args:
        data_type: Loại dữ liệu, khớp với route của Ingest API.
            Ví dụ: 'diem-chuan', 'de-an', 'truong', 'nganh'.
        records: Danh sách bản ghi (dict hoặc dataclass).
        source: Nhãn nhận diện crawler, ví dụ 'crawl-diem-chuan/hust'.
            Hiện trong Django Admin để người duyệt biết dữ liệu từ đâu tới.
        dry_run: True thì API chỉ validate và trả cảnh báo, KHÔNG ghi gì.
            Luôn chạy dry-run trước khi chạy thật với một trường mới.
        batch_size: Số bản ghi mỗi lô. Chia nhỏ để tránh request quá lớn và để
            lỗi ở một lô không làm hỏng toàn bộ mẻ.

    Returns:
        Kết quả của từng lô.

    Raises:
        IngestError: khi API từ chối dữ liệu.
    """
    ds = [_chuyen_thanh_dict(r) for r in records]
    if not ds:
        logger.warning("[%s] Không có bản ghi nào để gửi", source)
        return []

    url = settings.crawler_ingest_url.rstrip("/") + f"/{data_type}/"
    headers = {
        "Authorization": f"Bearer {settings.crawler_ingest_token}",
        "Content-Type": "application/json",
    }

    ket_qua: list[KetQuaIngest] = []

    for i in range(0, len(ds), batch_size):
        lo = ds[i : i + batch_size]
        payload = {"source": source, "dry_run": dry_run, "records": lo}

        try:
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(url, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise IngestError(f"Không kết nối được Ingest API tại {url}: {exc}") from exc

        if resp.status_code == 401:
            raise IngestError(
                "Ingest API từ chối xác thực. Kiểm tra CRAWLER_INGEST_TOKEN "
                "trong .env có khớp với giá trị Django đang dùng không."
            )
        if resp.status_code >= 400:
            raise IngestError(f"Ingest API trả HTTP {resp.status_code}: {resp.text[:500]}")

        data = resp.json()
        kq = KetQuaIngest(
            job_id=data.get("job_id", ""),
            so_ban_ghi_nhan=data.get("received", 0),
            so_ban_ghi_moi=data.get("created", 0),
            so_ban_ghi_thay_doi=data.get("changed", 0),
            so_canh_bao=len(data.get("warnings", [])),
            canh_bao=data.get("warnings", []),
        )
        ket_qua.append(kq)

        nhan = "[DRY-RUN] " if dry_run else ""
        logger.info("%s[%s] lô %d: %s", nhan, source, i // batch_size + 1, kq.tom_tat())

        # Cảnh báo thường là dấu hiệu parser bóc nhầm cột — in ra ngay để người
        # chạy crawler thấy, đừng chờ tới lúc vào Django Admin mới phát hiện.
        for cb in kq.canh_bao[:10]:
            logger.warning("  ⚠️  %s", cb)

    return ket_qua
