"""Model SQLAlchemy map vào các bảng do Django tạo.

⚠️ CÁC MODEL NÀY CHỈ ĐỌC VÀ CHỈ MAP — không phải nơi định nghĩa schema.
Nguồn sự thật là backend/admin/apps/*/models.py. Khi Django thêm cột, phải thêm
tay vào đây; không có cơ chế đồng bộ tự động.

Vì sao không dùng thẳng Django ORM cho API đọc: Django ORM đồng bộ, còn ngày
công bố điểm cần xử lý hàng chục nghìn request đồng thời — async là bắt buộc.
Đổi lại phải chấp nhận khai báo model hai lần.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, ForeignKey, Numeric, SmallInteger, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from api.core.db import Base


class Province(Base):
    """Bảng provinces. 34 tỉnh đang hoạt động + các tỉnh đã sáp nhập."""

    __tablename__ = "provinces"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    code: Mapped[str] = mapped_column(String(10))
    merged_into_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("provinces.id"), nullable=True
    )
    # ⚠️ Luôn lọc is_active=True khi hiển thị danh sách chọn tỉnh. Tỉnh đã sáp
    # nhập chỉ tồn tại để phục vụ redirect 301 và tra cứu dữ liệu lịch sử.
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class University(Base):
    """Bảng universities."""

    __tablename__ = "universities"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)
    name: Mapped[str] = mapped_column(String(255))
    short_name: Mapped[str] = mapped_column(String(100), default="")
    slug: Mapped[str] = mapped_column(String(200), unique=True)
    province_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("provinces.id"))
    type: Mapped[str] = mapped_column(String(20))
    is_public: Mapped[bool] = mapped_column(Boolean)
    website: Mapped[str] = mapped_column(String(200), default="")
    logo: Mapped[str] = mapped_column(String(255), default="")
    founded_year: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    description_md: Mapped[str] = mapped_column(Text, default="")
    # --- Kênh liên hệ tuyển sinh, lấy từ cổng tuyển sinh Bộ GD&ĐT ---
    email: Mapped[str] = mapped_column(String(254), default="")
    phone: Mapped[str] = mapped_column(String(50), default="")
    address: Mapped[str] = mapped_column(String(300), default="")
    zalo_oa: Mapped[str] = mapped_column(String(100), default="")
    facebook: Mapped[str] = mapped_column(String(200), default="")
    # ⭐ Dùng làm lastmod trong sitemap — không bao giờ thay bằng now()
    updated_at: Mapped[datetime]

    province: Mapped[Province] = relationship(lazy="joined")


class MajorField(Base):
    __tablename__ = "major_fields"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    slug: Mapped[str] = mapped_column(String(180), unique=True)


class Major(Base):
    """Bảng majors. Mã ngành cấp IV của Bộ GD&ĐT."""

    __tablename__ = "majors"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    # Lưu dạng chuỗi: mã có thể bắt đầu bằng 0 và không bao giờ dùng để tính toán
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(220), unique=True)
    field_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("major_fields.id"))
    description_md: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime]

    field: Mapped[MajorField] = relationship(lazy="joined")


class SubjectCombo(Base):
    __tablename__ = "subject_combos"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)
    slug: Mapped[str] = mapped_column(String(20), unique=True)
    subjects: Mapped[list[str]] = mapped_column(ARRAY(String(30)))


class AdmissionMethod(Base):
    """Phương thức xét tuyển.

    ⚠️ `max_score` là chìa khoá để hiển thị điểm đúng ngữ cảnh. Điểm 85 của
    phương thức thang 150 và điểm 85 của thang 100 là hai thứ hoàn toàn khác nhau.
    """

    __tablename__ = "admission_methods"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(150))
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    max_score: Mapped[Decimal] = mapped_column(Numeric(6, 2))


class UniversityMajor(Base):
    """Bảng nối university_majors — một ngành tại một trường cụ thể."""

    __tablename__ = "university_majors"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    university_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("universities.id"))
    major_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("majors.id"))
    campus: Mapped[str] = mapped_column(String(150), default="")
    program_type: Mapped[str] = mapped_column(String(100), default="")

    university: Mapped[University] = relationship(lazy="joined")
    major: Mapped[Major] = relationship(lazy="joined")
