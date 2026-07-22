"""Thư viện dùng chung cho mọi crawler trong tools/.

Mỗi loại dữ liệu là một project riêng (crawl-diem-chuan, crawl-de-an, ...) nhưng
tất cả đều dùng chung các tiện ích ở đây để hành vi nhất quán: cùng cách
rate-limit, cùng cách đẩy dữ liệu về, cùng cách chuẩn hoá tiếng Việt.

Cài đặt ở chế độ editable để mọi project import được:
    pip install -e tools/shared
"""

from .config import settings
from .gemini_pool import GeminiPool, GeminiPoolExhausted, GeminiRequestFailed
from .http import tai_file, tai_trang
from .ingest_client import IngestError, gui_du_lieu

__all__ = [
    "settings",
    "GeminiPool",
    "GeminiPoolExhausted",
    "GeminiRequestFailed",
    "tai_trang",
    "tai_file",
    "gui_du_lieu",
    "IngestError",
]
