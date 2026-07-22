"""Nạp dữ liệu danh mục nền: 34 tỉnh, tổ hợp môn, phương thức xét tuyển.

Chạy MỘT LẦN sau migration đầu tiên:
    python admin/manage.py seed_danh_muc

Lệnh idempotent — chạy lại nhiều lần không tạo bản ghi trùng, nên an toàn khi
gọi lại sau lúc thêm dữ liệu mới vào file này.
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import AdmissionMethod, Province, ProvinceAlias, SubjectCombo
from shared.constants import THANG_DIEM, PhuongThuc, TEN_PHUONG_THUC
from shared.slugify_vi import slugify_vi

# =============================================================================
# 34 tỉnh/thành sau sáp nhập ngày 01/07/2025
# =============================================================================
# Trước sáp nhập là 63. Dữ liệu điểm chuẩn lịch sử vẫn gắn với tên tỉnh cũ, nên
# phải nạp cả bảng ánh xạ ở dưới để redirect 301 và tra cứu lịch sử vẫn chạy.

TINH_THANH = [
    ("Thành phố Hà Nội", "01"),
    ("Thành phố Hồ Chí Minh", "79"),
    ("Thành phố Hải Phòng", "31"),
    ("Thành phố Đà Nẵng", "48"),
    ("Thành phố Cần Thơ", "92"),
    ("Thành phố Huế", "46"),
    ("Tỉnh Tuyên Quang", "08"),
    ("Tỉnh Lào Cai", "10"),
    ("Tỉnh Thái Nguyên", "19"),
    ("Tỉnh Phú Thọ", "25"),
    ("Tỉnh Bắc Ninh", "27"),
    ("Tỉnh Hưng Yên", "33"),
    ("Tỉnh Ninh Bình", "37"),
    ("Tỉnh Quảng Trị", "45"),
    ("Tỉnh Quảng Ngãi", "51"),
    ("Tỉnh Gia Lai", "64"),
    ("Tỉnh Khánh Hòa", "56"),
    ("Tỉnh Lâm Đồng", "68"),
    ("Tỉnh Đắk Lắk", "66"),
    ("Tỉnh Đồng Nai", "75"),
    ("Tỉnh Tây Ninh", "72"),
    ("Tỉnh Vĩnh Long", "86"),
    ("Tỉnh Đồng Tháp", "87"),
    ("Tỉnh Cà Mau", "96"),
    ("Tỉnh An Giang", "89"),
    ("Tỉnh Điện Biên", "11"),
    ("Tỉnh Lai Châu", "12"),
    ("Tỉnh Sơn La", "14"),
    ("Tỉnh Lạng Sơn", "20"),
    ("Tỉnh Quảng Ninh", "22"),
    ("Tỉnh Thanh Hóa", "38"),
    ("Tỉnh Nghệ An", "40"),
    ("Tỉnh Hà Tĩnh", "42"),
    ("Tỉnh Cao Bằng", "04"),
]

# Slug cũ → slug tỉnh hiện tại.
# Gồm cả tỉnh đã sáp nhập lẫn các cách viết người dùng hay gõ.
ANH_XA_TINH_CU = {
    # Cách viết khác của cùng một tỉnh
    "tp-hcm": "thanh-pho-ho-chi-minh",
    "ho-chi-minh": "thanh-pho-ho-chi-minh",
    "sai-gon": "thanh-pho-ho-chi-minh",
    "ha-noi": "thanh-pho-ha-noi",
    "da-nang": "thanh-pho-da-nang",
    "hai-phong": "thanh-pho-hai-phong",
    "can-tho": "thanh-pho-can-tho",
    # Tỉnh đã sáp nhập (mẫu — bổ sung đầy đủ khi có danh sách chính thức)
    "ha-tay": "thanh-pho-ha-noi",
    "thua-thien-hue": "thanh-pho-hue",
    "ba-ria-vung-tau": "thanh-pho-ho-chi-minh",
    "binh-duong": "thanh-pho-ho-chi-minh",
    "ha-nam": "tinh-ninh-binh",
    "nam-dinh": "tinh-ninh-binh",
    "vinh-phuc": "tinh-phu-tho",
    "hoa-binh": "tinh-phu-tho",
    "bac-giang": "tinh-bac-ninh",
    "hai-duong": "thanh-pho-hai-phong",
    "thai-binh": "tinh-hung-yen",
    "yen-bai": "tinh-lao-cai",
    "ha-giang": "tinh-tuyen-quang",
    "bac-kan": "tinh-thai-nguyen",
    "quang-nam": "thanh-pho-da-nang",
    "kon-tum": "tinh-quang-ngai",
    "binh-dinh": "tinh-gia-lai",
    "phu-yen": "tinh-dak-lak",
    "ninh-thuan": "tinh-khanh-hoa",
    "binh-thuan": "tinh-lam-dong",
    "dak-nong": "tinh-lam-dong",
    "binh-phuoc": "tinh-dong-nai",
    "long-an": "tinh-tay-ninh",
    "ben-tre": "tinh-vinh-long",
    "tra-vinh": "tinh-vinh-long",
    "tien-giang": "tinh-dong-thap",
    "bac-lieu": "tinh-ca-mau",
    "soc-trang": "thanh-pho-can-tho",
    "hau-giang": "thanh-pho-can-tho",
    "kien-giang": "tinh-an-giang",
}

# Tổ hợp môn phổ biến nhất. Bộ đầy đủ (~40) bổ sung dần qua Django Admin.
TO_HOP = {
    "A00": ["toan", "vat-li", "hoa-hoc"],
    "A01": ["toan", "vat-li", "tieng-anh"],
    "A02": ["toan", "vat-li", "sinh-hoc"],
    "B00": ["toan", "hoa-hoc", "sinh-hoc"],
    "B08": ["toan", "sinh-hoc", "tieng-anh"],
    "C00": ["ngu-van", "lich-su", "dia-li"],
    "C03": ["ngu-van", "toan", "lich-su"],
    "C14": ["ngu-van", "toan", "gdkt-pl"],
    "D01": ["toan", "ngu-van", "tieng-anh"],
    "D07": ["toan", "hoa-hoc", "tieng-anh"],
    "D14": ["ngu-van", "lich-su", "tieng-anh"],
    "D15": ["ngu-van", "dia-li", "tieng-anh"],
}


class Command(BaseCommand):
    help = "Nạp danh mục nền: tỉnh/thành, tổ hợp môn, phương thức xét tuyển"

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Nạp danh mục nền...\n")

        so_tinh = self._nap_tinh()
        so_alias = self._nap_alias_tinh()
        so_to_hop = self._nap_to_hop()
        so_pt = self._nap_phuong_thuc()

        self.stdout.write(
            self.style.SUCCESS(
                f"\nXong: {so_tinh} tỉnh · {so_alias} ánh xạ tỉnh cũ · "
                f"{so_to_hop} tổ hợp · {so_pt} phương thức"
            )
        )
        self.stdout.write(
            "\nBước tiếp theo: nhập trường và ngành qua /admin, "
            "hoặc chạy crawler trong tools/crawl-diem-chuan.\n"
        )

    def _nap_tinh(self) -> int:
        dem = 0
        for ten, ma in TINH_THANH:
            _, moi = Province.objects.get_or_create(
                slug=slugify_vi(ten),
                defaults={"name": ten, "code": ma, "is_active": True},
            )
            dem += 1 if moi else 0
        self.stdout.write(f"  Tỉnh/thành: {dem} mới, {len(TINH_THANH)} tổng")
        return len(TINH_THANH)

    def _nap_alias_tinh(self) -> int:
        """Nạp ánh xạ slug cũ → tỉnh hiện tại.

        Đây là chi tiết mà đối thủ đang bỏ lỡ: sau sáp nhập, hàng loạt URL chứa
        tên tỉnh cũ vẫn có người tìm và vẫn còn backlink trỏ tới. Có bảng này thì
        traffic đó được giữ lại thay vì rơi vào trang 404.
        """
        dem = 0
        for slug_cu, slug_moi in ANH_XA_TINH_CU.items():
            tinh = Province.objects.filter(slug=slug_moi).first()
            if tinh is None:
                self.stdout.write(
                    self.style.WARNING(f"  ⚠️  Bỏ qua '{slug_cu}': chưa có '{slug_moi}'")
                )
                continue
            _, moi = ProvinceAlias.objects.get_or_create(
                old_slug=slug_cu, defaults={"province": tinh}
            )
            dem += 1 if moi else 0
        self.stdout.write(f"  Ánh xạ tỉnh cũ: {dem} mới, {len(ANH_XA_TINH_CU)} tổng")
        return len(ANH_XA_TINH_CU)

    def _nap_to_hop(self) -> int:
        for ma, mon in TO_HOP.items():
            SubjectCombo.objects.get_or_create(
                code=ma, defaults={"slug": ma.lower(), "subjects": mon}
            )
        self.stdout.write(f"  Tổ hợp môn: {len(TO_HOP)}")
        return len(TO_HOP)

    def _nap_phuong_thuc(self) -> int:
        """Nạp phương thức xét tuyển kèm THANG ĐIỂM.

        ⚠️ max_score là giá trị quan trọng nhất ở đây. Frontend dùng nó để hiển
        thị điểm đúng ngữ cảnh — nhập sai sẽ khiến thí sinh hiểu nhầm nghiêm
        trọng về độ khó của ngành.
        """
        for ma, ten in TEN_PHUONG_THUC.items():
            AdmissionMethod.objects.get_or_create(
                code=ma,
                defaults={
                    "name": ten,
                    "slug": slugify_vi(ten),
                    # Phương thức không có thang cố định (tuyển thẳng, kết hợp)
                    # mặc định 30 — nhưng nên chỉnh tay trong Admin cho đúng.
                    "max_score": THANG_DIEM.get(ma, 30),
                },
            )
        self.stdout.write(f"  Phương thức xét tuyển: {len(TEN_PHUONG_THUC)}")
        return len(TEN_PHUONG_THUC)
