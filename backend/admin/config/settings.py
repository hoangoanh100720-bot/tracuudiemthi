"""Cấu hình Django.

Django là NGUỒN SỰ THẬT của schema database — chỉ Django được chạy migration.
FastAPI (backend/api) map vào các bảng có sẵn và chỉ có quyền SELECT.

Toàn bộ cấu hình đọc từ MỘT file .env duy nhất ở thư mục gốc repo.
"""

from pathlib import Path

import environ

# settings.py → config/ → admin/ → backend/ → repo gốc
BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent.parent

env = environ.Env()
# ⭐ Nạp .env ở gốc repo, không phải trong backend/admin/
environ.Env.read_env(REPO_ROOT / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",  # Cần cho ArrayField và các toán tử trigram
    "rest_framework",
    # Ứng dụng nghiệp vụ
    "apps.catalog",
    "apps.admissions",
    "apps.ingest",
    "apps.seo",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Phục vụ file tĩnh của trang admin. Phải nằm ngay sau SecurityMiddleware.
    # Trên server, Django chỉ nghe 127.0.0.1 và không có Nginx đứng trước, nên
    # nếu thiếu dòng này thì admin hiện ra không có CSS khi DEBUG=false.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB"),
        "USER": env("POSTGRES_USER"),
        "PASSWORD": env("POSTGRES_PASSWORD"),
        "HOST": env("POSTGRES_HOST"),
        "PORT": env.int("POSTGRES_PORT", default=5432),
        "CONN_MAX_AGE": 60,
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Tiếng Việt, múi giờ Việt Nam. USE_TZ=True để lưu UTC trong DB nhưng hiển thị
# giờ VN trong admin — quan trọng vì mốc công bố điểm tính theo giờ VN.
LANGUAGE_CODE = "vi"
TIME_ZONE = "Asia/Ho_Chi_Minh"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Nén file tĩnh sẵn lúc collectstatic. Dùng bản KHÔNG có manifest: bản manifest
# sẽ làm sập trang nếu một file CSS tham chiếu tới asset không tồn tại — rủi ro
# không đáng đánh đổi cho một trang quản trị nội bộ.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAdminUser"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}

# --- Tích hợp với các thành phần khác ---

# Token mà tools/ phải gửi kèm khi đẩy dữ liệu vào Ingest API
CRAWLER_INGEST_TOKEN = env("CRAWLER_INGEST_TOKEN", default="")

# Gọi Next.js làm mới trang ngay khi admin duyệt dữ liệu mới
FRONTEND_REVALIDATE_URL = env("NEXT_PUBLIC_SITE_URL", default="") + "/api/revalidate"
REVALIDATE_SECRET = env("REVALIDATE_SECRET", default="")

REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}

# Tiêu đề admin — hiện rõ đang ở môi trường nào để tránh sửa nhầm production
ADMIN_SITE_HEADER = "Tra cứu điểm thi — Quản trị dữ liệu"
