/**
 * Client gọi FastAPI (backend/api).
 *
 * ⚠️ CHỈ dùng trong Server Component / Route Handler. API nội bộ được bảo vệ
 * bằng token bí mật — gọi từ phía client sẽ làm lộ token.
 *
 * Về cache: FastAPI đã có cache-aside Redis, và Next.js có ISR ở tầng trên.
 * Các hàm ở đây dùng `next.revalidate` để hai tầng đó khớp nhau; đặt lệch sẽ
 * dẫn tới tình trạng trang hiển thị dữ liệu cũ hơn nhiều so với API.
 */

import { serverEnv } from "@/lib/env";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly path: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

interface FetchOptions {
  /** Giây. Khớp với `revalidate` của route trong routes.manifest.ts */
  revalidate?: number;
  /** Tag để làm mới có chọn lọc khi admin duyệt dữ liệu mới */
  tags?: string[];
}

async function goiApi<T>(path: string, opts: FetchOptions = {}): Promise<T> {
  const env = serverEnv();
  const url = `${env.API_INTERNAL_URL}/v1${path}`;

  const res = await fetch(url, {
    headers: {
      Authorization: `Bearer ${env.API_INTERNAL_TOKEN}`,
      Accept: "application/json",
    },
    next: {
      revalidate: opts.revalidate ?? 3600,
      ...(opts.tags && { tags: opts.tags }),
    },
  });

  if (res.status === 404) {
    throw new ApiError("Không tìm thấy dữ liệu", 404, path);
  }
  if (!res.ok) {
    // Ghi log chi tiết ở server nhưng KHÔNG đưa nội dung lỗi ra trang —
    // thông điệp lỗi của API có thể lộ cấu trúc nội bộ.
    console.error(`[api] ${path} → HTTP ${res.status}`, await res.text());
    throw new ApiError("Lỗi khi tải dữ liệu", res.status, path);
  }

  return res.json() as Promise<T>;
}

// =============================================================================
// Kiểu dữ liệu — nên sinh tự động từ OpenAPI schema của FastAPI.
// Sinh lại sau mỗi lần đổi API:  npm run gen:api-types
// =============================================================================

export interface Truong {
  id: number;
  ma: string;
  ten: string;
  ten_ngan: string;
  slug: string;
  tinh: { ten: string; slug: string };
  loai: string;
  cong_lap: boolean;
  website: string;
  logo: string;
  nam_thanh_lap: number | null;
  mo_ta_md: string;
  cap_nhat_luc: string;
}

export interface DiemChuan {
  nam: number;
  nganh: { ten: string; ma: string; slug: string };
  co_so: string;
  he_dao_tao: string;
  /**
   * ⚠️ Điểm theo thang của `phuong_thuc`, KHÔNG phải luôn là thang 30.
   * Xem `phuong_thuc.thang_diem`. Không bao giờ so sánh trực tiếp hai mức điểm
   * thuộc hai phương thức khác thang.
   */
  diem: number;
  phuong_thuc: { ma: string; ten: string; thang_diem: number };
  to_hop: string | null;
  chi_tieu: number | null;
  ghi_chu: string;
  nguon_url: string;
}

export interface DiemChuanTheoTruong {
  truong: Truong;
  cac_nam: number[];
  diem_chuan: DiemChuan[];
  cap_nhat_luc: string;
  /** Số dòng dữ liệu — dùng để so với `minRows` chống nội dung mỏng */
  so_dong: number;
}

export interface Nganh {
  id: number;
  ma: string;
  ten: string;
  slug: string;
  nhom_nganh: { ten: string; slug: string };
  mo_ta_md: string;
  so_truong_dao_tao: number;
  cap_nhat_luc: string;
}

export interface ToHop {
  ma: string;
  slug: string;
  mon: string[];
}

// =============================================================================
// Hàm gọi API
// =============================================================================

export function layTruong(slug: string) {
  return goiApi<Truong>(`/universities/${slug}`, {
    revalidate: 86400,
    tags: [`truong:${slug}`],
  });
}

export function layDiemChuanTruong(slug: string, nam?: number) {
  const qs = nam ? `?nam=${nam}` : "";
  return goiApi<DiemChuanTheoTruong>(`/universities/${slug}/benchmarks${qs}`, {
    // 1 giờ: mùa cao điểm (10–20/8) điểm chuẩn thay đổi liên tục.
    // Khi admin duyệt dữ liệu mới, Django gọi revalidate theo tag nên
    // không phải chờ hết chu kỳ này.
    revalidate: 3600,
    tags: [`diem-chuan:${slug}`],
  });
}

export function layDanhSachTruong(params: { tinh?: string; loai?: string } = {}) {
  const qs = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v) as [string, string][]
  ).toString();
  return goiApi<{ items: Truong[]; tong: number }>(
    `/universities${qs ? `?${qs}` : ""}`,
    { revalidate: 86400, tags: ["danh-sach-truong"] }
  );
}

export function layNganh(slug: string) {
  return goiApi<Nganh>(`/majors/${slug}`, {
    revalidate: 86400,
    tags: [`nganh:${slug}`],
  });
}

export function layDanhSachToHop() {
  return goiApi<{ items: ToHop[] }>("/combos", { revalidate: 86400 });
}

/**
 * Cấp tham số để sinh URL — dùng trong generateStaticParams và sinh sitemap.
 * Xem tracuudiemthi_kientruc.md mục 8.4.
 */
export function layRouteParams(routeId: string, limit = 1000) {
  return goiApi<{
    route_id: string;
    items: { params: Record<string, string>; lastmod: string; rows: number }[];
    next_cursor: string | null;
    total_estimate: number;
  }>(`/../internal/seo/route-params/${routeId}?limit=${limit}`, {
    revalidate: 3600,
  });
}
