"""Cấu hình FastAPI.

Đọc từ CÙNG file .env ở gốc repo mà Django và tools/ đang dùng. Không có file
cấu hình riêng cho từng service — lệch cấu hình giữa các service là loại lỗi
tốn nhiều giờ nhất để lần ra, vì mỗi service nhìn thấy một sự thật khác nhau.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# config.py → core/ → api/ → backend/ → gốc repo
REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Biến môi trường FastAPI cần.

    `extra="ignore"` là BẮT BUỘC: file .env chứa cả biến của Django, Next.js và
    crawler. Thiếu tuỳ chọn này, pydantic sẽ báo lỗi khi gặp biến "lạ" và service
    không khởi động được.
    """

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Database ---
    postgres_db: str
    postgres_user: str
    postgres_password: str
    postgres_port: int = 5432

    # ⚠️ FastAPI đọc từ REPLICA, không phải primary.
    # Ngày công bố điểm, lượng đọc gấp hàng nghìn lần lượt ghi — tách ra để
    # traffic đọc không làm nghẽn việc admin nhập liệu.
    # Môi trường local: replica trỏ cùng host với primary.
    postgres_replica_host: str = "localhost"

    redis_url: str = "redis://localhost:6379/0"

    api_port: int = 8001
    api_cache_ttl: int = 3600

    # Token mà frontend phải gửi kèm. API này KHÔNG mở ra Internet —
    # chỉ Next.js server-side được gọi.
    api_internal_token: str = ""

    @property
    def database_url(self) -> str:
        """DSN async trỏ tới replica."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_replica_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    """Cache cấu hình — đọc file .env một lần duy nhất suốt vòng đời tiến trình."""
    return Settings()


settings = get_settings()
