"""Nạp dữ liệu mẫu để chạy thử giao diện.

    python admin/manage.py seed_demo

⚠️ CHỈ DÙNG CHO MÔI TRƯỜNG PHÁT TRIỂN.
Đây là dữ liệu MINH HOẠ, không phải điểm chuẩn thật đã kiểm chứng. Điểm số chỉ
gần đúng với thực tế để giao diện trông hợp lý khi phát triển.

Dữ liệu thật đi theo đường: crawler → Ingest API → người duyệt → production.
Xem tools/crawl-diem-chuan.

Lệnh idempotent — chạy lại không tạo bản trùng.
"""

from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.admissions.models import BenchmarkScore
from apps.catalog.models import (
    AdmissionMethod,
    Major,
    MajorField,
    Province,
    SubjectCombo,
    University,
    UniversityMajor,
)
from shared.constants import LoaiTruong, PhuongThuc
from shared.slugify_vi import slugify_vi

# (mã, tên, tên ngắn, slug tỉnh, công lập, website, năm thành lập)
TRUONG = [
    ("BKA", "Đại học Bách khoa Hà Nội", "ĐH Bách khoa HN",
     "thanh-pho-ha-noi", True, "https://hust.edu.vn", 1956),
    ("QHI", "Trường Đại học Công nghệ - ĐHQG Hà Nội", "ĐH Công nghệ",
     "thanh-pho-ha-noi", True, "https://uet.vnu.edu.vn", 2004),
    ("KHA", "Trường Đại học Kinh tế Quốc dân", "ĐH Kinh tế Quốc dân",
     "thanh-pho-ha-noi", True, "https://neu.edu.vn", 1956),
    ("QSB", "Trường Đại học Bách khoa - ĐHQG TP.HCM", "ĐH Bách khoa TP.HCM",
     "thanh-pho-ho-chi-minh", True, "https://hcmut.edu.vn", 1957),
    ("QSX", "Trường Đại học Khoa học Xã hội và Nhân văn - ĐHQG TP.HCM", "ĐH KHXH&NV",
     "thanh-pho-ho-chi-minh", True, "https://hcmussh.edu.vn", 1957),
    ("DDK", "Trường Đại học Bách khoa - Đại học Đà Nẵng", "ĐH Bách khoa Đà Nẵng",
     "thanh-pho-da-nang", True, "https://dut.udn.vn", 1975),
]

# (mã nhóm ngành, tên nhóm)
NHOM_NGANH = [
    ("Máy tính và công nghệ thông tin",),
    ("Kỹ thuật",),
    ("Kinh doanh và quản lý",),
    ("Khoa học xã hội và nhân văn",),
]

# (mã ngành, tên ngành, tên nhóm ngành)
NGANH = [
    ("7480201", "Công nghệ thông tin", "Máy tính và công nghệ thông tin"),
    ("7480101", "Khoa học máy tính", "Máy tính và công nghệ thông tin"),
    ("7480104", "Trí tuệ nhân tạo", "Máy tính và công nghệ thông tin"),
    ("7520207", "Kỹ thuật điện tử - viễn thông", "Kỹ thuật"),
    ("7520201", "Kỹ thuật điện", "Kỹ thuật"),
    ("7520103", "Kỹ thuật cơ khí", "Kỹ thuật"),
    ("7340101", "Quản trị kinh doanh", "Kinh doanh và quản lý"),
    ("7340201", "Tài chính - Ngân hàng", "Kinh doanh và quản lý"),
    ("7310630", "Việt Nam học", "Khoa học xã hội và nhân văn"),
    ("7220201", "Ngôn ngữ Anh", "Khoa học xã hội và nhân văn"),
]

# (mã trường, mã ngành, hệ đào tạo, {năm: {tổ hợp: điểm}})
# Điểm gần đúng thực tế để giao diện trông hợp lý — KHÔNG phải dữ liệu chính thức.
DIEM_CHUAN = [
    ("BKA", "7480201", "", {
        2026: {"A00": "28.15", "A01": "27.95"},
        2025: {"A00": "28.53", "A01": "28.10"},
        2024: {"A00": "28.53", "A01": "28.20"},
    }),
    ("BKA", "7480104", "", {
        2026: {"A00": "28.45", "A01": "28.20"},
        2025: {"A00": "28.72", "A01": "28.44"},
    }),
    ("BKA", "7520207", "", {
        2026: {"A00": "26.80", "A01": "26.55"},
        2025: {"A00": "27.05", "A01": "26.88"},
    }),
    ("BKA", "7520103", "Chất lượng cao", {
        2026: {"A00": "24.50", "A01": "24.10"},
        2025: {"A00": "24.85", "A01": "24.40"},
    }),
    ("QHI", "7480101", "", {
        2026: {"A00": "27.25", "A01": "27.00"},
        2025: {"A00": "27.58", "A01": "27.25"},
    }),
    ("QHI", "7480201", "", {
        2026: {"A00": "26.90", "A01": "26.70"},
        2025: {"A00": "27.15", "A01": "26.95"},
    }),
    ("KHA", "7340101", "", {
        2026: {"A00": "26.75", "A01": "26.55", "D01": "26.40"},
        2025: {"A00": "26.90", "A01": "26.70", "D01": "26.55"},
    }),
    ("KHA", "7340201", "", {
        2026: {"A00": "26.55", "D01": "26.30"},
        2025: {"A00": "26.80", "D01": "26.50"},
    }),
    ("QSB", "7480201", "", {
        2026: {"A00": "27.30", "A01": "27.05"},
        2025: {"A00": "27.65", "A01": "27.40"},
    }),
    ("QSB", "7520201", "", {
        2026: {"A00": "25.40", "A01": "25.15"},
        2025: {"A00": "25.70", "A01": "25.45"},
    }),
    ("QSX", "7220201", "", {
        2026: {"D01": "25.80", "D14": "25.60"},
        2025: {"D01": "26.10", "D14": "25.90"},
    }),
    ("QSX", "7310630", "", {
        2026: {"C00": "24.20", "D01": "23.90"},
        2025: {"C00": "24.55", "D01": "24.20"},
    }),
    ("DDK", "7480201", "", {
        2026: {"A00": "24.80", "A01": "24.55"},
        2025: {"A00": "25.10", "A01": "24.85"},
    }),
    ("DDK", "7520103", "", {
        2026: {"A00": "22.40", "A01": "22.15"},
        2025: {"A00": "22.75", "A01": "22.50"},
    }),
]

MO_TA_MAU = (
    "{ten} là một trong những cơ sở đào tạo có uy tín tại {tinh}. "
    "Trang này tổng hợp điểm chuẩn trúng tuyển các ngành qua các năm, "
    "kèm nguồn công bố chính thức để bạn đối chiếu.\n\n"
    "*Đây là nội dung mẫu dùng cho môi trường phát triển.*"
)


class Command(BaseCommand):
    help = "Nạp dữ liệu mẫu (trường, ngành, điểm chuẩn) để chạy thử giao diện"

    @transaction.atomic
    def handle(self, *args, **options):
        if not Province.objects.exists():
            self.stderr.write(
                self.style.ERROR(
                    "Chưa có dữ liệu tỉnh. Chạy trước: "
                    "python admin/manage.py seed_danh_muc"
                )
            )
            return

        self.stdout.write("Nạp dữ liệu mẫu...\n")

        nhom = self._nap_nhom_nganh()
        nganh = self._nap_nganh(nhom)
        truong = self._nap_truong()
        so_um = self._nap_truong_nganh(truong, nganh)
        so_dc = self._nap_diem_chuan(truong, nganh)

        self.stdout.write(
            self.style.SUCCESS(
                f"\nXong: {len(truong)} trường · {len(nganh)} ngành · "
                f"{so_um} ngành-tại-trường · {so_dc} mức điểm chuẩn"
            )
        )
        self.stdout.write(
            self.style.WARNING(
                "\n⚠️  Đây là dữ liệu MINH HOẠ, không phải điểm chuẩn chính thức.\n"
            )
        )
        self.stdout.write(
            "Xem thử tại: http://localhost:3000/dai-hoc/dai-hoc-bach-khoa-ha-noi/diem-chuan\n"
        )

    def _nap_nhom_nganh(self) -> dict[str, MajorField]:
        kq = {}
        for (ten,) in NHOM_NGANH:
            obj, _ = MajorField.objects.get_or_create(
                slug=slugify_vi(ten), defaults={"name": ten}
            )
            kq[ten] = obj
        self.stdout.write(f"  Nhóm ngành: {len(kq)}")
        return kq

    def _nap_nganh(self, nhom: dict) -> dict[str, Major]:
        kq = {}
        for ma, ten, ten_nhom in NGANH:
            obj, _ = Major.objects.get_or_create(
                code=ma,
                defaults={
                    "name": ten,
                    "slug": slugify_vi(ten),
                    "field": nhom[ten_nhom],
                    "description_md": (
                        f"Ngành **{ten}** (mã {ma}). "
                        "Nội dung mô tả ngành sẽ được bổ sung."
                    ),
                },
            )
            kq[ma] = obj
        self.stdout.write(f"  Ngành: {len(kq)}")
        return kq

    def _nap_truong(self) -> dict[str, University]:
        kq = {}
        for ma, ten, ten_ngan, slug_tinh, cong_lap, web, nam in TRUONG:
            tinh = Province.objects.filter(slug=slug_tinh).first()
            if tinh is None:
                self.stdout.write(
                    self.style.WARNING(f"  ⚠️  Bỏ qua {ma}: không có tỉnh '{slug_tinh}'")
                )
                continue
            obj, _ = University.objects.get_or_create(
                code=ma,
                defaults={
                    "name": ten,
                    "short_name": ten_ngan,
                    "slug": slugify_vi(ten),
                    "province": tinh,
                    "type": LoaiTruong.DAI_HOC,
                    "is_public": cong_lap,
                    "website": web,
                    "founded_year": nam,
                    "description_md": MO_TA_MAU.format(ten=ten, tinh=tinh.name),
                },
            )
            kq[ma] = obj
        self.stdout.write(f"  Trường: {len(kq)}")
        return kq

    def _nap_truong_nganh(self, truong: dict, nganh: dict) -> int:
        dem = 0
        for ma_truong, ma_nganh, he, _ in DIEM_CHUAN:
            if ma_truong not in truong or ma_nganh not in nganh:
                continue
            _, moi = UniversityMajor.objects.get_or_create(
                university=truong[ma_truong],
                major=nganh[ma_nganh],
                campus="",
                program_type=he,
            )
            dem += 1
        self.stdout.write(f"  Ngành tại trường: {dem}")
        return dem

    def _nap_diem_chuan(self, truong: dict, nganh: dict) -> int:
        """Nạp điểm chuẩn và ĐÁNH DẤU ĐÃ DUYỆT.

        Dữ liệu mẫu được set verified_at ngay để giao diện có thứ hiển thị.
        Dữ liệu thật từ crawler LUÔN bắt đầu với verified_at = NULL và phải
        qua người duyệt — xem apps/ingest.
        """
        pt = AdmissionMethod.objects.filter(code=PhuongThuc.THPT).first()
        if pt is None:
            self.stderr.write(self.style.ERROR("Chưa có phương thức THPT — chạy seed_danh_muc"))
            return 0

        dem = 0
        gio = timezone.now()

        for ma_truong, ma_nganh, he, theo_nam in DIEM_CHUAN:
            if ma_truong not in truong or ma_nganh not in nganh:
                continue

            um = UniversityMajor.objects.filter(
                university=truong[ma_truong],
                major=nganh[ma_nganh],
                program_type=he,
                campus="",
            ).first()
            if um is None:
                continue

            for nam, theo_to_hop in theo_nam.items():
                for ma_th, diem in theo_to_hop.items():
                    th = SubjectCombo.objects.filter(code=ma_th).first()
                    if th is None:
                        continue

                    _, moi = BenchmarkScore.objects.get_or_create(
                        university_major=um,
                        year=nam,
                        method=pt,
                        combo=th,
                        defaults={
                            "score": Decimal(diem),
                            "source_url": truong[ma_truong].website or "https://example.edu.vn",
                            "note": "",
                            "verified_at": gio,
                        },
                    )
                    dem += 1 if moi else 0

        self.stdout.write(f"  Điểm chuẩn: {dem} bản ghi mới")
        return dem
