"""Cấu hình dùng chung cho mọi crawler trong tools/.

Đọc từ MỘT file .env duy nhất ở gốc repo — cùng file mà backend và frontend dùng.
Nhờ vậy đổi endpoint ingest hay thêm key Gemini chỉ phải sửa một chỗ.
"""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# config.py → shared/ → tools/ → gốc repo
REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Biến môi trường mà tools/ cần.

    `extra="ignore"` là bắt buộc: file .env chứa cả biến của Django, FastAPI và
    Next.js. Không có nó, pydantic sẽ báo lỗi vì gặp biến "lạ".
    """

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Ingest: nơi crawler đẩy dữ liệu về ---
    crawler_ingest_url: str = "http://localhost:8000/api/ingest/"
    crawler_ingest_token: str = ""

    # --- Ứng xử khi crawl ---
    # Số request tối đa mỗi giây cho MỖI domain. Giữ ở mức thấp: các trường đại
    # học thường chạy trên hạ tầng yếu, crawl mạnh tay có thể làm sập site họ.
    crawler_rate_limit: float = 2.0
    crawler_user_agent: str = "TraCuuDiemThiBot/1.0"

    # --- Gemini: OCR/bóc tách PDF đề án tuyển sinh ---
    # Nhiều key phân tách bằng dấu phẩy, xoay vòng để tránh hết quota.
    # Xem tools/shared/gemini_pool.py
    gemini_api_keys: str = ""
    gemini_model: str = "gemini-2.0-flash"
    gemini_cooldown_seconds: int = 60
    gemini_max_retries: int = 5


settings = Settings()
