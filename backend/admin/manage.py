#!/usr/bin/env python
"""Điểm vào các lệnh quản trị Django.

⚠️ Đây là NƠI DUY NHẤT được chạy migration. FastAPI chỉ map vào bảng có sẵn.

Chạy từ thư mục backend/:
    python admin/manage.py migrate
    python admin/manage.py runserver 8000
"""

import os
import sys
from pathlib import Path


def main() -> None:
    BASE_DIR = Path(__file__).resolve().parent

    # Cho phép import `apps.*` (trong admin/) và `shared.*` (trong backend/).
    # Không có hai dòng này, Django không tìm thấy shared.constants — module mà
    # cả Django, FastAPI và crawler cùng dùng để tránh lệch mã nghiệp vụ.
    sys.path.insert(0, str(BASE_DIR))
    sys.path.insert(0, str(BASE_DIR.parent))

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Không import được Django. Đã kích hoạt virtualenv chưa?\n"
            "  cd backend\n"
            "  .\\.venv\\Scripts\\Activate.ps1\n"
            "  pip install -e ."
        ) from exc

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
