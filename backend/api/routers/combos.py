"""Endpoint về tổ hợp môn xét tuyển.

Tổ hợp môn là dữ liệu gần như tĩnh nhưng lại là điểm vào của nhóm truy vấn
long-tail có giá trị nhất: "24 điểm khối A00 học trường nào".
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.core.db import get_db
from api.core.deps import xac_thuc_noi_bo
from api.models.admissions import BenchmarkScore, chi_lay_da_duyet
from api.models.catalog import SubjectCombo, UniversityMajor
from api.services.cache import lay_hoac_tinh

router = APIRouter(dependencies=[Depends(xac_thuc_noi_bo)])


@router.get("/combos")
async def danh_sach_to_hop(db: AsyncSession = Depends(get_db)) -> dict:
    """Toàn bộ tổ hợp môn."""

    async def tinh() -> dict:
        ds = (
            await db.execute(select(SubjectCombo).order_by(SubjectCombo.code))
        ).scalars().all()
        return {
            "items": [
                {"ma": c.code, "slug": c.slug, "mon": list(c.subjects)} for c in ds
            ]
        }

    return await lay_hoac_tinh("ds-to-hop", tinh, ttl=86400)


@router.get("/combos/{ma}")
async def chi_tiet_to_hop(ma: str, db: AsyncSession = Depends(get_db)) -> dict:
    """Chi tiết một tổ hợp: các môn và những ngành đang xét bằng tổ hợp đó."""

    async def tinh() -> dict:
        combo = (
            await db.execute(
                select(SubjectCombo).where(SubjectCombo.code == ma.upper())
            )
        ).scalar_one_or_none()
        if combo is None:
            raise HTTPException(404, f"Không tìm thấy tổ hợp {ma}")

        # Lấy điểm chuẩn năm mới nhất của tổ hợp này, sắp giảm dần —
        # người dùng vào trang tổ hợp chủ yếu để xem "khối này vào được đâu".
        stmt = chi_lay_da_duyet(
            select(BenchmarkScore)
            .join(UniversityMajor)
            .where(BenchmarkScore.combo_id == combo.id)
        ).order_by(BenchmarkScore.year.desc(), BenchmarkScore.score.desc())

        ds = (await db.execute(stmt)).scalars().unique().all()
        nam_moi_nhat = ds[0].year if ds else None

        items = [
            {
                "truong": {
                    "ten": b.university_major.university.short_name
                    or b.university_major.university.name,
                    "slug": b.university_major.university.slug,
                },
                "nganh": {
                    "ten": b.university_major.major.name,
                    "slug": b.university_major.major.slug,
                },
                "diem": float(b.score),
                "he_dao_tao": b.university_major.program_type,
                "nam": b.year,
            }
            for b in ds
            if b.year == nam_moi_nhat
        ]

        return {
            "ma": combo.code,
            "slug": combo.slug,
            "mon": list(combo.subjects),
            "nam": nam_moi_nhat,
            "nganh_xet_tuyen": items,
            "so_dong": len(items),
        }

    return await lay_hoac_tinh(f"to-hop:{ma.lower()}", tinh, ttl=86400)


@router.get("/benchmarks/search")
async def tim_theo_diem(
    diem: float = Query(..., ge=0, le=30, description="Điểm của thí sinh, thang 30"),
    to_hop: str = Query(..., description="Mã tổ hợp, ví dụ A00"),
    nam: int = Query(..., description="Năm điểm chuẩn dùng để đối chiếu"),
    bien_do: float = Query(
        1.0, ge=0, le=5, description="Khoảng dao động điểm chuẩn quanh mức điểm"
    ),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Tìm ngành phù hợp với mức điểm — lõi của nhóm trang long-tail.

    Phục vụ `/[diem]-diem-khoi-[tohop]-hoc-truong-nao`, nhóm trang mà mọi đối thủ
    đều để ở dạng tìm kiếm động nên Googlebot không index được.

    ⚠️ CHỈ XÉT PHƯƠNG THỨC THPT (thang 30). Trộn các phương thức khác thang vào
    đây sẽ cho kết quả vô nghĩa — thí sinh nhập 24 điểm thi THPT không thể so với
    điểm chuẩn 85 thang 150 của đánh giá năng lực.

    Kết quả chia ba nhóm để người dùng hiểu ngay mức độ an toàn của nguyện vọng.
    """

    async def tinh() -> dict:
        combo = (
            await db.execute(select(SubjectCombo).where(SubjectCombo.code == to_hop.upper()))
        ).scalar_one_or_none()
        if combo is None:
            raise HTTPException(404, f"Không tìm thấy tổ hợp {to_hop}")

        stmt = chi_lay_da_duyet(
            select(BenchmarkScore)
            .join(UniversityMajor)
            .where(
                BenchmarkScore.combo_id == combo.id,
                BenchmarkScore.year == nam,
                BenchmarkScore.score <= diem + bien_do,
                BenchmarkScore.score >= diem - bien_do * 3,
            )
        ).order_by(BenchmarkScore.score.desc())

        ds = (await db.execute(stmt)).scalars().unique().all()

        def dto(b: BenchmarkScore) -> dict:
            return {
                "truong": {
                    "ten": b.university_major.university.name,
                    "slug": b.university_major.university.slug,
                },
                "nganh": {
                    "ten": b.university_major.major.name,
                    "slug": b.university_major.major.slug,
                },
                "diem": float(b.score),
                "chenh_lech": round(diem - float(b.score), 2),
                "he_dao_tao": b.university_major.program_type,
                "ghi_chu": b.note,
                "nguon_url": b.source_url,
            }

        # Ba nhóm theo khoảng cách giữa điểm thí sinh và điểm chuẩn năm trước.
        # Ngưỡng chọn theo kinh nghiệm thực tế: điểm chuẩn thường dao động
        # ±0.5–1.0 điểm giữa các năm, nên trên 1 điểm mới coi là an toàn.
        an_toan = [dto(b) for b in ds if diem - float(b.score) >= 1.0]
        vua_du = [dto(b) for b in ds if 0 <= diem - float(b.score) < 1.0]
        mao_hiem = [dto(b) for b in ds if diem - float(b.score) < 0]

        return {
            "diem": diem,
            "to_hop": combo.code,
            "nam_doi_chieu": nam,
            "an_toan": an_toan,
            "vua_du": vua_du,
            "mao_hiem": mao_hiem,
            "so_dong": len(ds),
        }

    khoa = f"tim-diem:{to_hop}:{diem}:{nam}:{bien_do}"
    return await lay_hoac_tinh(khoa, tinh, ttl=3600)
