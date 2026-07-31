"""Route Params API — cấp tham số để sinh URL.

VAI TRÒ
Hệ thống có ~500.000 URL nhưng chỉ khai báo ~29 pattern trong
frontend/src/lib/seo/routes.manifest.ts. Endpoint này biến mỗi pattern thành
danh sách tham số thật lấy từ database.

BA NƠI GỌI ENDPOINT NÀY
    1. generateStaticParams() — quyết định trang nào pre-render
    2. Sinh sitemap (Celery)  — quyết định URL nào vào sitemap
    3. Công cụ quản trị SEO   — thống kê số trang mỗi loại

Xem tracuudiemthi_kientruc.md mục 8.4.

THÊM ROUTE MỚI
Thêm một hàm vào _BANG_QUERY bên dưới. Không phải sửa code generator, không
phải sửa sitemap job.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.core.db import get_db
from api.core.deps import xac_thuc_noi_bo
from api.models.admissions import BenchmarkScore
from api.models.catalog import (
    Major,
    Province,
    SubjectCombo,
    University,
    UniversityMajor,
)

router = APIRouter(dependencies=[Depends(xac_thuc_noi_bo)])


# =============================================================================
# Con trỏ phân trang
# =============================================================================
# Dùng cursor thay vì OFFSET vì tập dữ liệu lớn: OFFSET 400000 buộc Postgres đếm
# và bỏ qua 400.000 dòng ở MỖI request, càng về sau càng chậm. Cursor luôn có
# chi phí như nhau bất kể ở trang thứ mấy.


def _ma_hoa_cursor(last_id: int) -> str:
    return base64.urlsafe_b64encode(json.dumps({"id": last_id}).encode()).decode()


def _giai_ma_cursor(cursor: str | None) -> int:
    if not cursor:
        return 0
    try:
        return json.loads(base64.urlsafe_b64decode(cursor.encode()).decode())["id"]
    except Exception as exc:
        raise HTTPException(400, "Cursor không hợp lệ") from exc


# =============================================================================
# Query builder cho từng route
# =============================================================================
# Mỗi hàm trả về (danh sách item, id cuối cùng).
# Mỗi item gồm:
#   params  — điền vào pattern của route
#   lastmod — ⭐ LẤY TỪ updated_at TRONG DB, không bao giờ dùng now().
#             Google phát hiện lastmod giả và giảm độ tin cậy của cả sitemap.
#   rows    — số dòng dữ liệu thật của trang, để so với minRows trong manifest
#             và tự động noindex trang chưa đủ nội dung.


async def _route_truong(db: AsyncSession, sau_id: int, limit: int):
    """Route "truong" và "truong-dc": /dai-hoc/[slug]"""
    stmt = (
        select(
            University.id,
            University.slug,
            University.updated_at,
            # Đếm số bản ghi điểm chuẩn ĐÃ DUYỆT — đây chính là `rows` dùng để
            # chặn nội dung mỏng. Trường chưa có điểm chuẩn nào thì trang
            # /diem-chuan của nó không đáng để index.
            func.count(BenchmarkScore.id).label("so_dong"),
        )
        .outerjoin(UniversityMajor, UniversityMajor.university_id == University.id)
        .outerjoin(
            BenchmarkScore,
            (BenchmarkScore.university_major_id == UniversityMajor.id)
            & (BenchmarkScore.verified_at.isnot(None)),
        )
        .where(University.id > sau_id)
        .group_by(University.id)
        .order_by(University.id)
        .limit(limit)
    )
    rows = (await db.execute(stmt)).all()
    items = [
        {
            "params": {"slug": r.slug},
            "lastmod": r.updated_at.isoformat(),
            "rows": r.so_dong,
        }
        for r in rows
    ]
    return items, (rows[-1].id if rows else sau_id)


async def _route_nganh(db: AsyncSession, sau_id: int, limit: int):
    """Route "nganh": /nganh-hoc/[slug]"""
    stmt = (
        select(
            Major.id,
            Major.slug,
            Major.updated_at,
            func.count(UniversityMajor.id).label("so_dong"),
        )
        .outerjoin(UniversityMajor, UniversityMajor.major_id == Major.id)
        .where(Major.id > sau_id)
        .group_by(Major.id)
        .order_by(Major.id)
        .limit(limit)
    )
    rows = (await db.execute(stmt)).all()
    items = [
        {
            "params": {"slug": r.slug},
            "lastmod": r.updated_at.isoformat(),
            "rows": r.so_dong,
        }
        for r in rows
    ]
    return items, (rows[-1].id if rows else sau_id)


async def _route_to_hop(db: AsyncSession, sau_id: int, limit: int):
    """Route "to-hop": /to-hop-mon/[ma]"""
    stmt = (
        select(
            SubjectCombo.id,
            SubjectCombo.slug,
            func.count(BenchmarkScore.id).label("so_dong"),
        )
        .outerjoin(
            BenchmarkScore,
            (BenchmarkScore.combo_id == SubjectCombo.id)
            & (BenchmarkScore.verified_at.isnot(None)),
        )
        .where(SubjectCombo.id > sau_id)
        .group_by(SubjectCombo.id)
        .order_by(SubjectCombo.id)
        .limit(limit)
    )
    rows = (await db.execute(stmt)).all()
    items = [
        {
            "params": {"ma": r.slug},
            # Tổ hợp môn gần như không đổi — dùng ngày cố định thay vì bịa
            # lastmod mới mỗi lần sinh sitemap.
            "lastmod": "2026-01-01T00:00:00+07:00",
            "rows": r.so_dong,
        }
        for r in rows
    ]
    return items, (rows[-1].id if rows else sau_id)


async def _route_truong_tinh(db: AsyncSession, sau_id: int, limit: int):
    """Route "truong-tinh": /truong-dai-hoc-o-[tinh]

    Chỉ lấy tỉnh ĐANG HOẠT ĐỘNG (34 tỉnh sau sáp nhập 01/07/2025). Tỉnh cũ không
    có trang riêng — chúng chỉ tồn tại để 301 sang tỉnh mới.
    """
    stmt = (
        select(
            Province.id,
            Province.slug,
            func.count(University.id).label("so_dong"),
        )
        .outerjoin(University, University.province_id == Province.id)
        .where(Province.id > sau_id, Province.is_active.is_(True))
        .group_by(Province.id)
        .order_by(Province.id)
        .limit(limit)
    )
    rows = (await db.execute(stmt)).all()
    items = [
        {
            "params": {"tinh": r.slug},
            "lastmod": "2026-01-01T00:00:00+07:00",
            "rows": r.so_dong,
        }
        for r in rows
    ]
    return items, (rows[-1].id if rows else sau_id)


async def _route_dc_nam(db: AsyncSession, sau_id: int, limit: int):
    """Route "dc-nam": /diem-chuan/[nam]

    Chỉ trả các năm THỰC SỰ có dữ liệu đã duyệt. Sinh sitemap theo dải năm cố
    định (2016–2026) sẽ tạo ra hàng loạt URL rỗng — đúng thứ mà ngưỡng chống
    nội dung mỏng sinh ra để ngăn.
    """
    # Route này không phân trang theo id: số năm luôn nhỏ (dưới 20).
    if sau_id > 0:
        return [], sau_id

    stmt = (
        select(
            BenchmarkScore.year,
            func.count(BenchmarkScore.id).label("so_dong"),
            func.max(BenchmarkScore.updated_at).label("cap_nhat"),
        )
        .where(BenchmarkScore.verified_at.isnot(None))
        .group_by(BenchmarkScore.year)
        .order_by(BenchmarkScore.year.desc())
    )
    rows = (await db.execute(stmt)).all()
    items = [
        {
            "params": {"nam": str(r.year)},
            "lastmod": r.cap_nhat.isoformat(),
            "rows": r.so_dong,
        }
        for r in rows
    ]
    # Trả sau_id = 1 để lần gọi sau biết đã hết, không lặp vô hạn.
    return items, 1


def _tao_route_hub(path_params: dict[str, str] | None = None):
    """Sinh query builder cho trang HUB — chỉ một URL, không có tham số.

    Dùng cho các trang hub (/, /diem-chuan, /nganh-hoc, /dai-hoc, /to-hop-mon).
    `rows` đặt là 1 để luôn vượt ngưỡng minRows=0 của hub và được vào sitemap.

    lastmod lấy thời điểm cập nhật dữ liệu gần nhất trong toàn hệ thống — hub
    thay đổi nội dung mỗi khi có dữ liệu mới, nên đó là mốc đúng.
    """

    async def builder(db: AsyncSession, sau_id: int, limit: int):
        if sau_id > 0:
            return [], sau_id

        cap_nhat = (
            await db.execute(select(func.max(University.updated_at)))
        ).scalar()

        return (
            [
                {
                    "params": path_params or {},
                    "lastmod": (cap_nhat or datetime.now(UTC)).isoformat(),
                    "rows": 1,
                }
            ],
            1,
        )

    return builder


QueryBuilder = Callable[[AsyncSession, int, int], Awaitable[tuple[list[dict], int]]]

# Ánh xạ route_id (khớp routes.manifest.ts) → hàm sinh tham số.
# THÊM ROUTE MỚI: thêm một dòng ở đây.
_BANG_QUERY: dict[str, QueryBuilder] = {
    # --- Trang hub: chỉ một URL, không tham số ---
    "home": _tao_route_hub(),
    "dc-hub": _tao_route_hub(),
    "nganh-hub": _tao_route_hub(),
    "truong-hub": _tao_route_hub(),
    "to-hop-hub": _tao_route_hub(),
    # --- Trang có tham số ---
    "dc-nam": _route_dc_nam,
    "truong": _route_truong,
    "truong-dc": _route_truong,      # cùng tập slug, khác pattern
    "nganh": _route_nganh,
    "nganh-dc": _route_nganh,
    "to-hop": _route_to_hop,
    "truong-tinh": _route_truong_tinh,
}


@router.get("/seo/route-params/{route_id}")
async def route_params(
    route_id: str,
    cursor: str | None = Query(None, description="Con trỏ trang, lấy từ next_cursor"),
    limit: int = Query(1000, ge=1, le=5000),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Cấp tham số URL cho một route.

    Trả về `next_cursor` khác None nghĩa là còn dữ liệu — gọi tiếp với cursor đó.
    """
    builder = _BANG_QUERY.get(route_id)
    if builder is None:
        raise HTTPException(
            404,
            f"Chưa có query builder cho route '{route_id}'. "
            f"Các route đã hỗ trợ: {', '.join(sorted(_BANG_QUERY))}",
        )

    sau_id = _giai_ma_cursor(cursor)
    items, last_id = await builder(db, sau_id, limit)

    return {
        "route_id": route_id,
        "items": items,
        # Trả đủ `limit` item nghĩa là RẤT CÓ THỂ còn nữa. Nếu ít hơn thì chắc
        # chắn đã hết — không cần thêm một truy vấn đếm chỉ để biết điều đó.
        "next_cursor": _ma_hoa_cursor(last_id) if len(items) == limit else None,
        "total_estimate": len(items),
    }
