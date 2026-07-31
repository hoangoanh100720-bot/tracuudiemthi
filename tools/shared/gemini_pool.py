"""Pool xoay vòng nhiều API key Gemini, dùng cho OCR/bóc tách PDF đề án tuyển sinh.

VẤN ĐỀ CẦN GIẢI QUYẾT
Mỗi API key Gemini có hạn mức riêng (request/phút và request/ngày). Một đợt crawl
đề án tuyển sinh phải xử lý hàng trăm file PDF, mỗi file vài chục trang — dùng một
key sẽ đụng trần quota giữa chừng và hỏng cả mẻ.

CÁCH XỬ LÝ
    - Xoay vòng round-robin qua các key khả dụng, trải đều tải.
    - Gặp 429 (hết quota tạm thời)  → key đó "nghỉ" GEMINI_COOLDOWN_SECONDS giây,
      chuyển ngay sang key kế tiếp. Hết cooldown key tự quay lại pool.
    - Gặp 401/403 (key sai hoặc bị thu hồi) → loại VĨNH VIỄN trong phiên chạy,
      vì thử lại cũng không bao giờ thành công.
    - Hết sạch key khả dụng → ném GeminiPoolExhausted với thông điệp rõ ràng,
      không âm thầm trả về dữ liệu rỗng.

Thêm key mới chỉ cần nối vào biến GEMINI_API_KEYS trong .env, không sửa code:
    GEMINI_API_KEYS=key1,key2,key3

Cách dùng:
    pool = GeminiPool.from_env()
    text = pool.generate(prompt="Bóc bảng điểm chuẩn...", pdf_bytes=data)
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field

import httpx

from .config import settings

logger = logging.getLogger(__name__)

_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


class GeminiPoolExhausted(RuntimeError):
    """Không còn key nào khả dụng để phục vụ yêu cầu."""


class GeminiRequestFailed(RuntimeError):
    """Yêu cầu thất bại vì lý do không liên quan tới quota (lỗi nội dung, 5xx...)."""


@dataclass
class _KeyState:
    """Trạng thái một key trong pool.

    Không lưu key đầy đủ ở bất kỳ đâu ngoài bộ nhớ. Khi ghi log chỉ dùng
    thuộc tính `label` (4 ký tự cuối) để truy vết mà không lộ bí mật.
    """

    key: str
    # Thời điểm (monotonic) key này được phép dùng lại. 0 = dùng được ngay.
    available_at: float = 0.0
    # True khi key hỏng vĩnh viễn (401/403) — không bao giờ thử lại nữa.
    disabled: bool = False
    so_lan_dung: int = 0
    so_lan_429: int = 0

    @property
    def label(self) -> str:
        """Nhãn an toàn để ghi log — không lộ key."""
        return f"...{self.key[-4:]}" if len(self.key) >= 4 else "???"

    def kha_dung(self, now: float) -> bool:
        return not self.disabled and now >= self.available_at


@dataclass
class GeminiPool:
    """Pool key có khoá, an toàn khi gọi từ nhiều luồng."""

    keys: list[_KeyState]
    model: str = "gemini-2.0-flash"
    cooldown_seconds: int = 60
    max_retries: int = 5
    timeout_seconds: float = 120.0

    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    _con_tro: int = 0

    # ------------------------------------------------------------------ khởi tạo

    @classmethod
    def from_env(cls) -> GeminiPool:
        """Dựng pool từ biến GEMINI_API_KEYS trong .env ở gốc repo."""
        raw = settings.gemini_api_keys
        keys = [k.strip() for k in raw.split(",") if k.strip()]

        if not keys:
            raise GeminiPoolExhausted(
                "Chưa cấu hình GEMINI_API_KEYS trong .env. "
                "Điền ít nhất một key: GEMINI_API_KEYS=key1,key2"
            )

        # Loại key trùng — người dùng hay copy nhầm cùng một key hai lần, và điều
        # đó khiến việc xoay vòng trở nên vô nghĩa mà không có dấu hiệu gì.
        doc_nhat: list[str] = []
        for k in keys:
            if k not in doc_nhat:
                doc_nhat.append(k)
            else:
                logger.warning("Bỏ qua key Gemini bị lặp: ...%s", k[-4:])

        logger.info("Khởi tạo Gemini pool với %d key", len(doc_nhat))
        return cls(
            keys=[_KeyState(key=k) for k in doc_nhat],
            model=settings.gemini_model,
            cooldown_seconds=settings.gemini_cooldown_seconds,
            max_retries=settings.gemini_max_retries,
        )

    # ------------------------------------------------------------ chọn/đánh dấu

    def _lay_key(self) -> _KeyState:
        """Lấy key khả dụng kế tiếp theo round-robin.

        Raises:
            GeminiPoolExhausted: khi mọi key đều hỏng hoặc đang cooldown.
        """
        with self._lock:
            now = time.monotonic()
            tong = len(self.keys)

            for i in range(tong):
                idx = (self._con_tro + i) % tong
                state = self.keys[idx]
                if state.kha_dung(now):
                    self._con_tro = (idx + 1) % tong
                    state.so_lan_dung += 1
                    return state

            # Không có key nào dùng được ngay — báo lỗi kèm thời gian chờ để
            # người vận hành biết nên đợi hay nên thêm key.
            con_song = [k for k in self.keys if not k.disabled]
            if not con_song:
                raise GeminiPoolExhausted(
                    f"Toàn bộ {tong} key Gemini đều không hợp lệ (401/403). "
                    "Kiểm tra lại GEMINI_API_KEYS trong .env."
                )

            cho_lau_nhat = min(k.available_at for k in con_song) - now
            raise GeminiPoolExhausted(
                f"Cả {len(con_song)} key đều đang cooldown vì hết quota. "
                f"Key sớm nhất khả dụng sau {cho_lau_nhat:.0f} giây. "
                "Cân nhắc thêm key vào GEMINI_API_KEYS để tăng thông lượng."
            )

    def _danh_dau_het_quota(self, state: _KeyState) -> None:
        with self._lock:
            state.available_at = time.monotonic() + self.cooldown_seconds
            state.so_lan_429 += 1
        logger.warning(
            "Key %s hết quota (429), nghỉ %ds. Tổng số lần: %d",
            state.label, self.cooldown_seconds, state.so_lan_429,
        )

    def _danh_dau_hong(self, state: _KeyState, status: int) -> None:
        with self._lock:
            state.disabled = True
        logger.error(
            "Key %s bị loại vĩnh viễn (HTTP %d — sai key hoặc đã thu hồi)",
            state.label, status,
        )

    # ------------------------------------------------------------------ gọi API

    def generate(
        self,
        prompt: str,
        *,
        pdf_bytes: bytes | None = None,
        mime_type: str = "application/pdf",
        temperature: float = 0.0,
    ) -> str:
        """Gọi Gemini, tự đổi key khi gặp lỗi quota.

        Args:
            prompt: Yêu cầu gửi cho model.
            pdf_bytes: Nội dung file PDF cần bóc tách. None nếu chỉ gửi text.
            mime_type: Kiểu dữ liệu của file đính kèm.
            temperature: Giữ 0 cho mọi việc TRÍCH XUẤT dữ liệu — điểm chuẩn,
                chỉ tiêu, học phí phải bóc đúng nguyên văn.

                ⚠️ Chỉ nâng lên khi đang SINH VĂN BẢN cho người đọc. Sinh 364
                đoạn giới thiệu trường ở temperature 0 sẽ cho ra 364 đoạn cùng
                một khuôn câu — đúng dấu hiệu "spun content" mà Google phạt.
                Khi đó dùng 0.6–0.8, và các dữ kiện vẫn phải nằm sẵn trong
                prompt để model không có gì để bịa.

        Returns:
            Phần text model trả về.

        Raises:
            GeminiPoolExhausted: hết key khả dụng.
            GeminiRequestFailed: lỗi không phải quota, hoặc vượt số lần thử lại.
        """
        parts: list[dict] = [{"text": prompt}]
        if pdf_bytes is not None:
            import base64

            parts.append(
                {
                    "inline_data": {
                        "mime_type": mime_type,
                        "data": base64.b64encode(pdf_bytes).decode("ascii"),
                    }
                }
            )

        payload = {
            "contents": [{"parts": parts}],
            # Mặc định 0: phần lớn lời gọi trong dự án là TRÍCH XUẤT dữ liệu,
            # không phải sáng tác. Điểm chuẩn phải bóc đúng nguyên văn, không
            # được model "đoán" thêm. Xem docstring về khi nào được nâng lên.
            "generationConfig": {"temperature": temperature, "maxOutputTokens": 8192},
        }

        loi_cuoi: str = ""

        for lan in range(1, self.max_retries + 1):
            state = self._lay_key()
            url = f"{_API_BASE}/{self.model}:generateContent"

            try:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.post(
                        url,
                        params={"key": state.key},
                        json=payload,
                        headers={"Content-Type": "application/json"},
                    )
            except httpx.TimeoutException:
                loi_cuoi = f"Timeout sau {self.timeout_seconds}s"
                logger.warning("Key %s timeout (lần %d)", state.label, lan)
                continue
            except httpx.HTTPError as exc:
                loi_cuoi = f"Lỗi mạng: {exc}"
                logger.warning("Key %s lỗi mạng (lần %d): %s", state.label, lan, exc)
                continue

            if resp.status_code == 429:
                self._danh_dau_het_quota(state)
                loi_cuoi = "Hết quota (429)"
                continue

            if resp.status_code in (401, 403):
                self._danh_dau_hong(state, resp.status_code)
                loi_cuoi = f"Key không hợp lệ ({resp.status_code})"
                continue

            if resp.status_code >= 500:
                # Lỗi phía Google — không phải lỗi key. Lùi dần rồi thử lại.
                cho = min(2 ** lan, 30)
                loi_cuoi = f"Lỗi máy chủ Gemini ({resp.status_code})"
                logger.warning("Gemini trả %d, chờ %ds rồi thử lại", resp.status_code, cho)
                time.sleep(cho)
                continue

            if resp.status_code != 200:
                raise GeminiRequestFailed(
                    f"Gemini trả về HTTP {resp.status_code}: {resp.text[:500]}"
                )

            return self._doc_ket_qua(resp.json())

        raise GeminiRequestFailed(
            f"Thất bại sau {self.max_retries} lần thử. Lỗi cuối: {loi_cuoi}"
        )

    @staticmethod
    def _doc_ket_qua(data: dict) -> str:
        """Bóc phần text từ response của Gemini.

        Cấu trúc response có thể thiếu `candidates` khi nội dung bị chặn bởi bộ lọc
        an toàn — trường hợp này phải báo lỗi rõ thay vì trả chuỗi rỗng, vì chuỗi
        rỗng sẽ âm thầm tạo ra bản ghi đề án trống trong database.
        """
        candidates = data.get("candidates") or []
        if not candidates:
            ly_do = data.get("promptFeedback", {}).get("blockReason", "không rõ")
            raise GeminiRequestFailed(f"Gemini không trả về kết quả. Lý do: {ly_do}")

        parts = candidates[0].get("content", {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts).strip()

        if not text:
            raise GeminiRequestFailed("Gemini trả về nội dung rỗng")
        return text

    # ----------------------------------------------------------------- theo dõi

    def thong_ke(self) -> dict:
        """Số liệu sử dụng pool — gọi ở cuối mỗi mẻ crawl để ghi vào báo cáo."""
        with self._lock:
            now = time.monotonic()
            return {
                "tong_key": len(self.keys),
                "kha_dung": sum(1 for k in self.keys if k.kha_dung(now)),
                "dang_cooldown": sum(
                    1 for k in self.keys if not k.disabled and now < k.available_at
                ),
                "bi_loai": sum(1 for k in self.keys if k.disabled),
                "chi_tiet": [
                    {
                        "key": k.label,
                        "so_lan_dung": k.so_lan_dung,
                        "so_lan_429": k.so_lan_429,
                        "bi_loai": k.disabled,
                    }
                    for k in self.keys
                ],
            }
