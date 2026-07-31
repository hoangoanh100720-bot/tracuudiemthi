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
from api.models.catalog import Major, MajorField, University, UniversityMajor
from api.services.cache import lay_hoac_tinh

router = APIRouter(dependencies=[Depends(xac_thuc_noi_bo)])


@router.get("/majors")
async def danh_sach_nganh(db: AsyncSession = Depends(get_db)) -> dict:
    """Toàn bộ ngành, gom theo nhóm ngành.

    Phục vụ trang hub /nganh-hoc. Gom nhóm ngay ở API thay vì để frontend tự gom:
    cấu trúc nhóm là quyết định nghiệp vụ, không phải chuyện hiển thị.
    """

    async def tinh() -> dict:
        # Chọn CỘT tường minh thay vì cả entity Major.
        # Quan hệ Major.field khai lazy="joined" nên nếu select(Major) thì
        # SQLAlchemy tự thêm các cột của major_fields vào SELECT — và Postgres
        # từ chối vì chúng không nằm trong GROUP BY.
        stmt = (
            select(
                Major.code,
                Major.name,
                Major.slug,
                MajorField.name.label("nhom_ten"),
                MajorField.slug.label("nhom_slug"),
                func.count(func.distinct(UniversityMajor.university_id)).label("so_truong"),
            )
            .join(MajorField, MajorField.id == Major.field_id)
            .outerjoin(UniversityMajor, UniversityMajor.major_id == Major.id)
            .group_by(Major.id, MajorField.id)
            .order_by(MajorField.name, Major.name)
        )
        rows = (await db.execute(stmt)).all()

        nhom: dict[str, dict] = {}
        for r in rows:
            if r.nhom_slug not in nhom:
                nhom[r.nhom_slug] = {
                    "ten": r.nhom_ten,
                    "slug": r.nhom_slug,
                    "nganh": [],
                }
            nhom[r.nhom_slug]["nganh"].append(
                {
                    "ma": r.code,
                    "ten": r.name,
                    "slug": r.slug,
                    "so_truong_dao_tao": r.so_truong,
                }
            )

        return {
            "nhom_nganh": list(nhom.values()),
            "tong_nganh": len(rows),
        }

    return await lay_hoac_tinh("ds-nganh", tinh, ttl=86400)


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
