"""Model chỉ-đọc cho dữ liệu tuyển sinh."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, ForeignKey, Numeric, SmallInteger, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from api.core.db import Base
from api.models.catalog import AdmissionMethod, SubjectCombo, UniversityMajor


class BenchmarkScore(Base):
    """Bảng benchmark_scores — điểm chuẩn trúng tuyển.

    ⚠️ HAI ĐIỀU BẮT BUỘC KHI TRUY VẤN BẢNG NÀY

    1. LUÔN lọc `verified_at IS NOT NULL`.
       Bản ghi verified_at = NULL là dữ liệu crawler chưa ai kiểm. Để lọt ra
       frontend là mất uy tín dữ liệu — thứ giữ chân người dùng ở loại site này.
       Dùng sẵn hàm chi_lay_da_duyet() bên dưới thay vì tự viết điều kiện.

    2. Kèm điều kiện `year` bất cứ khi nào có thể.
       Bảng partition theo year; thiếu điều kiện này Postgres phải quét toàn bộ
       các partition thay vì đúng một cái.
    """

    __tablename__ = "benchmark_scores"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    university_major_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("university_majors.id")
    )
    year: Mapped[int] = mapped_column(SmallInteger)
    method_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("admission_methods.id"))
    combo_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("subject_combos.id"), nullable=True
    )
    # Điểm theo thang của `method` — xem AdmissionMethod.max_score
    score: Mapped[Decimal] = mapped_column(Numeric(6, 2))
    quota: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    note: Mapped[str] = mapped_column(String(500), default="")
    source_url: Mapped[str] = mapped_column(String(500))
    verified_at: Mapped[datetime | None]
    updated_at: Mapped[datetime]

    university_major: Mapped[UniversityMajor] = relationship(lazy="joined")
    method: Mapped[AdmissionMethod] = relationship(lazy="joined")
    combo: Mapped[SubjectCombo | None] = relationship(lazy="joined")


def chi_lay_da_duyet(stmt):
    """Thêm điều kiện chỉ lấy dữ liệu đã được duyệt.

    Dùng hàm này thay vì tự viết `.where(BenchmarkScore.verified_at.isnot(None))`
    ở từng chỗ — tập trung một nơi để không ai quên, và để sau này đổi quy tắc
    duyệt chỉ phải sửa một chỗ.

        stmt = chi_lay_da_duyet(select(BenchmarkScore).where(...))
    """
    return stmt.where(BenchmarkScore.verified_at.isnot(None))


class AdmissionScheme(Base):
    """Bảng admission_schemes — đề án tuyển sinh."""

    __tablename__ = "admission_schemes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    university_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("universities.id"))
    year: Mapped[int] = mapped_column(SmallInteger)
    quota_total: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    # Đơn vị ĐỒNG/NĂM HỌC — crawler đã quy đổi từ mọi cách công bố khác nhau
    tuition_min: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    tuition_max: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    doc_url: Mapped[str] = mapped_column(String(500), default="")
    verified_at: Mapped[datetime | None]
    updated_at: Mapped[datetime]


class ScoreConversion(Base):
    """Bảng score_conversions — quy đổi điểm giữa các phương thức (quy chế 2026)."""

    __tablename__ = "score_conversions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    university_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("universities.id"))
    year: Mapped[int] = mapped_column(SmallInteger)
    from_method_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("admission_methods.id")
    )
    to_method_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("admission_methods.id")
    )
    # [{"a": 90, "b": 100, "c": 27, "d": 30}, ...] — nội suy tuyến tính từng khoảng
    #
    # Phải khai báo JSONB tường minh: SQLAlchemy không tự suy được kiểu Core từ
    # annotation `list[dict]` (khác với str/int/datetime vốn có sẵn ánh xạ).
    ranges: Mapped[list[dict]] = mapped_column(JSONB)
    source_url: Mapped[str] = mapped_column(String(500))
    verified_at: Mapped[datetime | None]
