"""Bảng vận hành SEO: redirect và ghi đè metadata.

Hai bảng nhỏ nhưng bảo vệ thứ hạng tìm kiếm — thứ tốn nhiều tháng để xây và
mất trong một lần đổi slug bất cẩn.
"""

from django.db import models


class UrlRedirect(models.Model):
    """Chuyển hướng 301 từ URL cũ sang URL mới.

    ⚠️ BẮT BUỘC TẠO khi đổi slug của trường, ngành hoặc tỉnh.

    URL cũ có thể đã được Google index nhiều tháng và có backlink từ site khác
    trỏ tới. Không redirect thì toàn bộ giá trị đó biến thành lỗi 404 — mất
    thứ hạng và mất traffic vĩnh viễn.

    Nguồn dữ liệu chính:
      1. Đổi slug thủ công trong Django Admin
      2. Sáp nhập tỉnh 01/07/2025 — xem catalog.ProvinceAlias
    """

    class Meta:
        db_table = "url_redirects"
        db_table_comment = "Chuyển hướng 301 giữ lại thứ hạng SEO khi URL thay đổi"
        indexes = [models.Index(fields=["from_path"])]

    from_path = models.CharField(
        max_length=500,
        unique=True,
        db_comment="Đường dẫn cũ, bắt đầu bằng '/', không kèm tên miền. "
                   "Ví dụ: '/dai-hoc/dh-bach-khoa-ha-noi'",
    )
    to_path = models.CharField(
        max_length=500,
        db_comment="Đường dẫn mới. ⚠️ Tránh chuỗi redirect (A→B→C) — Google chỉ "
                   "theo vài bước rồi bỏ. Khi đổi slug lần hai, hãy sửa các bản "
                   "ghi cũ trỏ thẳng tới đích cuối.",
    )
    status_code = models.PositiveSmallIntegerField(
        default=301,
        db_comment="301 = chuyển vĩnh viễn, truyền thứ hạng sang URL mới. "
                   "Chỉ dùng 302 khi thật sự tạm thời — 302 KHÔNG truyền thứ hạng.",
    )
    ghi_chu = models.CharField(
        max_length=300,
        blank=True,
        db_comment="Lý do tạo redirect. Giúp người sau hiểu vì sao có bản ghi này.",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_comment="Thời điểm tạo")

    def __str__(self) -> str:
        return f"{self.from_path} → {self.to_path} ({self.status_code})"


class PageMetaOverride(models.Model):
    """Ghi đè title/description cho một trang cụ thể.

    Metadata mặc định sinh tự động từ dữ liệu (xem generateMetadata trong
    frontend). Bảng này dành cho trường hợp ngoại lệ: trang quan trọng cần
    tinh chỉnh thủ công, hoặc trang cần gỡ khỏi kết quả tìm kiếm gấp mà không
    muốn chờ deploy code.
    """

    class Meta:
        db_table = "page_meta_overrides"
        db_table_comment = "Ghi đè metadata SEO thủ công cho từng trang"

    path = models.CharField(
        max_length=500,
        unique=True,
        db_comment="Đường dẫn trang, bắt đầu bằng '/'",
    )
    title = models.CharField(
        max_length=200,
        blank=True,
        db_comment="Thẻ title. Nên ≤ 60 ký tự — dài hơn sẽ bị cắt trên trang "
                   "kết quả tìm kiếm. Rỗng = dùng title sinh tự động.",
    )
    description = models.CharField(
        max_length=300,
        blank=True,
        db_comment="Thẻ meta description. Nên ≤ 155 ký tự. "
                   "Rỗng = dùng mô tả sinh tự động từ dữ liệu.",
    )
    noindex = models.BooleanField(
        default=False,
        db_comment="True = gắn noindex, gỡ trang khỏi kết quả tìm kiếm. "
                   "Dùng khi cần xử lý gấp mà không kịp deploy code.",
    )

    def __str__(self) -> str:
        return self.path
