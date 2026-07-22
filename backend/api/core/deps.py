"""Dependency dùng chung cho các router."""

from __future__ import annotations

import secrets

from fastapi import Header, HTTPException, status

from api.core.config import settings


async def xac_thuc_noi_bo(authorization: str = Header(default="")) -> None:
    """Chỉ cho phép frontend gọi API.

    ⚠️ VÌ SAO CẦN
    Toàn bộ giá trị của dự án nằm ở dữ liệu điểm chuẩn — thứ tốn nhiều công nhất
    để thu thập và kiểm chứng. Nếu API mở public, đối thủ chỉ cần vài dòng script
    là rút sạch trong một buổi tối.

    Dùng compare_digest thay vì `==` để tránh timing attack: so sánh chuỗi thông
    thường thoát ra sớm ở ký tự khác nhau đầu tiên, cho phép dò dần từng ký tự
    của token qua thời gian phản hồi.
    """
    if not settings.api_internal_token:
        # Môi trường local chưa đặt token thì bỏ qua kiểm tra, để dev chạy được
        # ngay. Production BẮT BUỘC phải có token — xem mục kiểm thử trong README.
        return

    prefix = "Bearer "
    token = authorization[len(prefix):] if authorization.startswith(prefix) else ""

    if not secrets.compare_digest(token, settings.api_internal_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Không có quyền truy cập API nội bộ",
        )
