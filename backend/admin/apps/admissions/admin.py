"""Giao diện quản trị dữ liệu tuyển sinh.

Django Admin là công cụ làm việc HẰNG NGÀY của người nhập liệu, đặc biệt trong
ba ngày cao điểm 10–13/08. Tối ưu cho tốc độ thao tác, không phải cho đẹp.
"""

from django.contrib import admin, messages
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils import timezone
from django.utils.html import format_html

from apps.admissions.models import AdmissionScheme, BenchmarkScore, ScoreConversion


@admin.register(BenchmarkScore)
class BenchmarkScoreAdmin(admin.ModelAdmin):
    """Điểm chuẩn — bảng được thao tác nhiều nhất."""

    list_display = (
        "hien_thi_nganh",
        "year",
        "hien_thi_diem",
        "method",
        "combo",
        "quota",
        "hien_thi_trang_thai",
    )
    list_filter = (
        # Đặt "đã duyệt hay chưa" lên đầu: đây là bộ lọc dùng nhiều nhất —
        # công việc thường ngày là "còn gì chưa duyệt không?"
        "verified_at",
        "year",
        "method",
        "university_major__university__province",
    )
    search_fields = (
        "university_major__university__name",
        "university_major__university__code",
        "university_major__major__name",
        "university_major__major__code",
    )
    autocomplete_fields = ("university_major", "method", "combo")
    list_select_related = (
        "university_major__university",
        "university_major__major",
        "method",
        "combo",
    )
    readonly_fields = ("created_at", "updated_at", "verified_at", "verified_by")
    list_per_page = 50
    actions = ("duyet_du_lieu", "bo_duyet")

    @admin.display(description="Ngành", ordering="university_major__major__name")
    def hien_thi_nganh(self, obj: BenchmarkScore) -> str:
        um = obj.university_major
        ten = f"{um.university.short_name or um.university.code} — {um.major.name}"
        if um.program_type:
            ten += f" ({um.program_type})"
        return ten

    @admin.display(description="Điểm", ordering="score")
    def hien_thi_diem(self, obj: BenchmarkScore) -> str:
        """Hiển thị điểm KÈM THANG.

        Trong danh sách trộn nhiều phương thức, con số trần trụi gây hiểu nhầm
        cho chính người nhập liệu — điểm 85 thang 150 trông như điểm rất cao nếu
        không có ngữ cảnh.
        """
        thang = obj.method.max_score
        if thang == 30:
            return f"{obj.score}"
        return format_html(
            '{} <span style="color:#888">/{}</span>', obj.score, thang
        )

    @admin.display(description="Trạng thái")
    def hien_thi_trang_thai(self, obj: BenchmarkScore) -> str:
        if obj.verified_at:
            return format_html('<span style="color:#2d7a4f">✓ Đã duyệt</span>')
        # Chưa duyệt = KHÔNG hiển thị ra website. Tô đậm để không ai bỏ sót.
        return format_html('<strong style="color:#b3541e">⏳ Chờ duyệt</strong>')

    @admin.action(description="✓ Duyệt — cho phép hiển thị ra website")
    def duyet_du_lieu(self, request: HttpRequest, queryset: QuerySet) -> None:
        """Đánh dấu đã kiểm chứng.

        ⚠️ Đây là hành động đưa dữ liệu RA CÔNG KHAI. Chỉ duyệt sau khi đã đối
        chiếu với `source_url`. Dữ liệu sai lên website làm mất uy tín — thứ
        khó lấy lại nhất của site tra cứu.
        """
        so_luong = queryset.update(verified_at=timezone.now(), verified_by=request.user)
        self.message_user(
            request,
            f"Đã duyệt {so_luong} bản ghi. Dữ liệu sẽ lên website sau vài phút.",
            messages.SUCCESS,
        )
        # TODO(Sprint 1): xoá cache Redis + gọi revalidate của Next.js tại đây
        # để dữ liệu lên ngay thay vì chờ hết chu kỳ ISR.

    @admin.action(description="✗ Bỏ duyệt — gỡ khỏi website")
    def bo_duyet(self, request: HttpRequest, queryset: QuerySet) -> None:
        """Gỡ dữ liệu khỏi website. Dùng khi phát hiện sai sau lúc đã duyệt."""
        so_luong = queryset.update(verified_at=None, verified_by=None)
        self.message_user(
            request, f"Đã gỡ {so_luong} bản ghi khỏi website.", messages.WARNING
        )


@admin.register(AdmissionScheme)
class AdmissionSchemeAdmin(admin.ModelAdmin):
    list_display = ("university", "year", "quota_total", "hien_thi_hoc_phi", "verified_at")
    list_filter = ("year", "verified_at")
    search_fields = ("university__name", "university__code")
    autocomplete_fields = ("university",)
    readonly_fields = ("updated_at",)

    @admin.display(description="Học phí (đ/năm)")
    def hien_thi_hoc_phi(self, obj: AdmissionScheme) -> str:
        if obj.tuition_min is None and obj.tuition_max is None:
            return "—"
        if obj.tuition_min == obj.tuition_max:
            return f"{obj.tuition_min:,}"
        return f"{obj.tuition_min or 0:,} – {obj.tuition_max or 0:,}"


@admin.register(ScoreConversion)
class ScoreConversionAdmin(admin.ModelAdmin):
    list_display = ("university", "year", "from_method", "to_method", "verified_at")
    list_filter = ("year", "from_method", "to_method")
    search_fields = ("university__name", "university__code")
    autocomplete_fields = ("university", "from_method", "to_method")
