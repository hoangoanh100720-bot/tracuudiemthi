"""HTTP client dùng chung cho crawler: rate-limit theo domain, retry, User-Agent rõ ràng.

NGUYÊN TẮC ỨNG XỬ
Các trường đại học thường chạy website trên hạ tầng yếu. Crawl mạnh tay có thể
làm chậm hoặc sập site của họ — vừa vô đạo đức vừa khiến IP bị chặn. Client này
ép giới hạn tốc độ ở tầng thư viện để không crawler nào "quên" áp dụng.
"""

from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict
from urllib.parse import urlparse

import httpx

from .config import settings

logger = logging.getLogger(__name__)


class _RateLimiter:
    """Giới hạn tốc độ riêng cho từng domain.

    Tách theo domain vì crawl 450 trường khác nhau — giới hạn toàn cục sẽ khiến
    toàn bộ mẻ chạy chậm một cách vô nghĩa, trong khi mỗi site chỉ nhận vài request.
    """

    def __init__(self, requests_per_second: float) -> None:
        self._khoang_cach = 1.0 / requests_per_second if requests_per_second > 0 else 0.0
        self._lan_cuoi: dict[str, float] = defaultdict(float)
        self._lock = threading.Lock()

    def cho(self, domain: str) -> None:
        if self._khoang_cach <= 0:
            return
        with self._lock:
            da_qua = time.monotonic() - self._lan_cuoi[domain]
            con_thieu = self._khoang_cach - da_qua
            if con_thieu > 0:
                time.sleep(con_thieu)
            self._lan_cuoi[domain] = time.monotonic()


_limiter = _RateLimiter(settings.crawler_rate_limit)


def tai_trang(
    url: str,
    *,
    timeout: float = 30.0,
    max_retries: int = 3,
    encoding: str | None = None,
) -> str:
    """Tải một trang HTML, có rate-limit và retry.

    Args:
        url: Địa chỉ cần tải.
        timeout: Thời gian chờ tối đa mỗi lần thử.
        max_retries: Số lần thử lại khi gặp lỗi mạng hoặc 5xx.
        encoding: Ép bảng mã. ⚠️ Một số site trường cũ khai báo sai charset trong
            header (khai UTF-8 nhưng thật ra là windows-1258), khiến tiếng Việt
            hiển thị thành ký tự lạ. Truyền tay khi gặp trường hợp đó.

    Returns:
        Nội dung HTML.

    Raises:
        httpx.HTTPError: khi đã thử hết số lần cho phép.
    """
    domain = urlparse(url).netloc
    headers = {
        "User-Agent": settings.crawler_user_agent,
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "vi-VN,vi;q=0.9",
    }

    loi_cuoi: Exception | None = None

    for lan in range(1, max_retries + 1):
        _limiter.cho(domain)
        try:
            with httpx.Client(timeout=timeout, follow_redirects=True) as client:
                resp = client.get(url, headers=headers)

            if resp.status_code >= 500:
                cho = min(2 ** lan, 30)
                logger.warning("%s trả %d, chờ %ds (lần %d)", url, resp.status_code, cho, lan)
                time.sleep(cho)
                continue

            resp.raise_for_status()

            if encoding:
                resp.encoding = encoding
            return resp.text

        except httpx.HTTPError as exc:
            loi_cuoi = exc
            logger.warning("Lỗi tải %s (lần %d/%d): %s", url, lan, max_retries, exc)
            if lan < max_retries:
                time.sleep(min(2 ** lan, 30))

    raise httpx.HTTPError(f"Không tải được {url} sau {max_retries} lần: {loi_cuoi}")


def tai_file(url: str, *, timeout: float = 120.0) -> bytes:
    """Tải file nhị phân (PDF đề án tuyển sinh).

    Timeout mặc định dài hơn tải HTML vì file đề án thường vài chục MB.
    """
    domain = urlparse(url).netloc
    _limiter.cho(domain)

    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        resp = client.get(url, headers={"User-Agent": settings.crawler_user_agent})
        resp.raise_for_status()
        return resp.content
