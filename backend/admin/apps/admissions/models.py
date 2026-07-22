"""Dữ liệu tuyển sinh: điểm chuẩn, đề án, bảng quy đổi điểm.

Đây là dữ liệu lõi tạo giá trị SEO của toàn hệ thống — điểm chuẩn lịch sử sâu là
lợi thế cạnh tranh chính (xem tracuudiemthi_kientruc.md mục 2.2).
"""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from shared.constants import NAM_MAX, NAM_MIN


class BenchmarkScore(models.Model):
    """Điểm chuẩn trúng tuyển của một ngành, theo năm và phương thức xét tuyển.

    ⚠️ BẢNG LỚN NHẤT HỆ THỐNG
    Ước tính: ~450 trường × ~30 ngành × 10 năm × N phương thức ≈ vài triệu dòng.
    Được partition theo cột `year` — xem migration partition riêng.

    LUỒNG DỮ LIỆU:
        crawler → ingest (verified_at = NULL) → admin duyệt → verified_at = now()
    Chỉ bản ghi có verified_at KHÁC NULL mới được hiển thị ra frontend.
    """

    class Meta:
        db_table = "benchmark_scores"
        db_table_comment = (
            "Điểm chuẩn ĐH/CĐ theo ngành, năm và phương thức xét tuyển. "
            "Bảng lớn nhất hệ thống, partition theo year"
        )
        ordering = ["-year", "-score"]
        constraints = [
            models.UniqueConstraint(
                fields=["university_major", "year", "method", "combo"],
                name="uniq_diemchuan_nganh_nam_phuongthuc_tohop",
            )
        ]
        indexes = [
            # Truy vấn nóng nhất: "điểm chuẩn của trường X" → lọc ngành, sắp theo năm
            models.Index(fields=["university_major", "-year"]),
            # Phục vụ trang long-tail "X điểm khối Y học trường nào"
            models.Index(fields=["combo", "year", "score"]),
            # Frontend chỉ đọc dữ liệu đã duyệt → partial index cho nhẹ
            models.Index(
                fields=["year", "score"],
                condition=models.Q(verified_at__isnull=False),
                name="idx_diemchuan_da_duyet",
            ),
        ]

    university_major = models.ForeignKey(
        "catalog.UniversityMajor",
        on_delete=models.CASCADE,
        related_name="benchmarks",
        db_comment="Ngành tại trường cụ thể mà mức điểm này áp dụng",
    )
    year = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(NAM_MIN), MaxValueValidator(NAM_MAX)],
        db_comment="Năm tuyển sinh. ⚠️ Cột dùng để partition bảng — "
                   "mọi truy vấn nên kèm điều kiện year để Postgres cắt partition.",
    )
    method = models.ForeignKey(
        "catalog.AdmissionMethod",
        on_delete=models.PROTECT,
        related_name="benchmarks",
        db_comment="Phương thức xét tuyển. BẮT BUỘC đọc kèm khi hiển thị điểm "
                   "vì mỗi phương thức một thang điểm khác nhau.",
    )
    combo = models.ForeignKey(
        "catalog.SubjectCombo",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="benchmarks",
        db_comment="Tổ hợp môn. NULL với các phương thức không dùng tổ hợp "
                   "(ĐGNL, chứng chỉ quốc tế, tuyển thẳng).",
    )
    score = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        db_comment="Điểm chuẩn theo thang của phương thức tương ứng. "
                   "⚠️ CẠM BẪY: thang điểm KHÁC NHAU giữa các phương thức "
                   "(THPT thang 30, ĐGNL HSA thang 150, ĐGTD TSA thang 100) "
                   "→ luôn đọc kèm method, KHÔNG so sánh/sắp xếp/tính trung bình "
                   "trực tiếp giữa các phương thức khác thang.",
    )
    quota = models.PositiveIntegerField(
        null=True,
        blank=True,
        db_comment="Chỉ tiêu của ngành theo phương thức này. NULL = trường không công bố.",
    )
    note = models.CharField(
        max_length=500,
        blank=True,
        db_comment="Tiêu chí phụ hoặc ghi chú của trường. Ví dụ: 'Toán ≥ 8.0'. "
                   "Phải hiển thị nguyên văn — người dùng đủ điểm chuẩn nhưng trượt "
                   "tiêu chí phụ là tình huống rất hay gặp.",
    )
    source_url = models.URLField(
        max_length=500,
        db_comment="⭐ BẮT BUỘC: link tới công bố gốc của trường. Phục vụ (1) truy vết "
                   "khi dữ liệu bị nghi sai, (2) hiển thị nguồn cho người dùng — "
                   "yếu tố E-E-A-T mà Google đánh giá cao.",
    )
    verified_at = models.DateTimeField(
        null=True,
        blank=True,
        db_comment="⭐ Thời điểm admin xác nhận dữ liệu đúng. "
                   "NULL = dữ liệu từ crawler CHƯA DUYỆT, TUYỆT ĐỐI KHÔNG hiển thị "
                   "ra frontend. Xem manager BenchmarkScore.objects.da_duyet().",
    )
    verified_by = models.ForeignKey(
        "auth.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        db_comment="Người duyệt. Giữ để truy trách nhiệm khi có sai sót dữ liệu.",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_comment="Thời điểm tạo bản ghi")
    updated_at = models.DateTimeField(
        auto_now=True,
        db_comment="Dùng làm lastmod trong sitemap cho trang điểm chuẩn liên quan",
    )

    objects = models.Manager()

    def __str__(self) -> str:
        return f"{self.university_major} — {self.year}: {self.score}"

    @property
    def da_duyet(self) -> bool:
        """Bản ghi đã được duyệt và được phép hiển thị công khai."""
        return self.verified_at is not None


class AdmissionScheme(models.Model):
    """Đề án tuyển sinh của một trường trong một năm.

    Nguồn dữ liệu thường là file PDF do trường công bố → được bóc tách bằng
    tools/crawl-de-an (dùng Gemini API để OCR).
    """

    class Meta:
        db_table = "admission_schemes"
        db_table_comment = "Đề án tuyển sinh theo trường và năm"
        constraints = [
            models.UniqueConstraint(
                fields=["university", "year"], name="uniq_dean_truong_nam"
            )
        ]
        ordering = ["-year"]

    university = models.ForeignKey(
        "catalog.University",
        on_delete=models.CASCADE,
        related_name="schemes",
        db_comment="Trường công bố đề án",
    )
    year = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(NAM_MIN), MaxValueValidator(NAM_MAX)],
        db_comment="Năm tuyển sinh của đề án",
    )
    quota_total = models.PositiveIntegerField(
        null=True,
        blank=True,
        db_comment="Tổng chỉ tiêu toàn trường. NULL = chưa công bố.",
    )
    tuition_min = models.PositiveIntegerField(
        null=True,
        blank=True,
        db_comment="Học phí thấp nhất, đơn vị ĐỒNG/NĂM HỌC. "
                   "⚠️ Các trường công bố lẫn lộn đồng/tháng, đồng/kỳ, đồng/tín chỉ — "
                   "crawler phải quy đổi hết về đồng/năm trước khi ghi vào đây.",
    )
    tuition_max = models.PositiveIntegerField(
        null=True,
        blank=True,
        db_comment="Học phí cao nhất, đơn vị ĐỒNG/NĂM HỌC. Xem ghi chú ở tuition_min.",
    )
    doc_url = models.URLField(
        max_length=500,
        blank=True,
        db_comment="Link file đề án gốc (thường là PDF) trên website trường",
    )
    content_md = models.TextField(
        blank=True,
        db_comment="Nội dung đề án đã bóc tách, dạng Markdown. Với đề án PDF thì "
                   "đây là kết quả OCR qua Gemini — LUÔN cần người rà lại trước khi duyệt.",
    )
    verified_at = models.DateTimeField(
        null=True,
        blank=True,
        db_comment="NULL = chưa duyệt, không hiển thị ra frontend",
    )
    updated_at = models.DateTimeField(auto_now=True, db_comment="Dùng làm lastmod sitemap")

    def __str__(self) -> str:
        return f"Đề án {self.university.code} {self.year}"


class ScoreConversion(models.Model):
    """Bảng quy đổi điểm tương đương giữa các phương thức xét tuyển.

    Theo quy chế tuyển sinh 2026, mỗi trường phải công bố bảng quy đổi đưa mọi
    phương thức về cùng một thang để xét tuyển công bằng. Phương thức gốc là
    điểm thi tốt nghiệp THPT.

    ⚠️ Mỗi trường công bố bảng RIÊNG — không có công thức chung toàn quốc.
    """

    class Meta:
        db_table = "score_conversions"
        db_table_comment = (
            "Bảng quy đổi điểm tương đương giữa các phương thức xét tuyển "
            "theo quy chế 2026. Mỗi trường một bảng riêng"
        )
        constraints = [
            models.UniqueConstraint(
                fields=["university", "year", "from_method", "to_method"],
                name="uniq_quydoi_truong_nam_tu_sang",
            )
        ]

    university = models.ForeignKey(
        "catalog.University",
        on_delete=models.CASCADE,
        related_name="conversions",
        db_comment="Trường công bố bảng quy đổi này",
    )
    year = models.PositiveSmallIntegerField(db_comment="Năm áp dụng")
    from_method = models.ForeignKey(
        "catalog.AdmissionMethod",
        on_delete=models.PROTECT,
        related_name="conversions_from",
        db_comment="Phương thức nguồn cần quy đổi",
    )
    to_method = models.ForeignKey(
        "catalog.AdmissionMethod",
        on_delete=models.PROTECT,
        related_name="conversions_to",
        db_comment="Phương thức đích. Thường là THPT vì đây là phương thức gốc.",
    )
    ranges = models.JSONField(
        db_comment="Các khoảng quy đổi, dùng nội suy tuyến tính trong mỗi khoảng. "
                   'Định dạng: [{"a": 90, "b": 100, "c": 27, "d": 30}, ...] '
                   "nghĩa là khoảng [a,b] của phương thức nguồn tương đương "
                   "khoảng [c,d] của phương thức đích. "
                   "Xem hàm quy_doi_diem() trong apps/admissions/services.py.",
    )
    source_url = models.URLField(
        max_length=500,
        db_comment="BẮT BUỘC: link công bố gốc — đây là dữ liệu người dùng dùng để "
                   "ra quyết định quan trọng nên phải kiểm chứng được.",
    )
    verified_at = models.DateTimeField(
        null=True, blank=True, db_comment="NULL = chưa duyệt, không hiển thị"
    )

    def __str__(self) -> str:
        return (
            f"{self.university.code} {self.year}: "
            f"{self.from_method.code} → {self.to_method.code}"
        )
