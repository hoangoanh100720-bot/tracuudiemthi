"""Giao diện duyệt dữ liệu từ crawler.

Đây là màn hình bảo vệ uy tín dữ liệu của toàn hệ thống. Thiết kế xoay quanh một
câu hỏi: **người duyệt cần thấy gì để quyết định trong 5 giây?**

Trả lời: cảnh báo trước, diff cạnh nhau, link nguồn để đối chiếu. Bản ghi không
đổi thì gập lại — không ai cần nhìn 800 dòng y hệt năm ngoái.
"""

import json

from django.contrib import admin, messages
from django.db.models import QuerySet
from django.http import HttpRequest
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from apps.ingest.models import IngestJob, IngestRecord


class IngestRecordInline(admin.TabularInline):
    """Các bản ghi trong lô, hiển thị ngay trong trang lô."""

    model = IngestRecord
    extra = 0
    can_delete = False
    fields = ("hanh_dong", "hien_thi_diff", "hien_thi_canh_bao")
    readonly_fields = ("hanh_dong", "hien_thi_diff", "hien_thi_canh_bao")
    # 100 dòng mỗi trang: đủ để quét nhanh, không đủ để làm treo trình duyệt.
    per_page = 100

    def get_queryset(self, request: HttpRequest) -> QuerySet:
        """Ẩn bản ghi không đổi.

        Một mẻ crawl lại thường có 90% bản ghi y hệt lần trước. Hiển thị hết sẽ
        chôn vùi 10% thật sự cần xem — và người duyệt sẽ bắt đầu bấm duyệt cho
        xong thay vì thật sự kiểm.
        """
        qs = super().get_queryset(request)
        return qs.exclude(hanh_dong=IngestRecord.HanhDong.KHONG_DOI)

    @admin.display(description="Thay đổi")
    def hien_thi_diff(self, obj: IngestRecord) -> str:
        """Hiện giá trị cũ và mới cạnh nhau."""
        moi = obj.payload
        mo_ta = (
            f"{moi.get('ma_truong', '?')} · {moi.get('ten_nganh', '?')} · "
            f"{moi.get('nam', '?')}"
        )

        if obj.gia_tri_cu is None:
            return format_html(
                '<div>{}</div><div style="color:#2d7a4f">+ {} điểm</div>',
                mo_ta,
                moi.get("diem", "?"),
            )

        return format_html(
            '<div>{}</div>'
            '<div><span style="color:#b3541e;text-decoration:line-through">{}</span>'
            ' → <strong style="color:#2d7a4f">{}</strong></div>',
            mo_ta,
            obj.gia_tri_cu.get("diem", "?"),
            moi.get("diem", "?"),
        )

    @admin.display(description="Cảnh báo")
    def hien_thi_canh_bao(self, obj: IngestRecord) -> str:
        if not obj.canh_bao:
            return "—"
        muc = "".join(f"<li>{cb}</li>" for cb in obj.canh_bao)
        return mark_safe(
            f'<ul style="margin:0;padding-left:1.2em;color:#b3541e">{muc}</ul>'
        )


@admin.register(IngestJob)
class IngestJobAdmin(admin.ModelAdmin):
    """Lô dữ liệu chờ duyệt."""

    list_display = (
        "id",
        "data_type",
        "source",
        "hien_thi_trang_thai",
        "so_ban_ghi",
        "hien_thi_canh_bao",
        "created_at",
    )
    list_filter = ("status", "data_type", "created_at")
    search_fields = ("source",)
    readonly_fields = (
        "data_type",
        "source",
        "so_ban_ghi",
        "so_canh_bao",
        "hien_thi_canh_bao_lo",
        "created_at",
        "reviewed_at",
        "reviewed_by",
    )
    inlines = (IngestRecordInline,)
    actions = ("duyet_lo", "tu_choi_lo")
    date_hierarchy = "created_at"

    fieldsets = (
        (None, {"fields": ("data_type", "source", "status", "so_ban_ghi")}),
        (
            "Cảnh báo",
            {
                "fields": ("so_canh_bao", "hien_thi_canh_bao_lo"),
                "description": (
                    "Cảnh báo KHÔNG có nghĩa dữ liệu chắc chắn sai — hệ thống "
                    "không tự biết điều đó. Chúng chỉ ra chỗ đáng ngờ để bạn đối "
                    "chiếu với nguồn gốc trước khi duyệt."
                ),
            },
        ),
        ("Duyệt", {"fields": ("reviewed_at", "reviewed_by")}),
    )

    @admin.display(description="Trạng thái", ordering="status")
    def hien_thi_trang_thai(self, obj: IngestJob) -> str:
        mau = {
            IngestJob.TrangThai.CHO_DUYET: "#b3541e",
            IngestJob.TrangThai.DA_DUYET: "#2d7a4f",
            IngestJob.TrangThai.TU_CHOI: "#999",
            IngestJob.TrangThai.LOI: "#c0392b",
        }.get(obj.status, "#000")
        return format_html(
            '<strong style="color:{}">{}</strong>', mau, obj.get_status_display()
        )

    @admin.display(description="Cảnh báo", ordering="so_canh_bao")
    def hien_thi_canh_bao(self, obj: IngestJob) -> str:
        if obj.so_canh_bao == 0:
            return format_html('<span style="color:#2d7a4f">0</span>')
        return format_html(
            '<strong style="color:#b3541e">{}</strong>', obj.so_canh_bao
        )

    @admin.display(description="Chi tiết cảnh báo")
    def hien_thi_canh_bao_lo(self, obj: IngestJob) -> str:
        if not obj.canh_bao:
            return "Không có cảnh báo nào."
        muc = "".join(f"<li>{cb}</li>" for cb in obj.canh_bao[:50])
        them = (
            f"<li><em>… và {len(obj.canh_bao) - 50} cảnh báo khác</em></li>"
            if len(obj.canh_bao) > 50
            else ""
        )
        return mark_safe(f'<ul style="color:#b3541e">{muc}{them}</ul>')

    @admin.action(description="✓ Duyệt lô — ghi vào dữ liệu chính thức")
    def duyet_lo(self, request: HttpRequest, queryset: QuerySet) -> None:
        """Duyệt lô và ghi vào bảng production.

        ⚠️ Hành động này đưa dữ liệu RA CÔNG KHAI trên website.

        Trước khi duyệt, hãy kiểm ít nhất:
          1. Số bản ghi có hợp lý không (một trường thường 20–60 ngành)
          2. Các cảnh báo đã đối chiếu với nguồn gốc chưa
          3. Vài mức điểm ngẫu nhiên có khớp công bố của trường không
        """
        so_lo = 0
        for job in queryset.filter(status=IngestJob.TrangThai.CHO_DUYET):
            # TODO(Sprint 1): ghi IngestRecord vào bảng BenchmarkScore ở đây,
            # đặt verified_at = now(), rồi xoá cache Redis và gọi revalidate.
            job.status = IngestJob.TrangThai.DA_DUYET
            job.reviewed_at = timezone.now()
            job.reviewed_by = request.user
            job.save(update_fields=["status", "reviewed_at", "reviewed_by"])
            so_lo += 1

        self.message_user(request, f"Đã duyệt {so_lo} lô.", messages.SUCCESS)

    @admin.action(description="✗ Từ chối lô — parser bóc sai")
    def tu_choi_lo(self, request: HttpRequest, queryset: QuerySet) -> None:
        """Từ chối lô.

        Dùng khi phát hiện parser bóc sai. Sau khi từ chối, hãy sửa
        config/targets.yaml của crawler tương ứng rồi chạy lại --dry-run.
        """
        so_lo = queryset.filter(status=IngestJob.TrangThai.CHO_DUYET).update(
            status=IngestJob.TrangThai.TU_CHOI,
            reviewed_at=timezone.now(),
            reviewed_by=request.user,
        )
        self.message_user(
            request,
            f"Đã từ chối {so_lo} lô. Nhớ sửa cấu hình crawler trước khi chạy lại.",
            messages.WARNING,
        )

    def has_add_permission(self, request: HttpRequest) -> bool:
        """Không cho tạo lô bằng tay — lô chỉ đến từ crawler qua Ingest API."""
        return False
