"""Ingest API — điểm vào duy nhất để crawler đưa dữ liệu vào hệ thống.

⚠️ Đây là ranh giới bảo vệ dữ liệu production. Không có đường nào khác từ
tools/ vào database.
"""

from __future__ import annotations

import logging
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import transaction
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from apps.admissions.models import BenchmarkScore
from apps.catalog.models import AdmissionMethod, SubjectCombo, University, UniversityMajor
from apps.ingest.models import IngestJob, IngestRecord
from shared.constants import NAM_MAX, NAM_MIN, NGUONG_CANH_BAO_NHAY_DIEM

logger = logging.getLogger(__name__)


def _xac_thuc(request: Request) -> bool:
    """Kiểm tra token của crawler.

    Dùng token dùng chung thay vì tài khoản người dùng vì crawler chạy tự động,
    không có phiên đăng nhập. Token nằm trong .env, cùng giá trị mà tools/ đọc.
    """
    token_can = settings.CRAWLER_INGEST_TOKEN
    if not token_can:
        # Local chưa đặt token thì cho qua để dev chạy được ngay.
        # Production BẮT BUỘC phải đặt.
        return True

    header = request.headers.get("Authorization", "")
    return header == f"Bearer {token_can}"


def _kiem_tra_diem_chuan(rec: dict, cu: BenchmarkScore | None) -> list[str]:
    """Phát hiện dấu hiệu bất thường trong một bản ghi điểm chuẩn.

    Mục tiêu KHÔNG phải chặn dữ liệu sai — không thể tự động biết điều đó. Mục
    tiêu là hướng sự chú ý của người duyệt vào đúng chỗ đáng ngờ, vì họ không
    thể soi kỹ cả nghìn dòng.
    """
    canh_bao: list[str] = []

    try:
        diem = Decimal(str(rec.get("diem", "")))
    except (InvalidOperation, TypeError):
        return [f"Điểm không đọc được: {rec.get('diem')!r}"]

    nam = rec.get("nam")
    if not isinstance(nam, int) or not (NAM_MIN <= nam <= NAM_MAX):
        canh_bao.append(f"Năm bất thường: {nam!r}")

    if diem <= 0:
        canh_bao.append(f"Điểm ≤ 0: {diem}")

    # So với năm trước: điểm chuẩn hiếm khi nhảy quá 3 điểm giữa hai năm liền kề.
    # Nhảy mạnh gần như luôn là parser bóc nhầm cột (vd lấy nhầm cột chỉ tiêu).
    if cu is not None:
        chenh = abs(diem - cu.score)
        if chenh > NGUONG_CANH_BAO_NHAY_DIEM:
            canh_bao.append(
                f"Điểm nhảy {chenh:.2f} so với bản ghi hiện có "
                f"({cu.score} → {diem}) — kiểm tra xem có bóc nhầm cột không"
            )

    if not rec.get("nguon_url"):
        canh_bao.append("Thiếu nguồn URL — bắt buộc phải có để truy vết")

    return canh_bao


@api_view(["POST"])
@permission_classes([AllowAny])  # Xác thực bằng token riêng, xem _xac_thuc()
def nhan_du_lieu(request: Request, data_type: str) -> Response:
    """Nhận một lô dữ liệu từ crawler.

    Body:
        {
          "source": "crawl-diem-chuan/hust",
          "dry_run": false,
          "records": [ {...}, ... ]
        }

    `dry_run=true` chỉ kiểm tra và trả cảnh báo, KHÔNG tạo job, không ghi gì.
    Luôn chạy dry-run trước khi chạy thật với một trường mới.
    """
    if not _xac_thuc(request):
        return Response(
            {"detail": "Token không hợp lệ"}, status=status.HTTP_401_UNAUTHORIZED
        )

    source = request.data.get("source", "")
    dry_run = bool(request.data.get("dry_run", False))
    records = request.data.get("records", [])

    if not isinstance(records, list) or not records:
        return Response(
            {"detail": "Trường 'records' phải là mảng không rỗng"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if data_type != "diem-chuan":
        # Các loại dữ liệu khác sẽ bổ sung ở Sprint 2 (xem lộ trình mục 14).
        return Response(
            {"detail": f"Chưa hỗ trợ loại dữ liệu '{data_type}'"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    ket_qua = _xu_ly_diem_chuan(records, source, dry_run)
    return Response(ket_qua, status=status.HTTP_200_OK)


@transaction.atomic
def _xu_ly_diem_chuan(records: list[dict], source: str, dry_run: bool) -> dict:
    """Kiểm tra và đưa lô điểm chuẩn vào hàng đợi chờ duyệt.

    Chạy trong transaction: hoặc cả lô vào được, hoặc không gì cả. Lô vào một
    nửa sẽ khiến người duyệt thấy dữ liệu không nhất quán và rất khó lần ra.
    """
    canh_bao_lo: list[str] = []
    da_chuan_bi: list[tuple[dict, BenchmarkScore | None, list[str]]] = []

    so_moi = so_doi = 0

    for rec in records:
        # Tìm bản ghi production tương ứng để so sánh.
        # Khoá đối chiếu: mã trường + mã ngành + năm + phương thức + tổ hợp.
        cu: BenchmarkScore | None = None
        try:
            um = UniversityMajor.objects.filter(
                university__code=rec.get("ma_truong"),
                major__code=rec.get("ma_nganh"),
                program_type=rec.get("he_dao_tao", ""),
                campus=rec.get("co_so", ""),
            ).first()

            if um is not None:
                cu = BenchmarkScore.objects.filter(
                    university_major=um,
                    year=rec.get("nam"),
                    method__code=rec.get("phuong_thuc"),
                    combo__code=rec.get("to_hop") or None,
                ).first()
        except Exception as exc:
            canh_bao_lo.append(f"Lỗi khi đối chiếu bản ghi: {exc}")

        cb = _kiem_tra_diem_chuan(rec, cu)

        if cu is None:
            hanh_dong = IngestRecord.HanhDong.THEM_MOI
            so_moi += 1
        elif str(cu.score) != str(rec.get("diem")):
            hanh_dong = IngestRecord.HanhDong.CAP_NHAT
            so_doi += 1
        else:
            hanh_dong = IngestRecord.HanhDong.KHONG_DOI

        da_chuan_bi.append((rec, cu, cb))
        canh_bao_lo.extend(cb)

        if not dry_run:
            pass  # Ghi ở vòng dưới, sau khi đã tạo job

    if dry_run:
        logger.info("[DRY-RUN] %s: %d bản ghi, %d cảnh báo", source, len(records), len(canh_bao_lo))
        return {
            "job_id": "",
            "received": len(records),
            "created": so_moi,
            "changed": so_doi,
            "warnings": canh_bao_lo[:50],
        }

    job = IngestJob.objects.create(
        data_type="diem-chuan",
        source=source,
        so_ban_ghi=len(records),
        so_canh_bao=len(canh_bao_lo),
        canh_bao=canh_bao_lo[:200],
    )

    IngestRecord.objects.bulk_create(
        [
            IngestRecord(
                job=job,
                payload=rec,
                hanh_dong=(
                    IngestRecord.HanhDong.THEM_MOI
                    if cu is None
                    else (
                        IngestRecord.HanhDong.CAP_NHAT
                        if str(cu.score) != str(rec.get("diem"))
                        else IngestRecord.HanhDong.KHONG_DOI
                    )
                ),
                gia_tri_cu=({"diem": str(cu.score), "ghi_chu": cu.note} if cu else None),
                canh_bao=cb,
            )
            for rec, cu, cb in da_chuan_bi
        ]
    )

    logger.info(
        "Nhận lô %s: %d bản ghi (mới %d, đổi %d), %d cảnh báo → job #%d",
        source, len(records), so_moi, so_doi, len(canh_bao_lo), job.id,
    )

    return {
        "job_id": str(job.id),
        "received": len(records),
        "created": so_moi,
        "changed": so_doi,
        "warnings": canh_bao_lo[:50],
    }
