"""Danh mục nền: tỉnh/thành, trường, ngành, tổ hợp, phương thức xét tuyển.

Đây là các bảng tham chiếu, thay đổi chậm. Mọi dữ liệu điểm chuẩn (app
admissions) đều trỏ về đây.

QUY ƯỚC: mọi bảng phải có `db_table_comment`, mọi cột phải có `db_comment`.
CI sẽ fail nếu thiếu. Comment giải thích Ý NGHĨA NGHIỆP VỤ và CẠM BẪY,
không lặp lại tên cột.
"""

from django.contrib.postgres.fields import ArrayField
from django.db import models

from shared.constants import LoaiTruong
from shared.slugify_vi import slugify_vi


class Province(models.Model):
    """Tỉnh/thành phố.

    ⚠️ Từ 01/07/2025 Việt Nam còn 34 đơn vị hành chính cấp tỉnh (trước là 63).
    Bảng này chứa CẢ tỉnh cũ lẫn tỉnh mới:
      - Tỉnh đang hoạt động : is_active=True,  merged_into=None
      - Tỉnh đã sáp nhập    : is_active=False, merged_into=<tỉnh mới>

    Giữ lại tỉnh cũ để (1) dữ liệu lịch sử vẫn tra được, (2) redirect 301 từ URL
    cũ sang URL mới — đây là nguồn traffic mà đối thủ đang bỏ lỡ.
    """

    class Meta:
        db_table = "provinces"
        db_table_comment = (
            "Tỉnh/thành phố, gồm cả các tỉnh đã sáp nhập ngày 01/07/2025 "
            "để phục vụ dữ liệu lịch sử và redirect 301"
        )
        ordering = ["name"]

    name = models.CharField(
        max_length=100,
        db_comment="Tên đầy đủ, có dấu. Ví dụ: 'Thành phố Hà Nội'",
    )
    slug = models.SlugField(
        max_length=120,
        unique=True,
        db_comment="Slug không dấu dùng trong URL. Ví dụ: 'ha-noi'",
    )
    code = models.CharField(
        max_length=10,
        db_comment="Mã tỉnh theo Tổng cục Thống kê. Dùng để đối chiếu dữ liệu "
                   "từ các nguồn khác nhau khi tên viết không thống nhất.",
    )
    merged_into = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="merged_from",
        db_comment="Tỉnh mới sau sáp nhập. NULL nghĩa là tỉnh này vẫn tồn tại. "
                   "Khác NULL thì mọi URL của tỉnh này phải 301 sang tỉnh mới.",
    )
    is_active = models.BooleanField(
        default=True,
        db_comment="False = tỉnh đã bị sáp nhập, chỉ giữ để redirect. "
                   "KHÔNG hiển thị trong dropdown chọn tỉnh.",
    )

    def __str__(self) -> str:
        return self.name if self.is_active else f"{self.name} (đã sáp nhập)"


class ProvinceAlias(models.Model):
    """Slug tỉnh cũ → tỉnh hiện tại, phục vụ redirect 301.

    Tách khỏi Province vì một tỉnh mới có thể nhận traffic từ NHIỀU slug cũ
    (sáp nhập 2-3 tỉnh thành 1), và còn có cả các cách viết khác nhau người dùng
    hay gõ (vd 'tp-hcm', 'ho-chi-minh', 'sai-gon').
    """

    class Meta:
        db_table = "province_aliases"
        db_table_comment = "Ánh xạ slug tỉnh cũ hoặc cách viết khác sang tỉnh hiện tại"

    old_slug = models.SlugField(
        max_length=120,
        unique=True,
        db_comment="Slug cũ xuất hiện trong URL. Ví dụ: 'ha-tay', 'tp-hcm'",
    )
    province = models.ForeignKey(
        Province,
        on_delete=models.CASCADE,
        related_name="aliases",
        db_comment="Tỉnh hiện tại mà slug cũ này trỏ tới",
    )

    def __str__(self) -> str:
        return f"{self.old_slug} → {self.province.slug}"


class University(models.Model):
    """Trường đại học, học viện, cao đẳng."""

    class Meta:
        db_table = "universities"
        db_table_comment = "Cơ sở đào tạo đại học, học viện và cao đẳng"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["province", "type"]),
        ]

    LOAI_CHOICES = [
        (LoaiTruong.DAI_HOC, "Đại học"),
        (LoaiTruong.HOC_VIEN, "Học viện"),
        (LoaiTruong.CAO_DANG, "Cao đẳng"),
    ]

    code = models.CharField(
        max_length=10,
        unique=True,
        db_comment="Mã trường do Bộ GD&ĐT cấp, dùng khi đăng ký nguyện vọng. "
                   "Ví dụ: 'BKA'. Đây là khoá đối chiếu tin cậy nhất giữa các "
                   "nguồn dữ liệu — ưu tiên dùng thay vì so khớp theo tên.",
    )
    name = models.CharField(
        max_length=255,
        db_comment="Tên đầy đủ chính thức. Ví dụ: 'Đại học Bách khoa Hà Nội'",
    )
    short_name = models.CharField(
        max_length=100,
        blank=True,
        db_comment="Tên rút gọn để hiển thị trong bảng chật. Ví dụ: 'ĐH Bách khoa HN'",
    )
    slug = models.SlugField(
        max_length=200,
        unique=True,
        db_comment="Slug URL. ⚠️ Đổi slug BẮT BUỘC phải tạo bản ghi trong "
                   "seo.UrlRedirect, nếu không sẽ mất toàn bộ thứ hạng SEO của trang.",
    )
    province = models.ForeignKey(
        Province,
        on_delete=models.PROTECT,
        related_name="universities",
        db_comment="Tỉnh đặt trụ sở chính. Cơ sở/phân hiệu khác ghi ở "
                   "UniversityMajor.campus.",
    )
    type = models.CharField(
        max_length=20,
        choices=LOAI_CHOICES,
        default=LoaiTruong.DAI_HOC,
        db_comment="Loại hình cơ sở đào tạo",
    )
    is_public = models.BooleanField(
        default=True,
        db_comment="True = công lập, False = tư thục. Ảnh hưởng lớn tới học phí "
                   "nên là bộ lọc người dùng hay dùng.",
    )
    website = models.URLField(
        blank=True,
        db_comment="Website chính thức. Crawler dùng làm gốc để dò trang điểm chuẩn.",
    )
    email = models.EmailField(
        blank=True,
        db_comment="Email tuyển sinh chính thức, lấy từ cổng tuyển sinh Bộ GD&ĐT. "
                   "Hiển thị cho thí sinh liên hệ hỏi hồ sơ.",
    )
    phone = models.CharField(
        max_length=50,
        blank=True,
        db_comment="Điện thoại tuyển sinh chính thức. Lưu NGUYÊN VĂN như trường "
                   "công bố (có dấu cách, dấu chấm) — chuẩn hoá lại dễ làm sai "
                   "mã vùng. Frontend tự bỏ ký tự thừa khi tạo link tel:.",
    )
    address = models.CharField(
        max_length=300,
        blank=True,
        db_comment="Địa chỉ trụ sở chính. Dùng cho schema.org PostalAddress — "
                   "yếu tố giúp Google hiển thị knowledge panel cho trường.",
    )
    zalo_oa = models.CharField(
        max_length=100,
        blank=True,
        db_comment="ID hoặc link Zalo Official Account của trường. Rỗng thì "
                   "frontend chỉ hiện các kênh liên hệ khác.",
    )
    facebook = models.URLField(
        blank=True,
        db_comment="Trang Facebook chính thức. Nhiều trường trả lời tuyển sinh "
                   "qua Messenger nhanh hơn hẳn email.",
    )
    logo = models.CharField(
        max_length=255,
        blank=True,
        db_comment="Đường dẫn logo đã tối ưu. Rỗng thì frontend hiển thị chữ cái đầu.",
    )
    founded_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        db_comment="Năm thành lập, dùng cho schema.org CollegeOrUniversity",
    )
    description_md = models.TextField(
        blank=True,
        db_comment="Giới thiệu dạng Markdown. Nội dung này quyết định trang trường "
                   "có bị Google coi là thin content hay không — nên viết tối thiểu "
                   "150 từ và là nội dung gốc, không copy từ website trường.",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        db_comment="⭐ Dùng làm lastmod trong sitemap. Không được lấy now() khi "
                   "sinh sitemap — Google phát hiện và giảm độ tin cậy.",
    )

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify_vi(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"[{self.code}] {self.name}"


class MajorField(models.Model):
    """Nhóm ngành (lĩnh vực đào tạo), cấp trên của ngành."""

    class Meta:
        db_table = "major_fields"
        db_table_comment = "Nhóm ngành / lĩnh vực đào tạo theo danh mục Bộ GD&ĐT"
        ordering = ["name"]

    name = models.CharField(
        max_length=150,
        db_comment="Tên nhóm ngành. Ví dụ: 'Máy tính và công nghệ thông tin'",
    )
    slug = models.SlugField(max_length=180, unique=True, db_comment="Slug URL")

    def __str__(self) -> str:
        return self.name


class Major(models.Model):
    """Ngành đào tạo theo danh mục giáo dục cấp IV của Bộ GD&ĐT."""

    class Meta:
        db_table = "majors"
        db_table_comment = "Ngành đào tạo theo danh mục cấp IV của Bộ GD&ĐT"
        ordering = ["name"]

    code = models.CharField(
        max_length=20,
        unique=True,
        db_comment="Mã ngành 7 chữ số. Ví dụ: '7480201'. ⚠️ Lưu dạng chuỗi, "
                   "KHÔNG dùng kiểu số — mã có thể bắt đầu bằng 0 và không bao "
                   "giờ dùng để tính toán.",
    )
    name = models.CharField(
        max_length=200,
        db_comment="Tên ngành chính thức. Ví dụ: 'Công nghệ thông tin'",
    )
    slug = models.SlugField(max_length=220, unique=True, db_comment="Slug URL")
    field = models.ForeignKey(
        MajorField,
        on_delete=models.PROTECT,
        related_name="majors",
        db_comment="Nhóm ngành cha",
    )
    description_md = models.TextField(
        blank=True,
        db_comment="Mô tả ngành: học gì, ra trường làm gì. Là nội dung evergreen "
                   "kéo traffic quanh năm, không chỉ mùa tuyển sinh.",
    )
    updated_at = models.DateTimeField(auto_now=True, db_comment="Dùng làm lastmod sitemap")

    def __str__(self) -> str:
        return f"[{self.code}] {self.name}"


class SubjectCombo(models.Model):
    """Tổ hợp môn xét tuyển (A00, D01, ...)."""

    class Meta:
        db_table = "subject_combos"
        db_table_comment = "Tổ hợp môn xét tuyển đại học"
        ordering = ["code"]

    code = models.CharField(
        max_length=10,
        unique=True,
        db_comment="Mã tổ hợp viết hoa. Ví dụ: 'A00'",
    )
    slug = models.SlugField(max_length=20, unique=True, db_comment="Slug URL, chữ thường")
    subjects = ArrayField(
        models.CharField(max_length=30),
        size=3,
        db_comment="Ba mã môn tạo nên tổ hợp, theo thứ tự công bố. "
                   "Tham chiếu shared.constants.MON_THI. "
                   "Thứ tự có ý nghĩa: môn đầu thường là môn chính khi xét tiêu chí phụ.",
    )

    def __str__(self) -> str:
        return self.code


class AdmissionMethod(models.Model):
    """Phương thức xét tuyển.

    ⚠️ Mỗi phương thức có thang điểm khác nhau (THPT 30, HSA 150, TSA 100).
    Xem shared.constants.THANG_DIEM. Không bao giờ so sánh điểm giữa hai phương
    thức khác thang khi chưa quy đổi.
    """

    class Meta:
        db_table = "admission_methods"
        db_table_comment = "Phương thức xét tuyển. Mỗi phương thức có thang điểm riêng"
        ordering = ["name"]

    code = models.CharField(
        max_length=30,
        unique=True,
        db_comment="Mã phương thức, tham chiếu shared.constants.PhuongThuc",
    )
    name = models.CharField(max_length=150, db_comment="Tên hiển thị")
    slug = models.SlugField(max_length=60, unique=True, db_comment="Slug URL")
    max_score = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        db_comment="Thang điểm tối đa của phương thức này. Frontend dùng để vẽ "
                   "thanh tiến trình và để chặn nhập điểm vô lý.",
    )

    def __str__(self) -> str:
        return self.name


class UniversityMajor(models.Model):
    """Một ngành cụ thể được đào tạo tại một trường cụ thể.

    Bảng nối trung gian. Tồn tại vì cùng một ngành ở hai trường là hai đối tượng
    tuyển sinh hoàn toàn khác nhau (khác chỉ tiêu, khác điểm chuẩn, khác cơ sở).
    """

    class Meta:
        db_table = "university_majors"
        db_table_comment = "Ngành đào tạo tại một trường cụ thể (bảng nối trường–ngành)"
        constraints = [
            models.UniqueConstraint(
                fields=["university", "major", "campus", "program_type"],
                name="uniq_truong_nganh_coso_hedaotao",
            )
        ]
        indexes = [models.Index(fields=["university", "major"])]

    university = models.ForeignKey(
        University, on_delete=models.CASCADE, related_name="university_majors",
        db_comment="Trường đào tạo",
    )
    major = models.ForeignKey(
        Major, on_delete=models.PROTECT, related_name="university_majors",
        db_comment="Ngành đào tạo",
    )
    campus = models.CharField(
        max_length=150,
        blank=True,
        db_comment="Cơ sở/phân hiệu. Rỗng = trụ sở chính. Quan trọng vì cùng ngành "
                   "ở phân hiệu thường có điểm chuẩn thấp hơn đáng kể.",
    )
    program_type = models.CharField(
        max_length=100,
        blank=True,
        db_comment="Hệ đào tạo: 'Đại trà', 'Chất lượng cao', 'Tiên tiến'... "
                   "Rỗng = đại trà. Ảnh hưởng lớn tới học phí và điểm chuẩn.",
    )

    def __str__(self) -> str:
        phan = [self.major.name]
        if self.program_type:
            phan.append(f"({self.program_type})")
        if self.campus:
            phan.append(f"— {self.campus}")
        return f"{self.university.short_name or self.university.code}: {' '.join(phan)}"
