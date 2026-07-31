"""Sinh mô tả giới thiệu cho trường bằng Gemini, dựa trên DỮ KIỆN CÓ THẬT trong DB.

    python admin/manage.py sinh_mo_ta_truong --thu --gioi-han 3   # xem thử, không ghi
    python admin/manage.py sinh_mo_ta_truong --gioi-han 50        # chạy thật theo mẻ
    python admin/manage.py sinh_mo_ta_truong --viet-lai           # sinh lại cả trường đã có

VÌ SAO CẦN
358/364 trường chưa có mô tả. Trang chỉ có bảng số và vài dòng thông tin là
"thin content" — Google hạ hạng hoặc không index. Tài liệu kiến trúc đặt ngưỡng
tối thiểu 150 từ nội dung GỐC cho mỗi trang trường.

VÌ SAO DÙNG MODEL NGÔN NGỮ MÀ KHÔNG COPY TỪ WEBSITE TRƯỜNG
Copy phần "Giới thiệu" của trường là duplicate content: Google đã index bản gốc
trước, bản sao gần như vô giá trị SEO, lại thêm rủi ro bản quyền.

RANH GIỚI KHÔNG ĐƯỢC VƯỢT
Model chỉ được diễn đạt lại NHỮNG DỮ KIỆN ĐƯỢC ĐƯA VÀO PROMPT — tên, mã, tỉnh,
loại hình, ngành đang đào tạo, khoảng điểm chuẩn. Không được thêm thành tích,
xếp hạng, số sinh viên, chất lượng đào tạo hay bất cứ điều gì không có trong dữ
liệu. Site tra cứu sống bằng độ tin cậy; một câu bịa bị phát hiện là mất cả
niềm tin lẫn thứ hạng.

Hàm _kiem_tra() bên dưới chặn các dấu hiệu bịa phổ biến nhất trước khi ghi.
"""

from __future__ import annotations

import re
import sys
import time
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Max, Min

from apps.admissions.models import BenchmarkScore
from apps.catalog.models import University


def _tim_thu_muc_tools() -> Path:
    """Dò ngược lên tìm thư mục tools/ ở gốc repo.

    Dùng dò ngược thay vì `parents[6]` cố định: file này nằm sâu 6 tầng
    (admin/apps/catalog/management/commands/), đếm nhầm một tầng là hỏng, và
    lỗi chỉ lộ ra lúc chạy. Dò theo mốc `tools/shared` thì di chuyển file trong
    cây thư mục cũng không sao.
    """
    for cha in Path(__file__).resolve().parents:
        ung_vien = cha / "tools" / "shared"
        if ung_vien.is_dir():
            return cha / "tools"
    raise CommandError(
        "Không tìm thấy thư mục tools/shared khi dò ngược từ "
        f"{Path(__file__).resolve()}. Kiểm tra lại cấu trúc repo."
    )

# Số từ tối thiểu để một trang không bị coi là thin content (theo mục 14.3 của
# tài liệu kiến trúc). Dưới ngưỡng này thì sinh lại còn hơn ghi vào.
SO_TU_TOI_THIEU = 120

# Từ ngữ đánh giá/xếp hạng mà dữ liệu của ta KHÔNG chứng minh được.
# Model rất hay tự thêm vào cho "xuôi tai" — đây là dạng bịa nguy hiểm nhất vì
# nghe hợp lý và không ai kiểm chứng.
_TU_CAM = (
    "hàng đầu", "top đầu", "tốt nhất", "số một", "số 1", "danh giá",
    "uy tín nhất", "chất lượng cao nhất", "xuất sắc nhất", "dẫn đầu",
    "nổi tiếng nhất", "được xếp hạng", "thứ hạng", "đạt chuẩn quốc tế",
    "hàng ngàn sinh viên", "hàng nghìn sinh viên", "tỷ lệ việc làm",
    "tỉ lệ việc làm", "100% sinh viên",
)

PROMPT = """Viết đoạn giới thiệu cho trang tra cứu tuyển sinh của một cơ sở đào tạo Việt Nam.

DỮ KIỆN (chỉ được dùng đúng những gì có ở đây):
{du_kien}

YÊU CẦU:
- Độ dài 150–220 từ, chia 2–3 đoạn, tiếng Việt tự nhiên.
- Người đọc là học sinh lớp 12 và phụ huynh đang chọn trường. Viết bình tĩnh,
  cung cấp thông tin, KHÔNG quảng cáo, KHÔNG cảm thán.
- Nêu được: trường ở đâu, loại hình gì, đào tạo những lĩnh vực nào, và trang này
  giúp tra cứu được gì.
- Nếu có dữ liệu điểm chuẩn, nhắc tới khoảng điểm và số năm có dữ liệu.

TUYỆT ĐỐI KHÔNG ĐƯỢC:
- Thêm bất kỳ con số nào không có trong phần DỮ KIỆN (năm thành lập, số sinh
  viên, số giảng viên, chỉ tiêu, học phí, thứ hạng).
- Dùng từ đánh giá như "hàng đầu", "tốt nhất", "uy tín nhất", "dẫn đầu".
- Nhận xét về chất lượng đào tạo hay cơ hội việc làm.
- Viết lời chào, lời mời, hay câu kêu gọi hành động.

Trả về ĐÚNG phần văn bản, không tiêu đề, không markdown, không giải thích."""


class Command(BaseCommand):
    help = "Sinh mô tả trường bằng Gemini từ dữ liệu thật trong database"

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--gioi-han", type=int, default=20,
            help="Số trường xử lý trong lần chạy này (mặc định 20)",
        )
        parser.add_argument(
            "--ma", help="Chỉ sinh cho một trường, theo mã. Ví dụ: --ma BKA",
        )
        parser.add_argument(
            "--viet-lai", action="store_true",
            help="Sinh lại cả những trường ĐÃ có mô tả",
        )
        parser.add_argument(
            "--thu", action="store_true",
            help="In kết quả ra màn hình, KHÔNG ghi vào database",
        )

    def handle(self, *args, **options) -> None:
        pool = self._dung_pool()

        truong = University.objects.select_related("province").order_by("code")
        if options.get("ma"):
            truong = truong.filter(code=options["ma"])
        elif not options["viet_lai"]:
            truong = truong.filter(description_md="")

        ds = list(truong[: options["gioi_han"]])
        if not ds:
            self.stdout.write(self.style.SUCCESS("Không có trường nào cần sinh mô tả."))
            return

        thu = options["thu"]
        self.stdout.write(
            f"Sinh mô tả cho {len(ds)} trường{' [CHẾ ĐỘ THỬ]' if thu else ''}...\n"
        )

        so_ok = so_loi = so_bo = so_thieu = 0

        for i, t in enumerate(ds, 1):
            self.stdout.write(f"[{i}/{len(ds)}] {t.code} — {t.name[:50]}")

            if not self._du_du_kien(t):
                self.stdout.write(
                    "    · Bỏ qua: chưa có ngành và chưa có điểm chuẩn đã duyệt "
                    "— không đủ dữ kiện để viết nội dung thật"
                )
                so_thieu += 1
                continue

            try:
                van_ban = self._sinh_mot_truong(pool, t)
            except Exception as exc:
                self.stdout.write(self.style.ERROR(f"    ✗ {type(exc).__name__}: {exc}"))
                so_loi += 1
                continue

            canh_bao = self._kiem_tra(van_ban, t)
            if canh_bao:
                self.stdout.write(
                    self.style.WARNING("    ⚠ Bỏ qua: " + " · ".join(canh_bao))
                )
                so_bo += 1
                continue

            if thu:
                self.stdout.write(f"    ┌{'─' * 66}")
                for dong in van_ban.split("\n"):
                    self.stdout.write(f"    │ {dong[:64]}")
                self.stdout.write(f"    └{'─' * 66}")
            else:
                with transaction.atomic():
                    t.description_md = van_ban
                    t.save(update_fields=["description_md", "updated_at"])
                self.stdout.write(
                    self.style.SUCCESS(f"    ✓ {len(van_ban.split())} từ")
                )
            so_ok += 1

            # Nghỉ giữa các lần gọi. GeminiPool đã xoay key khi dính 429, nhưng
            # bắn liên tục vẫn làm cả pool vào cooldown cùng lúc.
            if i < len(ds):
                time.sleep(1.0)

        self.stdout.write(
            self.style.SUCCESS(
                f"\nXong: {so_ok} thành công, {so_thieu} thiếu dữ kiện, "
                f"{so_bo} bị chặn, {so_loi} lỗi"
            )
        )
        self.stdout.write(f"Thống kê pool: {pool.thong_ke()}")

        if so_thieu:
            self.stdout.write(
                self.style.WARNING(
                    f"{so_thieu} trường chưa đủ dữ kiện. Đổ ngành và điểm chuẩn "
                    f"cho chúng trước (tools/crawl-de-an), rồi chạy lại lệnh này."
                )
            )

        if not thu:
            con_lai = University.objects.filter(description_md="").count()
            self.stdout.write(f"Còn {con_lai} trường chưa có mô tả.")

    # ------------------------------------------------------------------ nội bộ

    @staticmethod
    def _nap_tools_shared():
        """Nạp thư viện tools/shared dưới một tên package KHÁC.

        ⚠️ VÌ SAO KHÔNG DÙNG `sys.path` + `import shared.gemini_pool`
        Repo có HAI package cùng tên `shared`:
            backend/shared  — hằng số nghiệp vụ, đã được Django import sẵn
            tools/shared    — thư viện crawler

        Django đã nạp `backend/shared` vào `sys.modules['shared']` từ lúc khởi
        động. Thêm `tools/` vào sys.path KHÔNG có tác dụng: Python thấy `shared`
        đã có trong sys.modules là dùng luôn, nên `shared.gemini_pool` báo không
        tồn tại. Đây là bẫy im lặng vì thông báo lỗi trông y hệt lỗi thiếu cài
        đặt gói.

        Cách vòng qua: nạp thẳng từ đường dẫn file dưới tên `tools_shared`, và
        khai `submodule_search_locations` để các import tương đối bên trong
        (`from .config import settings`) vẫn giải đúng.
        """
        import importlib
        import importlib.util

        TEN = "tools_shared"
        thu_muc = _tim_thu_muc_tools() / "shared"

        if TEN not in sys.modules:
            if not (thu_muc / "gemini_pool.py").exists():
                raise CommandError(
                    f"Không tìm thấy {thu_muc / 'gemini_pool.py'}. "
                    f"Kiểm tra lại cấu trúc repo."
                )
            spec = importlib.util.spec_from_file_location(
                TEN,
                thu_muc / "__init__.py",
                submodule_search_locations=[str(thu_muc)],
            )
            mod = importlib.util.module_from_spec(spec)
            sys.modules[TEN] = mod
            spec.loader.exec_module(mod)

        return importlib.import_module(f"{TEN}.gemini_pool")

    def _dung_pool(self):
        try:
            gp = self._nap_tools_shared()
        except ImportError as exc:
            raise CommandError(
                f"Không nạp được tools/shared: {exc}\n"
                f"Cài phụ thuộc trước bằng: pip install -e tools/shared"
            ) from exc

        try:
            return gp.GeminiPool.from_env()
        except gp.GeminiPoolExhausted as exc:
            raise CommandError(
                f"{exc}\n\n"
                f"Điền key thật vào GEMINI_API_KEYS trong .env ở gốc repo. "
                f"Lấy key tại https://aistudio.google.com/apikey"
            ) from exc

    @staticmethod
    def _du_du_kien(t: University) -> bool:
        """Có đủ dữ kiện thật để viết được một đoạn có nội dung hay chưa?

        ⚠️ ĐÂY LÀ HÀNG RÀO QUAN TRỌNG NHẤT CỦA LỆNH NÀY.

        Trường chỉ có tên + tỉnh + loại hình thì không đủ để viết 150 từ. Model
        vẫn viết đủ số từ, nhưng phần thừa ra là văn suông kiểu "trang tra cứu
        giúp người dùng tìm kiếm thông tin" — và tệ hơn, nó HỨA những thứ trang
        chưa có ("có thể tra cứu danh mục ngành, phương thức tuyển sinh").

        Sinh đại trà cho ~200 trường thiếu dữ liệu sẽ cho ra 200 trang gần
        giống hệt nhau và hứa hẹn sai — đúng hai dấu hiệu thin content mà việc
        sinh mô tả này vốn dĩ sinh ra để tránh.

        Không có gì thật để nói thì tốt nhất là chưa nói. Đổ dữ liệu ngành và
        điểm chuẩn vào trước, rồi chạy lại lệnh này.
        """
        co_nganh = t.university_majors.exists()
        co_diem = BenchmarkScore.objects.filter(
            university_major__university=t, verified_at__isnull=False
        ).exists()
        return co_nganh or co_diem

    def _sinh_mot_truong(self, pool, t: University) -> str:
        du_kien = self._thu_thap_du_kien(t)
        # temperature 0.7: đây là SINH VĂN BẢN cho người đọc, không phải trích
        # xuất. Ở 0 thì 364 trường sẽ ra 364 đoạn cùng khuôn câu — Google nhận
        # ra ngay đó là nội dung sinh hàng loạt. Dữ kiện vẫn nằm hết trong
        # prompt nên model không có chỗ để bịa.
        return pool.generate(
            PROMPT.format(du_kien=du_kien), temperature=0.7
        ).strip()

    def _thu_thap_du_kien(self, t: University) -> str:
        """Gom dữ kiện CÓ THẬT trong database thành phần input cho prompt.

        Chỉ đưa vào những gì tra được. Trường nào rỗng thì không nhắc tới —
        viết 'Năm thành lập: không rõ' là mời model tự điền vào chỗ trống.
        """
        dong = [
            f"- Tên chính thức: {t.name}",
            f"- Mã trường (Bộ GD&ĐT cấp): {t.code}",
            f"- Tỉnh/thành đặt trụ sở: {t.province.name}",
            f"- Loại hình: {t.get_type_display()}, "
            f"{'công lập' if t.is_public else 'tư thục'}",
        ]
        if t.founded_year:
            dong.append(f"- Năm thành lập: {t.founded_year}")

        # Ngành đang đào tạo, kèm nhóm ngành để model nói được "các lĩnh vực".
        nganh = list(
            t.university_majors.select_related("major", "major__field")
            .values_list("major__name", "major__field__name")
            .distinct()[:40]
        )
        if nganh:
            linh_vuc = sorted({lv for _, lv in nganh if lv})
            dong.append(f"- Số ngành có dữ liệu: {len(nganh)}")
            if linh_vuc:
                dong.append(f"- Lĩnh vực đào tạo: {', '.join(linh_vuc)}")
            dong.append(
                f"- Một số ngành: {', '.join(n for n, _ in nganh[:12])}"
            )

        # Khoảng điểm chuẩn — CHỈ tính trên bản ghi đã duyệt và cùng một phương
        # thức. Gộp điểm khác thang (THPT 30 / HSA 150 / TSA 100) vào một khoảng
        # sẽ ra con số vô nghĩa kiểu "từ 15 đến 128 điểm".
        diem = (
            BenchmarkScore.objects.filter(
                university_major__university=t,
                verified_at__isnull=False,
                method__code="thpt",
            )
            .aggregate(thap=Min("score"), cao=Max("score"), nam_dau=Min("year"), nam_cuoi=Max("year"))
        )
        if diem["thap"] is not None:
            dong.append(
                f"- Điểm chuẩn theo điểm thi tốt nghiệp THPT (thang 30): "
                f"từ {diem['thap']} đến {diem['cao']}, "
                f"dữ liệu các năm {diem['nam_dau']}–{diem['nam_cuoi']}"
            )

        return "\n".join(dong)

    def _kiem_tra(self, van_ban: str, t: University) -> list[str]:
        """Chặn văn bản có dấu hiệu bịa hoặc quá ngắn.

        Thà bỏ qua một trường và chạy lại còn hơn ghi vào database một câu sai —
        sai một lần là mất uy tín, mà uy tín dữ liệu là thứ giữ chân người dùng.
        """
        loi: list[str] = []
        thap = van_ban.lower()

        so_tu = len(van_ban.split())
        if so_tu < SO_TU_TOI_THIEU:
            loi.append(f"chỉ {so_tu} từ, dưới ngưỡng {SO_TU_TOI_THIEU}")

        for tu in _TU_CAM:
            if tu in thap:
                loi.append(f"chứa từ đánh giá không kiểm chứng được: {tu!r}")

        # Năm 4 chữ số không có trong dữ liệu — dấu hiệu model tự bịa năm thành
        # lập, thứ nó rất hay làm và nghe rất thuyết phục.
        nam_cho_phep = {str(t.founded_year)} if t.founded_year else set()
        nam_cho_phep |= {
            str(n)
            for n in BenchmarkScore.objects.filter(
                university_major__university=t, verified_at__isnull=False
            ).values_list("year", flat=True).distinct()
        }
        for nam in set(re.findall(r"\b(1[89]\d{2}|20\d{2})\b", van_ban)):
            if nam not in nam_cho_phep:
                loi.append(f"nhắc tới năm {nam} không có trong dữ liệu")

        # Phải nhắc tới trường một cách CỤ THỂ. So từ cuối của tên là không đủ:
        # "Học viện Quốc tế" kết thúc bằng "tế", mà "quốc tế" xuất hiện trong
        # gần như mọi đoạn văn chung chung — phép kiểm tra khi đó luôn đúng dù
        # nội dung không nói gì về trường.
        #
        # Bỏ phần định danh loại hình rồi so phần còn lại: 'Trường Đại học Bách
        # khoa Hà Nội' → 'bách khoa hà nội'.
        ten_loi = re.sub(
            r"^(trường\s+)?(đại học|cao đẳng|học viện|viện|phân hiệu)\s+",
            "",
            t.name.lower(),
        ).strip()
        if ten_loi and ten_loi not in thap and t.code not in van_ban:
            loi.append(f"không nhắc tới {ten_loi!r} hay mã {t.code} — có thể lạc đề")

        return loi
