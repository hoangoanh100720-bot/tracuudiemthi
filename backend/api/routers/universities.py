"""Endpoint về trường đại học và điểm chuẩn.

`/universities/{slug}/benchmarks` là endpoint quan trọng nhất hệ thống — nó phục
vụ trang có traffic cao nhất (`/dai-hoc/[slug]/diem-chuan`).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.core.db import get_db
from api.core.deps import xac_thuc_noi_bo
from api.models.admissions import BenchmarkScore, chi_lay_da_duyet
from api.models.catalog import Province, University, UniversityMajor
from api.services.cache import lay_hoac_tinh

router = APIRouter(dependencies=[Depends(xac_thuc_noi_bo)])


def _dto_truong(t: University) -> dict:
    """Chuyển model thành dict trả về cho frontend.

    Đặt tên khoá bằng tiếng Việt không dấu để khớp với interface trong
    frontend/src/lib/api.ts — thống nhất một ngôn ngữ cho cả hai đầu, tránh
    phải dịch qua lại giữa `name`/`ten` khi đọc code.
    """
    return {
        "id": t.id,
        "ma": t.code,
        "ten": t.name,
        "ten_ngan": t.short_name,
        "slug": t.slug,
        "tinh": {"ten": t.province.name, "slug": t.province.slug},
        "loai": t.type,
        "cong_lap": t.is_public,
        "website": t.website,
        "logo": t.logo,
        "nam_thanh_lap": t.founded_year,
        "mo_ta_md": t.description_md,
        # Kênh liên hệ tuyển sinh CHÍNH THỨC của trường, nguồn: cổng Bộ GD&ĐT.
        # Frontend dựng nút liên hệ từ đây — chỉ hiện kênh nào thật sự có giá
        # trị, không bao giờ render nút chết.
        "lien_he": {
            "email": t.email,
            "dien_thoai": t.phone,
            "dia_chi": t.address,
            "zalo": t.zalo_oa,
            "facebook": t.facebook,
        },
        # ⭐ Frontend dùng giá trị này làm lastmod trong sitemap và hiển thị
        # "Cập nhật lúc..." — yếu tố E-E-A-T mà Google đánh giá cao.
        "cap_nhat_luc": t.updated_at.isoformat(),
    }


@router.get("/universities/{slug}")
async def chi_tiet_truong(slug: str, db: AsyncSession = Depends(get_db)) -> dict:
    """Hồ sơ một trường."""

    async def tinh() -> dict:
        stmt = select(University).where(University.slug == slug)
        truong = (await db.execute(stmt)).scalar_one_or_none()
        if truong is None:
            raise HTTPException(404, "Không tìm thấy trường")
        return _dto_truong(truong)

    return await lay_hoac_tinh(f"truong:{slug}", tinh, ttl=86400)


def _dto_truong_gon(t: University) -> dict:
    """DTO rút gọn — CHỈ những trường dùng để hiển thị một dòng/một thẻ.

    ⚠️ VÌ SAO CẦN DTO RIÊNG THAY VÌ DÙNG LẠI `_dto_truong`

    Trang hub /dai-hoc và /diem-chuan liệt kê ~450 trường cùng lúc. DTO đầy đủ
    kèm `mo_ta_md` (mô tả trường, có thể vài KB mỗi bản ghi) và khối `lien_he` —
    không thứ nào hiển thị trên thẻ danh sách.

    Tác hại không dừng ở dung lượng API. Next.js nhúng dữ liệu server component
    vào HTML HAI LẦN: một lần trong markup đã render, một lần nữa trong RSC
    payload (`self.__next_f.push`) để client hydrate. Nên mỗi KB thừa ở đây bị
    nhân đôi trên đường truyền, và trực tiếp kéo dài LCP — chỉ số Core Web Vitals
    mà mục tiêu dự án đặt ra là < 2,5s.

    Trường `tinh` và `cong_lap` được giữ vì bộ lọc phía client cần chúng để lọc
    mà không phải gọi lại API.
    """
    return {
        "ma": t.code,
        "ten": t.name,
        "ten_ngan": t.short_name,
        "slug": t.slug,
        "tinh": {"ten": t.province.name, "slug": t.province.slug},
        "loai": t.type,
        "cong_lap": t.is_public,
    }


@router.get("/universities")
async def danh_sach_truong(
    tinh: str | None = Query(None, description="Slug tỉnh/thành"),
    loai: str | None = Query(None, description="dai-hoc | hoc-vien | cao-dang"),
    gon: bool = Query(
        False,
        description="true ⇒ trả DTO rút gọn cho trang danh sách (bỏ mô tả, liên hệ)",
    ),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Danh sách trường, có lọc theo tỉnh và loại hình.

    Dùng `gon=true` cho mọi trang chỉ liệt kê tên trường. Xem `_dto_truong_gon`
    để hiểu vì sao khác biệt này quan trọng chứ không phải tối ưu vụn vặt.
    """

    async def tinh_toan() -> dict:
        stmt = select(University).join(Province)
        if tinh:
            stmt = stmt.where(Province.slug == tinh)
        if loai:
            stmt = stmt.where(University.type == loai)
        stmt = stmt.order_by(University.name)

        ds = (await db.execute(stmt)).scalars().unique().all()
        dto = _dto_truong_gon if gon else _dto_truong
        return {"items": [dto(t) for t in ds], "tong": len(ds)}

    # `gon` PHẢI nằm trong khoá cache. Thiếu nó, lượt gọi đầy đủ và lượt gọi rút
    # gọn dùng chung một ô cache — trang chi tiết sẽ nhận về bản ghi thiếu
    # `mo_ta_md` và mất mô tả trường mà không hề báo lỗi.
    khoa = f"ds-truong:{tinh or 'all'}:{loai or 'all'}:{'gon' if gon else 'day-du'}"
    return await lay_hoac_tinh(khoa, tinh_toan, ttl=86400)


@router.get("/benchmark-years")
async def cac_nam_co_du_lieu(db: AsyncSession = Depends(get_db)) -> dict:
    """Các năm đã có dữ liệu điểm chuẩn, kèm số bản ghi mỗi năm.

    Phục vụ trang hub /diem-chuan. Chỉ đếm bản ghi ĐÃ DUYỆT — hub không được
    quảng cáo một năm mà thực tế chưa có gì hiển thị được.
    """

    async def tinh() -> dict:
        stmt = (
            chi_lay_da_duyet(
                select(
                    BenchmarkScore.year,
                    func.count(BenchmarkScore.id).label("so_ban_ghi"),
                    func.count(func.distinct(UniversityMajor.university_id)).label(
                        "so_truong"
                    ),
                ).join(UniversityMajor)
            )
            .group_by(BenchmarkScore.year)
            .order_by(BenchmarkScore.year.desc())
        )
        rows = (await db.execute(stmt)).all()
        return {
            "cac_nam": [
                {"nam": r.year, "so_ban_ghi": r.so_ban_ghi, "so_truong": r.so_truong}
                for r in rows
            ]
        }

    return await lay_hoac_tinh("cac-nam-diem-chuan", tinh, ttl=3600)


@router.get("/universities/{slug}/benchmarks")
async def diem_chuan_truong(
    slug: str,
    nam: int | None = Query(None, description="Lọc theo năm; bỏ trống = mọi năm"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Điểm chuẩn tất cả các ngành của một trường.

    ⚠️ LƯU Ý VỀ THANG ĐIỂM
    Mỗi bản ghi trả về kèm `phuong_thuc.thang_diem`. Frontend BẮT BUỘC hiển thị
    điểm cùng tên phương thức — điểm 85 thang 150 và điểm 85 thang 100 là hai
    thứ hoàn toàn khác nhau, hiển thị trần trụi con số sẽ gây hiểu nhầm nghiêm
    trọng cho người đang chọn nguyện vọng.
    """

    async def tinh() -> dict:
        stmt_truong = select(University).where(University.slug == slug)
        truong = (await db.execute(stmt_truong)).scalar_one_or_none()
        if truong is None:
            raise HTTPException(404, "Không tìm thấy trường")

        # chi_lay_da_duyet() lọc verified_at IS NOT NULL — dữ liệu crawler chưa
        # ai kiểm KHÔNG BAO GIỜ được ra tới frontend.
        stmt = chi_lay_da_duyet(
            select(BenchmarkScore)
            .join(UniversityMajor)
            .where(UniversityMajor.university_id == truong.id)
        )
        if nam is not None:
            # Kèm điều kiện year để Postgres cắt đúng partition thay vì quét hết
            stmt = stmt.where(BenchmarkScore.year == nam)

        stmt = stmt.order_by(BenchmarkScore.year.desc(), BenchmarkScore.score.desc())
        ds = (await db.execute(stmt)).scalars().unique().all()

        diem_chuan = [
            {
                "nam": b.year,
                "nganh": {
                    "ten": b.university_major.major.name,
                    "ma": b.university_major.major.code,
                    "slug": b.university_major.major.slug,
                },
                "co_so": b.university_major.campus,
                "he_dao_tao": b.university_major.program_type,
                "diem": float(b.score),
                "phuong_thuc": {
                    "ma": b.method.code,
                    "ten": b.method.name,
                    "thang_diem": float(b.method.max_score),
                },
                "to_hop": b.combo.code if b.combo else None,
                "chi_tieu": b.quota,
                "ghi_chu": b.note,
                "nguon_url": b.source_url,
            }
            for b in ds
        ]

        cac_nam = sorted({b.year for b in ds}, reverse=True)
        cap_nhat = max((b.updated_at for b in ds), default=truong.updated_at)

        return {
            "truong": _dto_truong(truong),
            "cac_nam": cac_nam,
            "diem_chuan": diem_chuan,
            "cap_nhat_luc": cap_nhat.isoformat(),
            # ⭐ Frontend so `so_dong` với `minRows` trong routes.manifest.ts để
            # quyết định có gắn noindex hay không — cơ chế chống nội dung mỏng.
            "so_dong": len(diem_chuan),
        }

    khoa = f"diem-chuan:{slug}:{nam or 'all'}"
    # TTL 1 giờ, khớp với revalidate của route "truong-dc" trong manifest.
    # Mùa cao điểm, Django xoá cache theo mẫu khi admin duyệt dữ liệu mới nên
    # không phải chờ hết chu kỳ này.
    return await lay_hoac_tinh(khoa, tinh, ttl=3600)
