"""Giao diện quản trị danh mục nền."""

from django.contrib import admin

from apps.catalog.models import (
    AdmissionMethod,
    Major,
    MajorField,
    Province,
    ProvinceAlias,
    SubjectCombo,
    University,
    UniversityMajor,
)


@admin.register(Province)
class ProvinceAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "code", "is_active", "merged_into")
    list_filter = ("is_active",)
    search_fields = ("name", "slug", "code")
    autocomplete_fields = ("merged_into",)

    fieldsets = (
        (None, {"fields": ("name", "slug", "code")}),
        (
            "Sáp nhập hành chính",
            {
                "fields": ("is_active", "merged_into"),
                "description": (
                    "Từ 01/07/2025, Việt Nam còn 34 tỉnh (trước là 63). "
                    "Tỉnh đã sáp nhập: bỏ tick 'is_active' và chọn tỉnh mới ở "
                    "'merged_into'. Tỉnh cũ được giữ lại để dữ liệu lịch sử vẫn "
                    "tra được và để redirect 301 từ URL cũ — đây là nguồn traffic "
                    "mà đối thủ đang bỏ lỡ."
                ),
            },
        ),
    )


@admin.register(ProvinceAlias)
class ProvinceAliasAdmin(admin.ModelAdmin):
    list_display = ("old_slug", "province")
    search_fields = ("old_slug", "province__name")
    autocomplete_fields = ("province",)


@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "province", "type", "is_public", "updated_at")
    list_filter = ("type", "is_public", "province")
    search_fields = ("name", "short_name", "code", "slug")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("updated_at",)

    fieldsets = (
        (None, {"fields": ("code", "name", "short_name", "slug")}),
        ("Phân loại", {"fields": ("province", "type", "is_public")}),
        ("Thông tin thêm", {"fields": ("website", "logo", "founded_year")}),
        (
            "Nội dung",
            {
                "fields": ("description_md",),
                "description": (
                    "Giới thiệu dạng Markdown. Nên viết TỐI THIỂU 150 từ và là "
                    "nội dung gốc — không copy từ website trường. Đây là yếu tố "
                    "quyết định trang trường có bị Google coi là nội dung mỏng hay không."
                ),
            },
        ),
        ("Hệ thống", {"fields": ("updated_at",), "classes": ("collapse",)}),
    )

    def save_model(self, request, obj, form, change):
        """Cảnh báo khi đổi slug.

        ⚠️ Đổi slug làm chết URL cũ và mất toàn bộ thứ hạng SEO của trang đó.
        Bắt buộc phải tạo redirect 301 tương ứng.
        """
        if change and "slug" in form.changed_data:
            from django.contrib import messages

            cu = form.initial.get("slug")
            messages.warning(
                request,
                f"Slug đổi từ '{cu}' sang '{obj.slug}'. "
                f"PHẢI tạo redirect 301 trong mục SEO → URL redirects, "
                f"nếu không sẽ mất toàn bộ thứ hạng tìm kiếm của trang này.",
            )
        super().save_model(request, obj, form, change)


@admin.register(MajorField)
class MajorFieldAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Major)
class MajorAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "field", "updated_at")
    list_filter = ("field",)
    search_fields = ("name", "code", "slug")
    prepopulated_fields = {"slug": ("name",)}
    autocomplete_fields = ("field",)


@admin.register(SubjectCombo)
class SubjectComboAdmin(admin.ModelAdmin):
    list_display = ("code", "hien_thi_mon")
    search_fields = ("code",)

    @admin.display(description="Các môn")
    def hien_thi_mon(self, obj: SubjectCombo) -> str:
        from shared.constants import MON_THI

        return " · ".join(MON_THI.get(m, m) for m in obj.subjects)


@admin.register(AdmissionMethod)
class AdmissionMethodAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "max_score")
    search_fields = ("code", "name")

    fieldsets = (
        (None, {"fields": ("code", "name", "slug")}),
        (
            "Thang điểm",
            {
                "fields": ("max_score",),
                "description": (
                    "⚠️ Mỗi phương thức có thang điểm riêng: THPT và học bạ thang 30, "
                    "ĐGNL HSA thang 150, ĐGTD TSA thang 100, V-ACT thang 1200. "
                    "Giá trị này được frontend dùng để hiển thị điểm đúng ngữ cảnh — "
                    "nhập sai sẽ gây hiểu nhầm nghiêm trọng cho thí sinh."
                ),
            },
        ),
    )


@admin.register(UniversityMajor)
class UniversityMajorAdmin(admin.ModelAdmin):
    list_display = ("university", "major", "program_type", "campus")
    list_filter = ("university__province", "program_type")
    search_fields = (
        "university__name",
        "university__code",
        "major__name",
        "major__code",
    )
    autocomplete_fields = ("university", "major")
    list_select_related = ("university", "major")
