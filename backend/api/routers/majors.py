"""Endpoint về ngành đào tạo.

Trang ngành là nội dung EVERGREEN — người tìm "ngành công nghệ thông tin học gì"
quanh năm, không chỉ mùa tuyển sinh. Đây là điểm khác biệt lớn so với đối thủ,
những site chỉ sống được hai tuần mỗi năm.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.core.db import get_db
from api.core.deps import xac_thuc_noi_bo
from api.models.admissions import BenchmarkScore, chi_lay_da_duyet
from api.models.catalog import Major, University, UniversityMajor
from api.services.cache import lay_hoac_tinh

router = APIRouter(dependencies=[Depends(xac_thuc_noi_bo)])


@router.get("/majors/{slug}")
async def chi_tiet_nganh(slug: str, db: AsyncSession = Depends(get_db)) -> dict:
    """Hồ sơ một ngành đào tạo."""

    async def tinh() -> dict:
        stmt = select(Major).where(Major.slug == slug)
        nganh = (await db.execute(stmt)).scalar_one_or_none()
        if nganh is None:
            raise HTTPException(404, "Không tìm thấy ngành")

        stmt_dem = select(func.count(func.distinct(UniversityMajor.university_id))).where(
            UniversityMajor.major_id == nganh.id
        )
        so_truong = (await db.execute(stmt_dem)).scalar() or 0

        return {
            "id": nganh.id,
            "ma": nganh.code,
            "ten": nganh.name,
            "slug": nganh.slug,
            "nhom_nganh": {"ten": nganh.field.name, "slug": nganh.field.slug},
            "mo_ta_md": nganh.description_md,
            "so_truong_dao_tao": so_truong,
            "cap_nhat_luc": nganh.updated_at.isoformat(),
        }

    return await lay_hoac_tinh(f"nganh:{slug}", tinh, ttl=86400)


@router.get("/majors/{slug}/universities")
async def truong_dao_tao_nganh(
    slug: str,
    nam: int | None = Query(None, description="Năm điểm chuẩn; bỏ trống = năm mới nhất"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Danh sách trường đào tạo một ngành, kèm điểm chuẩn.

    Phục vụ trang /nganh-hoc/[slug]/truong-dao-tao — một trong những trang có
    ý định tìm kiếm rõ ràng nhất ("ngành X trường nào đào tạo").
    """

    async def tinh() -> dict:
        nganh = (
            await db.execute(select(Major).where(Major.slug == slug))
        ).scalar_one_or_none()
        if nganh is None:
            raise HTTPException(404, "Không tìm thấy ngành")

        stmt = chi_lay_da_duyet(
            select(BenchmarkScore)
            .join(UniversityMajor)
            .join(University, University.id == UniversityMajor.university_id)
            .where(UniversityMajor.major_id == nganh.id)
        )
        if nam is not None:
            stmt = stmt.where(BenchmarkScore.year == nam)

        stmt = stmt.order_by(BenchmarkScore.year.desc(), BenchmarkScore.score.desc())
        ds = (await db.execute(stmt)).scalars().unique().all()

        items = [
            {
                "truong": {
                    "ten": b.university_major.university.name,
                    "ten_ngan": b.university_major.university.short_name,
                    "slug": b.university_major.university.slug,
                    "ma": b.university_major.university.code,
                },
                "nam": b.year,
                "diem": float(b.score),
                # Thang điểm đi kèm — xem ghi chú ở universities.py về việc
                # không bao giờ hiển thị điểm trần trụi không có ngữ cảnh.
                "phuong_thuc": {
                    "ma": b.method.code,
                    "ten": b.method.name,
                    "thang_diem": float(b.method.max_score),
                },
                "to_hop": b.combo.code if b.combo else None,
                "he_dao_tao": b.university_major.program_type,
                "nguon_url": b.source_url,
            }
            for b in ds
        ]

        return {
            "nganh": {"ten": nganh.name, "ma": nganh.code, "slug": nganh.slug},
            "items": items,
            "so_dong": len(items),
        }

    return await lay_hoac_tinh(f"nganh-truong:{slug}:{nam or 'all'}", tinh, ttl=3600)
