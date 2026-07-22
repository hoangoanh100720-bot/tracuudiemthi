"""Kết nối database cho FastAPI — CHỈ ĐỌC.

⚠️ RÀNG BUỘC KIẾN TRÚC
Service này không bao giờ được ghi vào database. Ràng buộc được ép ở BA tầng,
vì một tầng thôi thì sớm muộn cũng có người vượt qua:

  1. Tầng database — DB user chỉ được GRANT SELECT (xem hướng dẫn dưới)
  2. Tầng session — autoflush=False, và mọi session đều rollback khi đóng
  3. Tầng quy ước — không định nghĩa model nào có phương thức ghi

Django là nguồn sự thật duy nhất của schema. Các model ở đây chỉ MAP vào bảng
đã tồn tại, không bao giờ tạo bảng (không dùng Base.metadata.create_all).

Tạo user chỉ đọc cho production:

    CREATE USER api_reader WITH PASSWORD '...';
    GRANT CONNECT ON DATABASE tracuudiemthi TO api_reader;
    GRANT USAGE ON SCHEMA public TO api_reader;
    GRANT SELECT ON ALL TABLES IN SCHEMA public TO api_reader;
    ALTER DEFAULT PRIVILEGES IN SCHEMA public
        GRANT SELECT ON TABLES TO api_reader;
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import settings

engine = create_async_engine(
    settings.database_url,
    # pool_size 20 + overflow 10: đủ cho burst ngày công bố điểm khi phần lớn
    # request đã được Cloudflare và Redis chặn lại từ trước. Nâng cao hơn không
    # giúp gì vì Postgres sẽ trở thành nút thắt trước connection pool.
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,   # Tự phát hiện kết nối chết sau khi replica restart
    pool_recycle=1800,
    echo=False,
)

SessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    # Không tự flush — service này không ghi, và autoflush có thể âm thầm phát
    # sinh câu lệnh UPDATE nếu ai đó lỡ sửa thuộc tính của một object đã load.
    autoflush=False,
)


class Base(DeclarativeBase):
    """Lớp gốc cho các model chỉ-đọc.

    ⚠️ KHÔNG BAO GIỜ gọi Base.metadata.create_all(). Schema do Django quản lý —
    tạo bảng từ đây sẽ sinh ra bảng lệch với migration của Django và gây hỏng
    dữ liệu rất khó lần ra.
    """


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency cấp session cho mỗi request.

    Luôn rollback khi kết thúc — nếu có thao tác ghi nào lọt vào (do lỗi lập
    trình), nó sẽ bị huỷ thay vì âm thầm được commit.
    """
    async with SessionLocal() as session:
        try:
            yield session
        finally:
            await session.rollback()
