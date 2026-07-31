"""Endpoint tìm kiếm — phục vụ trang `/tim-kiem` và ô tìm kiếm ở hero.

VÌ SAO ENDPOINT NÀY QUAN TRỌNG HƠN VẺ NGOÀI CỦA NÓ

Ô tìm kiếm là hành động chính của trang chủ, và `websiteJsonLd()` khai báo
`SearchAction` trỏ tới `/tim-kiem?q=` — tức là Google được mời hiển thị ô tìm
kiếm của site ngay trong trang kết quả (sitelinks searchbox). Nếu URL đó không
hoạt động, Google bỏ luôn tính năng đó và ta mất phần diện tích đã xin được.


CÁCH TRA KHÔNG DẤU — DÙNG CỘT `slug`, KHÔNG DÙNG `unaccent()`

Học sinh gõ trên điện thoại hầu như luôn không dấu: "bach khoa", "cong nghe
thong tin". Cách thường thấy là bật extension `unaccent` rồi so
`unaccent(name) ILIKE unaccent(:q)` — nhưng gọi hàm lên cột như vậy khiến
Postgres KHÔNG dùng được index, phải quét toàn bảng mỗi lần gõ.

Ở đây ta khai thác thứ đã có sẵn: cột `slug` vốn đã là dạng bỏ dấu của tên
("dai-hoc-bach-khoa-ha-noi"). Chuẩn hoá truy vấn bằng đúng hàm `slugify_vi` mà
Django đã dùng để sinh slug, rồi so trực tiếp trên cột:

    slugify_vi("Bách Khoa") == slugify_vi("bach khoa") == "bach-khoa"

Lợi ích: dùng được index trigram trên `slug`, không phụ thuộc extension nào, và
bảo đảm đúng một định nghĩa "bỏ dấu" trong toàn hệ thống.

⚠️ Cần index để câu này không quét toàn bảng khi dữ liệu đủ lớn:
    CREATE INDEX universities_slug_trgm ON universities
        USING gin (slug gin_trgm_ops);
    CREATE INDEX majors_slug_trgm ON majors USING gin (slug gin_trgm_ops);
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.core.db import get_db
from api.core.deps import xac_thuc_noi_bo
from api.models.admissions import BenchmarkScore, chi_lay_da_duyet
from api.models.catalog import (
    AdmissionMethod,
    Major,
    Province,
    SubjectCombo,
    University,
    UniversityMajor,
)
from api.services.cache import lay_hoac_tinh
from shared.slugify_vi import slugify_vi

router = APIRouter(dependencies=[Depends(xac_thuc_noi_bo)])

# Truy vấn ngắn hơn 2 ký tự khớp với gần như mọi bản ghi — vừa vô dụng cho người
# dùng vừa là đường mở cho một truy vấn quét toàn bảng. Chặn ngay ở tầng API.
DO_DAI_TOI_THIEU = 2

# Thang điểm của phương thức thi tốt nghiệp THPT. Mọi so sánh "điểm của em đỗ
# được đâu" chỉ hợp lệ trong thang này — xem docstring của tim_theo_muc_diem.
THANG_THPT = 30


def _xep_hang_khop(cot_slug, cot_ma, q_slug: str, q_raw: str):
    """Biểu thức CASE xếp hạng mức khớp. Số NHỎ hơn = liên quan hơn.

    Vì sao phải tự xếp hạng thay vì để LIKE trả về theo thứ tự bất kỳ: gõ "y"
    phải ra "Đại học Y Hà Nội" trước "Đại học Công nghiệp Hà Nội" (chữ "y" nằm
    giữa "cong-nghiep"). Không xếp hạng thì kết quả trông như hỏng.

    Bốn bậc, theo đúng thứ tự trực giác của người tìm:
        0 — trùng khít mã trường/mã ngành ("BKA", "7480201")
        1 — slug bắt đầu bằng truy vấn ("bach-khoa" → "bach-khoa-ha-noi")
        2 — truy vấn nằm ở ranh giới từ trong slug ("...-bach-khoa-...")
        3 — nằm đâu đó trong slug
    """
    return case(
        # Mã thường được gõ chữ hoa; hạ về lower() cả hai phía.
        (func.lower(cot_ma) == q_raw.lower(), 0),
        (cot_slug.like(f"{q_slug}%"), 1),
        (cot_slug.like(f"%-{q_slug}%"), 2),
        else_=3,
    )


def _dto_truong(t: University) -> dict:
    """DTO gọn cho kết quả tìm kiếm — CHỈ những trường dùng để hiển thị một dòng.

    Cố tình không tái dùng `_dto_truong` đầy đủ của universities.py: nó kèm cả
    `mo_ta_md` (có thể dài vài KB). Với 30 kết quả, chênh lệch payload là hàng
    trăm KB cho dữ liệu không hiển thị ở đâu cả.
    """
    return {
        "loai_kq": "truong",
        "ten": t.name,
        "ten_ngan": t.short_name,
        "ma": t.code,
        "slug": t.slug,
        "tinh": t.province.name,
        "cong_lap": t.is_public,
        # Trỏ thẳng tới trang điểm chuẩn, không phải trang hồ sơ: người dùng ô
        # tìm kiếm gần như luôn muốn xem điểm, thêm một cú nhấp là thêm một cơ
        # hội để họ bỏ đi.
        "duong_dan": f"/dai-hoc/{t.slug}/diem-chuan",
    }


def _dto_nganh(m: Major, so_truong: int) -> dict:
    return {
        "loai_kq": "nganh",
        "ten": m.name,
        "ma": m.code,
        "slug": m.slug,
        "linh_vuc": m.field.name if m.field else "",
        "so_truong_dao_tao": so_truong,
        "duong_dan": f"/nganh-hoc/{m.slug}",
    }


@router.get("/search")
async def tim_kiem(
    q: str = Query(..., min_length=1, max_length=100, description="Từ khoá"),
    gioi_han: int = Query(20, ge=1, le=50, description="Số kết quả mỗi nhóm"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Tìm trường và ngành theo từ khoá, không phân biệt dấu và chữ hoa/thường.

    Trả về hai nhóm tách biệt (`truong`, `nganh`) thay vì một danh sách trộn:
    người dùng phân biệt được ngay "đây là trường, đây là ngành", và frontend
    không phải đoán cách nhóm lại.
    """
    q_raw = q.strip()
    q_slug = slugify_vi(q_raw)

    # Truy vấn chỉ gồm dấu câu hoặc emoji sẽ cho q_slug rỗng — trả kết quả rỗng
    # kèm cờ `qua_ngan` để frontend hiện thông báo đúng, thay vì "không tìm thấy"
    # (khiến người dùng tưởng dữ liệu không có).
    if len(q_slug) < DO_DAI_TOI_THIEU:
        return {
            "q": q_raw,
            "qua_ngan": True,
            "truong": [],
            "nganh": [],
            "tong": 0,
        }

    async def tinh() -> dict:
        mau = f"%{q_slug}%"

        # ------------------------------------------------------------- Trường
        hang_truong = _xep_hang_khop(University.slug, University.code, q_slug, q_raw)

        stmt_truong = (
            select(University)
            .join(Province)
            .where(University.slug.like(mau) | (func.lower(University.code) == q_raw.lower()))
            # Xếp theo mức liên quan trước, rồi theo tên để thứ tự luôn ổn định.
            # Thiếu tiêu chí thứ hai, hai bản ghi cùng hạng sẽ đổi chỗ giữa các
            # lần gọi và người dùng thấy danh sách "nhảy" khi tải lại.
            .order_by(hang_truong, University.name)
            .limit(gioi_han)
        )
        ds_truong = (await db.execute(stmt_truong)).scalars().unique().all()

        # ------------------------------------------------------------- Ngành
        hang_nganh = _xep_hang_khop(Major.slug, Major.code, q_slug, q_raw)

        # Đếm số trường đào tạo trong CÙNG một câu, bằng subquery tương quan.
        # Cách khác là lặp qua từng ngành rồi đếm — đúng kiểu N+1 query, với 20
        # kết quả là 21 lượt đi database.
        so_truong_sq = (
            select(func.count(func.distinct(UniversityMajor.university_id)))
            .where(UniversityMajor.major_id == Major.id)
            .correlate(Major)
            .scalar_subquery()
        )

        stmt_nganh = (
            select(Major, so_truong_sq.label("so_truong"))
            .where(Major.slug.like(mau) | (func.lower(Major.code) == q_raw.lower()))
            .order_by(hang_nganh, Major.name)
            .limit(gioi_han)
        )
        ds_nganh = (await db.execute(stmt_nganh)).unique().all()

        truong = [_dto_truong(t) for t in ds_truong]
        nganh = [_dto_nganh(m, so_truong) for m, so_truong in ds_nganh]

        return {
            "q": q_raw,
            "qua_ngan": False,
            "truong": truong,
            "nganh": nganh,
            "tong": len(truong) + len(nganh),
        }

    # Khoá cache theo slug đã chuẩn hoá, KHÔNG theo chuỗi thô: "Bách Khoa",
    # "bach khoa" và "BACH  KHOA" là cùng một truy vấn nên phải dùng chung một ô
    # cache. Dùng chuỗi thô sẽ làm tỉ lệ hit cache rơi thảm hại.
    #
    # TTL 6 giờ: danh mục trường/ngành gần như tĩnh trong mùa tuyển sinh.
    return await lay_hoac_tinh(f"tim-kiem:{q_slug}:{gioi_han}", tinh, ttl=6 * 3600)


@router.get("/search/suggest")
async def goi_y(
    q: str = Query(..., min_length=1, max_length=100),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Gợi ý gõ nhanh — payload cực gọn cho ô autocomplete.

    Tách khỏi `/search` vì hai endpoint có ràng buộc hoàn toàn khác nhau: cái
    này bị gọi mỗi lần người dùng gõ một chữ, nên chỉ trả `ten` + `duong_dan`
    và giới hạn 8 dòng. Dùng chung endpoint với trang kết quả sẽ khiến mỗi ký tự
    gõ vào kéo về hàng chục KB không dùng tới.
    """
    q_slug = slugify_vi(q.strip())
    if len(q_slug) < DO_DAI_TOI_THIEU:
        return {"items": []}

    async def tinh() -> dict:
        mau = f"%{q_slug}%"

        stmt_truong = (
            select(University.name, University.slug, University.short_name)
            .where(University.slug.like(mau))
            .order_by(
                case((University.slug.like(f"{q_slug}%"), 0), else_=1),
                University.name,
            )
            .limit(6)
        )
        stmt_nganh = (
            select(Major.name, Major.slug)
            .where(Major.slug.like(mau))
            .order_by(
                case((Major.slug.like(f"{q_slug}%"), 0), else_=1),
                Major.name,
            )
            .limit(4)
        )

        truong = (await db.execute(stmt_truong)).all()
        nganh = (await db.execute(stmt_nganh)).all()

        items = [
            {
                "nhan": r.short_name or r.name,
                "phu": "Trường",
                "duong_dan": f"/dai-hoc/{r.slug}/diem-chuan",
            }
            for r in truong
        ] + [
            {"nhan": r.name, "phu": "Ngành", "duong_dan": f"/nganh-hoc/{r.slug}"}
            for r in nganh
        ]

        return {"items": items}

    return await lay_hoac_tinh(f"goi-y:{q_slug}", tinh, ttl=6 * 3600)


@router.get("/search/by-score")
async def tim_theo_muc_diem(
    diem: float = Query(..., ge=0, le=30, description="Điểm thi THPT, thang 30"),
    to_hop: str | None = Query(None, description="Mã tổ hợp, ví dụ A00. Bỏ trống = mọi tổ hợp"),
    nam: int | None = Query(None, description="Năm đối chiếu. Bỏ trống = năm mới nhất"),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Với mức điểm này thì đỗ được những ngành nào — chia ba nhóm an toàn.

    ⭐ ĐÂY LÀ TÍNH NĂNG NGƯỜI DÙNG MUỐN NHẤT và cũng là thứ đối thủ làm yếu nhất:
    họ chỉ cho tra bảng điểm chuẩn rồi để thí sinh tự dò. Câu hỏi thật sự trong
    đầu học sinh không phải "điểm chuẩn ngành X là bao nhiêu" mà là "với 24 điểm
    thì em đỗ được đâu".

    ⚠️ CHỈ XÉT PHƯƠNG THỨC THANG 30 (thi tốt nghiệp THPT). Trộn phương thức khác
    thang vào đây cho ra kết quả vô nghĩa: 24 điểm THPT không so được với điểm
    chuẩn 85 thang 150 của đánh giá năng lực.

    Ba nhóm, đặt tên theo cách thí sinh tự nghĩ chứ không theo thuật ngữ thống kê:
        an_toan   — điểm chuẩn thấp hơn ≥ 2 điểm  → gần như chắc chắn đỗ
        vua_suc   — quanh mức điểm (−2 … +0.5)    → nguyện vọng chính
        thu_suc   — cao hơn tối đa 1.5 điểm       → đặt nguyện vọng 1, có cơ hội
    """

    async def tinh() -> dict:
        # Xác định năm đối chiếu. Không mặc định cứng bằng năm hiện tại: đầu
        # tháng 8 điểm chuẩn năm nay chưa công bố, mà năm hiện tại vẫn "tồn tại"
        # — dùng năm cứng sẽ ra bảng trống đúng vào lúc traffic cao nhất.
        nam_dung = nam
        if nam_dung is None:
            stmt_nam = chi_lay_da_duyet(
                select(func.max(BenchmarkScore.year))
            )
            nam_dung = (await db.execute(stmt_nam)).scalar_one_or_none()
            if nam_dung is None:
                return {
                    "diem": diem,
                    "nam": None,
                    "to_hop": to_hop,
                    "an_toan": [],
                    "vua_suc": [],
                    "thu_suc": [],
                    "tong": 0,
                }

        stmt = (
            chi_lay_da_duyet(
                select(BenchmarkScore)
                .join(UniversityMajor)
                .join(AdmissionMethod, BenchmarkScore.method_id == AdmissionMethod.id)
                .where(
                    BenchmarkScore.year == nam_dung,
                    # Chốt thang 30 — xem docstring
                    AdmissionMethod.max_score == THANG_THPT,
                    BenchmarkScore.score <= diem + 1.5,
                    BenchmarkScore.score >= diem - 6,
                )
            )
            .order_by(BenchmarkScore.score.desc())
        )

        if to_hop:
            combo = (
                await db.execute(
                    select(SubjectCombo).where(SubjectCombo.code == to_hop.upper())
                )
            ).scalar_one_or_none()
            if combo is not None:
                stmt = stmt.where(BenchmarkScore.combo_id == combo.id)

        ds = (await db.execute(stmt)).scalars().unique().all()

        def dto(b: BenchmarkScore) -> dict:
            return {
                "truong": {
                    "ten": b.university_major.university.name,
                    "ten_ngan": b.university_major.university.short_name,
                    "slug": b.university_major.university.slug,
                },
                "nganh": {
                    "ten": b.university_major.major.name,
                    "slug": b.university_major.major.slug,
                },
                "diem": float(b.score),
                # Chênh lệch so với điểm của thí sinh — frontend hiển thị
                # "+1.25" / "−0.5" để hiểu ngay mức độ rủi ro.
                "chenh_lech": round(float(b.score) - diem, 2),
                "to_hop": b.combo.code if b.combo else None,
                "he_dao_tao": b.university_major.program_type,
                "nguon_url": b.source_url,
            }

        an_toan, vua_suc, thu_suc = [], [], []
        for b in ds:
            d = float(b.score)
            if d > diem:
                thu_suc.append(dto(b))
            elif d >= diem - 2:
                vua_suc.append(dto(b))
            else:
                an_toan.append(dto(b))

        return {
            "diem": diem,
            "nam": nam_dung,
            "to_hop": to_hop.upper() if to_hop else None,
            # thu_suc xếp tăng dần: ngành sát điểm nhất lên đầu, đó là nguyện
            # vọng đáng cân nhắc nhất trong nhóm.
            "thu_suc": sorted(thu_suc, key=lambda x: x["diem"]),
            "vua_suc": vua_suc,
            "an_toan": an_toan,
            "tong": len(ds),
        }

    khoa = f"tim-diem:{diem}:{to_hop or 'all'}:{nam or 'moi-nhat'}"
    return await lay_hoac_tinh(khoa, tinh, ttl=3600)
