"""Bảng định tuyến Django.

Django phục vụ HAI thứ, không phục vụ trang cho người dùng cuối:
  1. /admin/ — giao diện nhập liệu và duyệt dữ liệu
  2. /api/ingest/ — điểm vào duy nhất để crawler đưa dữ liệu vào hệ thống

Trang cho người dùng do Next.js render, lấy dữ liệu qua FastAPI.
"""

from django.contrib import admin
from django.urls import path

from apps.ingest.views import nhan_du_lieu

admin.site.site_header = "Tra cứu điểm thi — Quản trị dữ liệu"
admin.site.site_title = "Quản trị dữ liệu"
admin.site.index_title = "Dữ liệu tuyển sinh"

urlpatterns = [
    path("admin/", admin.site.urls),
    # <str:data_type> khớp tên project trong tools/: diem-chuan, de-an, truong...
    path("api/ingest/<str:data_type>/", nhan_du_lieu, name="ingest"),
]
