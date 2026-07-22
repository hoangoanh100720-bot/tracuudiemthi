"""Kiểm tra mọi bảng và mọi cột trong database đều có comment.

Chạy trong CI — build FAIL nếu thiếu comment:
    python admin/manage.py kiem_tra_comment

VÌ SAO ÉP BẰNG CI
Quy ước "nhớ viết comment" luôn thất bại sau vài tháng. Comment database chỉ
được viết đầy đủ nếu thiếu nó thì build đỏ. Và với dự án này, comment là thứ
giữ cho các cạm bẫy nghiệp vụ (thang điểm khác nhau, verified_at, tỉnh sáp nhập)
không bị người mới vô tình bỏ qua.

Comment nằm THẬT trong PostgreSQL (qua db_comment của Django 4.2+), nên đọc được
bằng psql, DBeaver hay bất kỳ công cụ nào — không chỉ trong code Python.
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import connection

# Bảng của Django và thư viện bên thứ ba — không phải ta viết nên không ép comment.
BANG_BO_QUA = {
    "django_migrations",
    "django_content_type",
    "django_session",
    "django_admin_log",
    "auth_user",
    "auth_group",
    "auth_permission",
    "auth_user_groups",
    "auth_user_user_permissions",
    "auth_group_permissions",
}

# Cột kỹ thuật hiển nhiên, không cần giải thích thêm.
COT_BO_QUA = {"id"}


class Command(BaseCommand):
    help = "Kiểm tra mọi bảng và cột trong database đều có comment"

    def add_arguments(self, parser):
        parser.add_argument(
            "--chi-canh-bao",
            action="store_true",
            help="In thiếu sót nhưng không trả mã lỗi (dùng khi chạy tay)",
        )

    def handle(self, *args, **options):
        thieu_bang: list[str] = []
        thieu_cot: list[tuple[str, str]] = []

        with connection.cursor() as cur:
            # obj_description đọc comment của bảng, col_description đọc comment cột.
            # Cả hai lấy từ pg_catalog — tức là comment thật trong database,
            # không phải metadata của Django.
            cur.execute(
                """
                SELECT c.relname AS bang,
                       obj_description(c.oid) AS comment_bang
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE c.relkind = 'r' AND n.nspname = 'public'
                ORDER BY c.relname
                """
            )
            cac_bang = cur.fetchall()

            for ten_bang, comment_bang in cac_bang:
                if ten_bang in BANG_BO_QUA:
                    continue

                if not comment_bang:
                    thieu_bang.append(ten_bang)

                cur.execute(
                    """
                    SELECT a.attname AS cot,
                           col_description(a.attrelid, a.attnum) AS comment_cot
                    FROM pg_attribute a
                    JOIN pg_class c ON c.oid = a.attrelid
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE c.relname = %s
                      AND n.nspname = 'public'
                      AND a.attnum > 0
                      AND NOT a.attisdropped
                    ORDER BY a.attnum
                    """,
                    [ten_bang],
                )
                for ten_cot, comment_cot in cur.fetchall():
                    if ten_cot in COT_BO_QUA:
                        continue
                    if not comment_cot:
                        thieu_cot.append((ten_bang, ten_cot))

        tong_thieu = len(thieu_bang) + len(thieu_cot)

        if tong_thieu == 0:
            so_bang = len([b for b in cac_bang if b[0] not in BANG_BO_QUA])
            self.stdout.write(
                self.style.SUCCESS(f"✓ {so_bang} bảng đều có comment đầy đủ")
            )
            return

        if thieu_bang:
            self.stdout.write(self.style.ERROR(f"\nThiếu comment BẢNG ({len(thieu_bang)}):"))
            for b in thieu_bang:
                self.stdout.write(f"  • {b}")
                self.stdout.write(
                    self.style.WARNING(
                        '    → thêm db_table_comment="..." vào class Meta'
                    )
                )

        if thieu_cot:
            self.stdout.write(self.style.ERROR(f"\nThiếu comment CỘT ({len(thieu_cot)}):"))
            bang_hien_tai = ""
            for bang, cot in thieu_cot:
                if bang != bang_hien_tai:
                    self.stdout.write(f"\n  {bang}:")
                    bang_hien_tai = bang
                self.stdout.write(f"    • {cot}")

            self.stdout.write(
                self.style.WARNING(
                    '\n  → thêm db_comment="..." vào định nghĩa field.\n'
                    "    Comment nên giải thích Ý NGHĨA NGHIỆP VỤ và CẠM BẪY,\n"
                    "    không lặp lại tên cột."
                )
            )

        if not options["chi_canh_bao"]:
            raise CommandError(f"\nThiếu {tong_thieu} comment. Xem hướng dẫn ở trên.")
