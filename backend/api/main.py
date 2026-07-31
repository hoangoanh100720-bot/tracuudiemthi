"""FastAPI — API đọc phục vụ frontend.

VAI TRÒ TRONG HỆ THỐNG
Đây là service duy nhất mà Next.js gọi để lấy dữ liệu. Nó chỉ đọc, đọc từ
replica, và có cache Redis phía trước database.

⚠️ API NÀY KHÔNG MỞ RA INTERNET. Chỉ Next.js server-side được gọi, xác thực
bằng API_INTERNAL_TOKEN. Nếu mở public, ai cũng có thể rút toàn bộ database
điểm chuẩn — thứ tốn nhiều công nhất để xây.

Chạy:
    uvicorn api.main:app --reload --port 8001
Tài liệu tự sinh: http://localhost:8001/docs
"""

from __future__ import annotations

import asyncio
import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from api.core.config import settings
from api.core.db import engine
from api.routers import combos, internal, majors, search, universities
from api.services.cache import dong_redis, khoi_tao_redis

# =============================================================================
# ⚠️ VÁ LỖI ASYNCIO TRÊN WINDOWS — ĐỌC TRƯỚC KHI XOÁ
#
# TRIỆU CHỨNG
# API chạy bình thường một lúc (trả 200 hàng trăm request), rồi đột ngột ngừng
# nhận kết nối. Phía Next.js thấy "UND_ERR_SOCKET: other side closed" rồi
# "ECONNREFUSED", và `next build` chết giữa chừng. Nhìn từ ngoài rất giống quá
# tải, nên rất dễ đi sai hướng sang chuyện tăng worker hay giảm đồng thời.
#
# NGUYÊN NHÂN THẬT
# Trên Windows, asyncio mặc định dùng ProactorEventLoop. Khi nhiều client ngắt
# kết nối đột ngột (đúng kiểu `next build` prerender hàng trăm trang: mở, lấy
# dữ liệu, đóng ngay), vòng lặp `accept` gặp
#
#     OSError: [WinError 64] The specified network name is no longer available
#
# và Proactor KHÔNG phục hồi được — vòng accept chết luôn. Tiến trình vẫn sống
# nhưng không còn nhận kết nối mới nào nữa.
#
# CÁCH VÁ
# Dùng SelectorEventLoop trên Windows. Nó không có lỗi này. Giới hạn 512 socket
# của selector là quá đủ cho môi trường phát triển.
#
# 🔒 CHỈ ÁP DỤNG CHO WINDOWS. Production chạy Linux (uvloop/epoll) hoàn toàn
# không dính lỗi này, và khối `if` dưới đây không chạy ở đó.
#
# ⚠️ PHẢI ĐẶT TRƯỚC KHI UVICORN TẠO VÒNG LẶP — tức là ở cấp module, không phải
# trong lifespan. Đặt trong lifespan là đã muộn: vòng lặp đã được tạo xong.
# =============================================================================
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Khởi tạo và dọn dẹp tài nguyên dùng chung.

    Mở kết nối Redis một lần lúc khởi động thay vì mỗi request — ngày công bố
    điểm, chi phí bắt tay kết nối lặp lại sẽ trở thành nút thắt thật sự.
    """
    await khoi_tao_redis()
    logger.info("API sẵn sàng — đọc từ replica %s", settings.postgres_replica_host)
    yield
    await dong_redis()
    await engine.dispose()
    logger.info("API đã đóng kết nối")


app = FastAPI(
    title="Tra cứu điểm thi — API đọc",
    description=(
        "API nội bộ phục vụ frontend Next.js. Chỉ đọc, không có endpoint ghi. "
        "Mọi thao tác ghi đi qua Django (backend/admin)."
    ),
    version="0.1.0",
    lifespan=lifespan,
    # Ẩn tài liệu ở production — không cần công khai bản đồ API nội bộ
    docs_url="/docs",
    redoc_url=None,
)


@app.exception_handler(Exception)
async def xu_ly_loi_chung(request: Request, exc: Exception) -> JSONResponse:
    """Bắt mọi lỗi chưa xử lý.

    Ghi log đầy đủ ở server nhưng KHÔNG trả chi tiết lỗi ra ngoài — thông điệp
    lỗi của SQLAlchemy thường lộ tên bảng, tên cột và cả câu truy vấn.
    """
    logger.exception("Lỗi chưa xử lý tại %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Lỗi hệ thống. Vui lòng thử lại sau."},
    )


@app.get("/health", tags=["hệ thống"])
async def health() -> dict:
    """Kiểm tra sống. Dùng cho load balancer và giám sát."""
    return {"status": "ok"}


app.include_router(universities.router, prefix="/v1", tags=["trường"])
app.include_router(majors.router, prefix="/v1", tags=["ngành"])
app.include_router(combos.router, prefix="/v1", tags=["tổ hợp"])
app.include_router(search.router, prefix="/v1", tags=["tìm kiếm"])
# Router nội bộ: cấp tham số sinh URL cho sitemap generator và
# generateStaticParams. Xem tracuudiemthi_kientruc.md mục 8.4.
app.include_router(internal.router, prefix="/internal", tags=["nội bộ"])
