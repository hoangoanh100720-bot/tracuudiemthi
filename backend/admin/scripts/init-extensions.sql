-- Extension bắt buộc cho tìm kiếm tiếng Việt.
--
-- unaccent : bỏ dấu — cho phép gõ "bach khoa" tìm ra "Bách Khoa"
-- pg_trgm  : so khớp gần đúng (trigram) — chịu được lỗi gõ sai vài ký tự
--
-- CHẠY MỘT LẦN sau khi tạo database, TRƯỚC khi chạy migration đầu tiên:
--
--   psql -U postgres -c "CREATE DATABASE tracuudiemthi;"
--   psql -U postgres -d tracuudiemthi -f backend/admin/scripts/init-extensions.sql
--
-- Cần quyền superuser để tạo extension. Nếu user app không có quyền đó,
-- chạy bằng user postgres như trên.

CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Hàm bỏ dấu IMMUTABLE để dùng được trong index biểu thức.
-- unaccent() gốc là STABLE (phụ thuộc search_path) nên Postgres không cho
-- đánh index trực tiếp — phải bọc lại như dưới đây.
CREATE OR REPLACE FUNCTION vi_unaccent(text)
RETURNS text AS $$
  SELECT public.unaccent('public.unaccent', $1);
$$ LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT;

COMMENT ON FUNCTION vi_unaccent(text) IS
  'Bỏ dấu tiếng Việt, IMMUTABLE để dùng trong index biểu thức. '
  'Dùng cho index tìm kiếm trên universities.name và majors.name.';
