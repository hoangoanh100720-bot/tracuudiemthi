"""Cache-aside dùng Redis.

TẦNG CACHE TRONG HỆ THỐNG
    Trình duyệt → Cloudflare → Next.js ISR → **Redis (ở đây)** → PostgreSQL

Redis là tầng cuối trước database. Ngày công bố điểm, phần lớn request đã bị
Cloudflare và ISR chặn lại; tầng này lo phần còn lại — chủ yếu là các trang ít
phổ biến bị bỏ qua ở tầng trên nhưng vẫn được truy cập rải rác.

QUY TẮC ĐẶT TTL
TTL ở đây phải NGẮN HƠN HOẶC BẰNG `revalidate` của route tương ứng trong
frontend/src/lib/seo/routes.manifest.ts. Đặt dài hơn sẽ khiến trang hiển thị dữ
liệu cũ hơn cả chu kỳ làm mới của Next.js — người dùng thấy điểm chuẩn cũ trong
khi API đã có số mới.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

import redis.asyncio as aioredis

from api.core.config import settings

logger = logging.getLogger(__name__)

_redis: aioredis.Redis | None = None

T = TypeVar("T")


async def khoi_tao_redis() -> None:
    """Mở kết nối Redis. Gọi một lần lúc khởi động service."""
    global _redis
    _redis = aioredis.from_url(
        settings.redis_url,
        encoding="utf-8",
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
    )
    try:
        await _redis.ping()
        logger.info("Đã kết nối Redis")
    except Exception as exc:
        # Redis chết KHÔNG được làm sập API — chỉ mất tốc độ, không mất chức năng.
        # Đây là quyết định có chủ đích: thà chậm còn hơn không phục vụ được ai.
        logger.warning("Không kết nối được Redis (%s). API chạy không cache.", exc)
        _redis = None


async def dong_redis() -> None:
    if _redis is not None:
        await _redis.aclose()


async def lay_hoac_tinh(
    key: str,
    ham_tinh: Callable[[], Awaitable[T]],
    *,
    ttl: int | None = None,
) -> T:
    """Lấy từ cache, nếu chưa có thì tính rồi lưu lại.

    Args:
        key: Khoá cache. Quy ước đặt tên: "<loại>:<định danh>:<tham số>",
            ví dụ "diem-chuan:dai-hoc-bach-khoa-ha-noi:2026".
            Tiền tố nhất quán cho phép xoá theo nhóm bằng pattern.
        ham_tinh: Hàm async tính giá trị khi cache miss.
        ttl: Giây. Mặc định lấy API_CACHE_TTL trong .env.

    Returns:
        Giá trị từ cache hoặc vừa tính xong.
    """
    if _redis is None:
        return await ham_tinh()

    try:
        da_co = await _redis.get(key)
        if da_co is not None:
            return json.loads(da_co)
    except Exception as exc:
        # Lỗi đọc cache không bao giờ được làm hỏng request — bỏ qua và đọc DB.
        logger.warning("Lỗi đọc cache key=%s: %s", key, exc)

    gia_tri = await ham_tinh()

    try:
        await _redis.setex(
            key,
            ttl if ttl is not None else settings.api_cache_ttl,
            json.dumps(gia_tri, ensure_ascii=False, default=str),
        )
    except Exception as exc:
        logger.warning("Lỗi ghi cache key=%s: %s", key, exc)

    return gia_tri


async def xoa_theo_mau(pattern: str) -> int:
    """Xoá mọi khoá khớp mẫu. Dùng khi admin duyệt dữ liệu mới.

    Ví dụ: xoa_theo_mau("diem-chuan:dai-hoc-bach-khoa-ha-noi:*")

    Dùng SCAN thay vì KEYS — KEYS chặn toàn bộ Redis cho tới khi quét xong, và
    trên tập dữ liệu lớn điều đó đủ để làm treo cả hệ thống vài giây.
    """
    if _redis is None:
        return 0

    da_xoa = 0
    try:
        async for key in _redis.scan_iter(match=pattern, count=100):
            await _redis.delete(key)
            da_xoa += 1
    except Exception as exc:
        logger.warning("Lỗi xoá cache theo mẫu %s: %s", pattern, exc)

    logger.info("Đã xoá %d khoá cache khớp %s", da_xoa, pattern)
    return da_xoa
