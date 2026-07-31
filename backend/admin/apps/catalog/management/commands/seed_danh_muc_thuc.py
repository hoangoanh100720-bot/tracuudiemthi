"""Nạp danh mục nền THẬT từ file JSON do tools/fetch-danh-muc sinh ra.

    python admin/manage.py seed_danh_muc_thuc            # nạp tất cả
    python admin/manage.py seed_danh_muc_thuc --chi truong
    python admin/manage.py seed_danh_muc_thuc --thu      # chỉ báo cáo, không ghi

KHÁC GÌ `seed_demo`
`seed_demo` tạo 6 trường và điểm chuẩn BỊA để chạy thử giao diện. Lệnh này nạp
danh mục thật: 405 cơ sở đào tạo từ cổng Bộ GD&ĐT, ~380 ngành theo Thông tư
09/2022, ~230 tổ hợp môn. Không nạp điểm chuẩn — điểm đi qua hàng đợi ingest.

LUỒNG DỮ LIỆU
    tools/fetch-danh-muc/run.py  →  apps/catalog/data/*.json  →  lệnh này  →  DB

File JSON nằm trong git, nên `git diff` chính là bước kiểm duyệt: mỗi lần cập
nhật đều thấy rõ trường nào được thêm, ngành nào đổi tên.

Lệnh idempotent — chạy lại nhiều lần không tạo bản ghi trùng.
"""

from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.catalog.models import (
    Major,
    MajorField,
    Province,
    ProvinceAlias,
    SubjectCombo,
    University,
)
from shared.constants import TAT_CA_MON, LoaiTruong
from shared.slugify_vi import slugify_vi

THU_MUC_DATA = Path(__file__).resolve().parents[2] / "data"

# Suy loại cơ sở đào tạo từ tên. Xét theo thứ tự — "TRƯỜNG CAO ĐẲNG SƯ PHẠM
# TRUNG ƯƠNG" phải ra cao đẳng chứ không phải đại học.
DAU_HIEU_LOAI = (
    ("cao đẳng", LoaiTruong.CAO_DANG),
    ("học viện", LoaiTruong.HOC_VIEN),
    ("đại học", LoaiTruong.DAI_HOC),
)


class Command(BaseCommand):
    help = "Nạp danh mục nền thật (trường, ngành, tổ hợp) từ apps/catalog/data/*.json"

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--chi",
            choices=["truong", "nganh", "to-hop"],
            help="Chỉ nạp một loại. Mặc định nạp tất cả.",
        )
        parser.add_argument(
            "--thu",
            action="store_true",
            help="Chỉ báo cáo sẽ thay đổi gì, KHÔNG ghi vào database",
        )

    def handle(self, *args, **options) -> None:
        chi = options.get("chi")
        thu = options.get("thu", False)

        if thu:
            self.stdout.write(self.style.WARNING("CHẾ ĐỘ THỬ — không ghi gì vào DB\n"))

        # Một transaction cho cả lệnh: nạp được một nửa rồi hỏng sẽ để lại
        # database ở trạng thái không ai biết đang thiếu gì.
        try:
            with transaction.atomic():
                if chi in (None, "nganh"):
                    self._nap_nganh()
                if chi in (None, "to-hop"):
                    self._nap_to_hop()
                if chi in (None, "truong"):
                    self._nap_truong()

                if thu:
                    raise _ChayThu()
        except _ChayThu:
            self.stdout.write(self.style.WARNING("\nĐã hoàn tác — chế độ thử."))
            return

        self.stdout.write(self.style.SUCCESS("\nXong."))

    # -------------------------------------------------------------- tiện ích

    def _doc(self, ten_file: str) -> list[dict]:
        duong_dan = THU_MUC_DATA / ten_file
        if not duong_dan.exists():
            raise CommandError(
                f"Thiếu {duong_dan}.\n"
                f"Sinh file này trước bằng:\n"
                f"    cd tools/fetch-danh-muc && python run.py --all"
            )

        goi = json.loads(duong_dan.read_text(encoding="utf-8"))
        meta = goi.get("_meta", {})
        self.stdout.write(
            f"  {ten_file}: {len(goi['data'])} bản ghi "
            f"(sinh ngày {meta.get('sinh_ngay', '?')})"
        )
        return goi["data"]

    # ---------------------------------------------------------------- ngành

    def _nap_nganh(self) -> None:
        self.stdout.write(self.style.MIGRATE_HEADING("Ngành đào tạo"))

        linh_vuc = self._doc("linh_vuc_nganh.json")
        nganh = self._doc("nganh.json")

        # Khoá tra nhóm ngành là MÃ cấp II ('48'), không phải tên — tên có thể
        # được biên tập lại mà không phá liên kết.
        theo_ma: dict[str, MajorField] = {}
        moi_lv = 0
        for lv in linh_vuc:
            obj, tao_moi = MajorField.objects.get_or_create(
                slug=slugify_vi(lv["ten"]),
                defaults={"name": lv["ten"]},
            )
            theo_ma[lv["ma"]] = obj
            moi_lv += tao_moi

        moi = cap_nhat = 0
        for n in nganh:
            nhom = theo_ma.get(n["ma_linh_vuc"])
            if nhom is None:
                self.stdout.write(
                    self.style.WARNING(
                        f"    ⚠️  Bỏ qua {n['ma']} ({n['ten']}): "
                        f"không có lĩnh vực {n['ma_linh_vuc']}"
                    )
                )
                continue

            obj, tao_moi = Major.objects.update_or_create(
                code=n["ma"],
                defaults={
                    "name": n["ten"],
                    "slug": self._slug_duy_nhat(Major, n["ten"], n["ma"]),
                    "field": nhom,
                },
            )
            moi += tao_moi
            cap_nhat += not tao_moi

        self.stdout.write(
            f"  → {moi_lv} lĩnh vực mới, {moi} ngành mới, {cap_nhat} ngành cập nhật"
        )

    # -------------------------------------------------------------- tổ hợp

    def _nap_to_hop(self) -> None:
        self.stdout.write(self.style.MIGRATE_HEADING("Tổ hợp môn"))
        to_hop = self._doc("to_hop.json")

        moi = cap_nhat = 0
        ma_la: dict[str, list[str]] = {}

        for t in to_hop:
            # Mã môn lạ = nguồn hoặc parser sai. Nạp vào sẽ tạo tổ hợp mà công
            # cụ tính điểm xét tuyển không hiểu, và lỗi chỉ lộ ra khi có người
            # dùng thật — chặn ngay tại đây.
            la = [m for m in t["mon"] if m not in TAT_CA_MON]
            if la:
                for m in la:
                    ma_la.setdefault(m, []).append(t["ma"])
                continue

            _, tao_moi = SubjectCombo.objects.update_or_create(
                code=t["ma"],
                defaults={"slug": t["ma"].lower(), "subjects": t["mon"]},
            )
            moi += tao_moi
            cap_nhat += not tao_moi

        self.stdout.write(f"  → {moi} tổ hợp mới, {cap_nhat} cập nhật")

        if ma_la:
            self.stdout.write(
                self.style.ERROR(
                    f"  ✗ {len(ma_la)} mã môn không có trong shared.constants.TAT_CA_MON "
                    f"— đã bỏ qua các tổ hợp liên quan:\n"
                    + "\n".join(
                        f"      {m}: {', '.join(th[:6])}" for m, th in sorted(ma_la.items())
                    )
                )
            )

    # --------------------------------------------------------------- trường

    def _nap_truong(self) -> None:
        self.stdout.write(self.style.MIGRATE_HEADING("Cơ sở đào tạo"))
        truong = self._doc("truong.json")

        tra_tinh = self._bang_tra_tinh()

        moi = cap_nhat = bo_qua = 0
        chua_ro_tinh: list[str] = []

        for t in truong:
            tinh = tra_tinh.get(slugify_vi(t["dia_diem_tho"]))
            if tinh is None:
                # KHÔNG đặt tỉnh mặc định. `universities.province` là NOT NULL
                # + PROTECT, và gán sai tỉnh sẽ sinh URL sai — sửa sau khi
                # Google đã index đồng nghĩa với mất thứ hạng trang đó.
                chua_ro_tinh.append(f"{t['ma']} ({t['dia_diem_tho']!r})")
                bo_qua += 1
                continue

            ten = t.get("ten_hien_thi") or t["ten"]
            _, tao_moi = University.objects.update_or_create(
                code=t["ma"],
                defaults={
                    "name": ten,
                    "slug": self._slug_duy_nhat(University, ten, t["ma"]),
                    "province": tinh,
                    "type": self._suy_loai(ten),
                    "website": self._chuan_hoa_url(t.get("website", "")),
                    # Cắt theo max_length của cột — nguồn thỉnh thoảng trả
                    # chuỗi dài bất thường (cả đoạn text lọt vào ô liên hệ).
                    "email": t.get("email", "")[:254] if "@" in t.get("email", "") else "",
                    "phone": t.get("dien_thoai", "")[:50],
                    "address": t.get("dia_chi", "")[:300],
                },
            )
            moi += tao_moi
            cap_nhat += not tao_moi

        self.stdout.write(f"  → {moi} trường mới, {cap_nhat} cập nhật, {bo_qua} bỏ qua")

        co_lh = University.objects.exclude(email="").count()
        self.stdout.write(
            f"    liên hệ: {co_lh} có email, "
            f"{University.objects.exclude(phone='').count()} có điện thoại, "
            f"{University.objects.exclude(website='').count()} có website"
        )

        if chua_ro_tinh:
            self.stdout.write(
                self.style.WARNING(
                    f"  ⚠️  {len(chua_ro_tinh)} trường có địa điểm không tra được tỉnh:\n"
                    + "\n".join(f"      {x}" for x in chua_ro_tinh[:20])
                    + (f"\n      ... và {len(chua_ro_tinh) - 20} trường khác"
                       if len(chua_ro_tinh) > 20 else "")
                    + "\n      Bổ sung ánh xạ vào province_aliases hoặc sửa "
                      "dia_diem_tho trong truong.json."
                )
            )

    def _bang_tra_tinh(self) -> dict[str, Province]:
        """Bảng tra {slug địa danh: Province}, gồm cả tên tỉnh trước sáp nhập.

        Đây là lý do bảng `province_aliases` tồn tại: tên trường và dữ liệu lịch
        sử vẫn gắn với 63 tỉnh cũ, trong khi từ 01/07/2025 chỉ còn 34.
        """
        bang: dict[str, Province] = {}

        for tinh in Province.objects.all():
            bang[tinh.slug] = tinh
            # 'Thành phố Hà Nội' → slug 'thanh-pho-ha-noi', nhưng nguồn ghi
            # 'Hà Nội' → 'ha-noi'. Nhận cả hai dạng.
            for tien_to in ("thanh-pho-", "tinh-"):
                if tinh.slug.startswith(tien_to):
                    bang.setdefault(tinh.slug[len(tien_to):], tinh)

        for alias in ProvinceAlias.objects.select_related("province"):
            bang.setdefault(alias.old_slug, alias.province)

        return bang

    # ------------------------------------------------------------ tiện ích

    @staticmethod
    def _suy_loai(ten: str) -> str:
        thap = ten.lower()
        for dau_hieu, loai in DAU_HIEU_LOAI:
            if dau_hieu in thap:
                return loai
        return LoaiTruong.DAI_HOC

    @staticmethod
    def _chuan_hoa_url(url: str) -> str:
        """Đảm bảo URL có scheme và không vượt max_length.

        Cổng Bộ trả lẫn lộn 'https://hust.edu.vn/', 'bvu.edu.vn' và 'VISAM.VN'.
        Thiếu scheme thì thẻ <a href> sẽ hiểu thành đường dẫn tương đối và link
        trỏ về chính site mình — lỗi im lặng, không ai phát hiện cho tới khi có
        người bấm.
        """
        url = url.strip()
        if not url:
            return ""
        if not url.lower().startswith(("http://", "https://")):
            url = "https://" + url.lstrip("/")
        return url[:200]

    @staticmethod
    def _slug_duy_nhat(model, ten: str, ma: str) -> str:
        """Slug từ tên, gắn thêm mã khi bị trùng.

        Trùng slug là chuyện thường: 'Trường Đại học Khoa học' tồn tại ở cả Huế,
        Thái Nguyên và Đà Nẵng. Gắn mã trường vào đuôi vừa giữ được URL đọc
        được, vừa đảm bảo duy nhất.
        """
        goc = slugify_vi(ten)
        trung = model.objects.filter(slug=goc).exclude(code=ma).exists()
        return f"{goc}-{ma.lower()}" if trung else goc


class _ChayThu(Exception):
    """Dùng để bắt transaction hoàn tác ở chế độ --thu."""
