"""Hàng đợi tiếp nhận dữ liệu từ crawler.

VÌ SAO TỒN TẠI TẦNG NÀY
Crawler không được ghi thẳng vào bảng production. Chỉ cần MỘT trường đổi layout
là parser bóc sai cột, và dữ liệu sai sẽ lên website ngay lập tức. Với site tra
cứu, uy tín dữ liệu chính là thứ giữ chân người dùng — mất một lần là mất lâu dài.

LUỒNG
    crawler → IngestJob + IngestRecord (chờ duyệt)
            → admin xem diff, đối chiếu nguồn
            → duyệt → ghi vào bảng production, verified_at = now()
            → xoá cache + gọi revalidate frontend
"""

from django.db import models


class IngestJob(models.Model):
    """Một lô dữ liệu do crawler gửi lên."""

    class Meta:
        db_table = "ingest_jobs"
        db_table_comment = "Lô dữ liệu crawler gửi lên, chờ người duyệt"
        ordering = ["-created_at"]

    class TrangThai(models.TextChoices):
        CHO_DUYET = "cho-duyet", "Chờ duyệt"
        DA_DUYET = "da-duyet", "Đã duyệt"
        TU_CHOI = "tu-choi", "Từ chối"
        LOI = "loi", "Lỗi"

    data_type = models.CharField(
        max_length=50,
        db_comment="Loại dữ liệu: 'diem-chuan', 'de-an', 'truong', 'nganh'... "
                   "Khớp với route của Ingest API và tên project trong tools/.",
    )
    source = models.CharField(
        max_length=200,
        db_comment="Nhãn nhận diện crawler đã gửi, ví dụ 'crawl-diem-chuan/hust'. "
                   "Giúp người duyệt biết dữ liệu từ đâu và truy ngược khi nghi sai.",
    )
    status = models.CharField(
        max_length=20,
        choices=TrangThai.choices,
        default=TrangThai.CHO_DUYET,
        db_comment="Trạng thái xử lý lô",
    )
    so_ban_ghi = models.PositiveIntegerField(
        default=0, db_comment="Tổng số bản ghi trong lô"
    )
    so_canh_bao = models.PositiveIntegerField(
        default=0,
        db_comment="Số cảnh báo phát hiện lúc kiểm tra. Lô có cảnh báo cao "
                   "thường là dấu hiệu parser bóc nhầm cột — cần soi kỹ.",
    )
    canh_bao = models.JSONField(
        default=list,
        db_comment="Danh sách mô tả cảnh báo, hiển thị cho người duyệt",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_comment="Thời điểm nhận lô")
    reviewed_at = models.DateTimeField(
        null=True, blank=True, db_comment="Thời điểm duyệt hoặc từ chối"
    )
    reviewed_by = models.ForeignKey(
        "auth.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        db_comment="Người duyệt. Giữ để truy trách nhiệm khi có sai sót dữ liệu.",
    )

    def __str__(self) -> str:
        return f"{self.data_type} · {self.source} · {self.get_status_display()}"


class IngestRecord(models.Model):
    """Một bản ghi trong lô, kèm so sánh với dữ liệu hiện có."""

    class Meta:
        db_table = "ingest_records"
        db_table_comment = "Bản ghi chờ duyệt, kèm diff so với dữ liệu production"
        indexes = [models.Index(fields=["job", "hanh_dong"])]

    class HanhDong(models.TextChoices):
        THEM_MOI = "them-moi", "Thêm mới"
        CAP_NHAT = "cap-nhat", "Cập nhật"
        KHONG_DOI = "khong-doi", "Không đổi"

    job = models.ForeignKey(
        IngestJob, on_delete=models.CASCADE, related_name="records",
        db_comment="Lô chứa bản ghi này",
    )
    payload = models.JSONField(
        db_comment="Dữ liệu thô crawler gửi lên, giữ NGUYÊN VẸN không chuẩn hoá. "
                   "Cần bản gốc để đối chiếu khi nghi ngờ parser sai.",
    )
    hanh_dong = models.CharField(
        max_length=20,
        choices=HanhDong.choices,
        db_comment="Kết quả so sánh với dữ liệu production hiện có",
    )
    gia_tri_cu = models.JSONField(
        null=True,
        blank=True,
        db_comment="Giá trị đang có trong production. NULL khi là bản ghi mới. "
                   "Dùng để hiển thị diff cạnh nhau cho người duyệt.",
    )
    canh_bao = models.JSONField(
        default=list,
        db_comment="Cảnh báo riêng của bản ghi này. Ví dụ: điểm chuẩn nhảy quá "
                   "3.0 so với năm trước — thường là dấu hiệu bóc nhầm cột.",
    )

    def __str__(self) -> str:
        return f"{self.get_hanh_dong_display()} — job #{self.job_id}"
