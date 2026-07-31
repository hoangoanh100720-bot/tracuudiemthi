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

/**
 * Gọi API.
 *
 * `prefix` tách riêng vì backend có hai nhóm endpoint khác nhau:
 *   /v1/*        — dữ liệu phục vụ render trang
 *   /internal/*  — tiện ích SEO (cấp tham số sinh URL)
 * Ghép chuỗi kiểu "/v1/../internal" tuy chạy được nhờ trình duyệt tự chuẩn hoá
 * đường dẫn, nhưng rất dễ hỏng và khó đọc.
 */
async function goiApi<T>(
  path: string,
  opts: FetchOptions = {},
  prefix: "/v1" | "/internal" = "/v1"
): Promise<T> {
  const env = serverEnv();
  const url = `${env.API_INTERNAL_URL}${prefix}${path}`;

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

/** Kênh liên hệ tuyển sinh chính thức của trường, nguồn: cổng Bộ GD&ĐT.
 *
 * Mọi trường đều có thể là chuỗi rỗng — nhiều trường không công bố đủ. Component
 * hiển thị phải lọc bỏ kênh rỗng thay vì render nút chết. */
export interface LienHeTruong {
  email: string;
  dien_thoai: string;
  dia_chi: string;
  zalo: string;
  facebook: string;
}

/** Giá trị thay thế khi bản ghi thiếu khối `lien_he`.
 *
 * ⚠️ KHÔNG PHẢI PHÒNG XA THỪA. Cả Next (`revalidate`) và API (Redis) đều cache
 * 24 giờ. Ngay sau khi thêm một trường mới vào DTO, các bản ghi đang nằm trong
 * cache vẫn theo cấu trúc CŨ — đọc thẳng `truong.lien_he.email` sẽ ném
 * TypeError và làm sập TOÀN BỘ trang trường suốt tới 24 giờ.
 *
 * Đây là lỗi chỉ lộ ra sau khi deploy, không bao giờ thấy lúc dev với cache
 * sạch. Mọi khối lồng thêm vào DTO về sau đều cần một giá trị mặc định tương tự.
 */
const LIEN_HE_RONG: LienHeTruong = {
  email: "",
  dien_thoai: "",
  dia_chi: "",
  zalo: "",
  facebook: "",
};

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
  lien_he: LienHeTruong;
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

export async function layTruong(slug: string): Promise<Truong> {
  const t = await goiApi<Truong>(`/universities/${slug}`, {
    revalidate: 86400,
    tags: [`truong:${slug}`],
  });
  // Vá bản ghi còn theo cấu trúc cũ đang nằm trong cache — xem LIEN_HE_RONG.
  return { ...t, lien_he: { ...LIEN_HE_RONG, ...t.lien_he } };
}

export async function layDiemChuanTruong(
  slug: string,
  nam?: number
): Promise<DiemChuanTheoTruong> {
  const qs = nam ? `?nam=${nam}` : "";
  const kq = await goiApi<DiemChuanTheoTruong>(`/universities/${slug}/benchmarks${qs}`, {
    // 1 giờ: mùa cao điểm (10–20/8) điểm chuẩn thay đổi liên tục.
    // Khi admin duyệt dữ liệu mới, Django gọi revalidate theo tag nên
    // không phải chờ hết chu kỳ này.
    revalidate: 3600,
    tags: [`diem-chuan:${slug}`],
  });
  // Endpoint này cũng nhúng một `Truong` — vá luôn, xem LIEN_HE_RONG.
  return { ...kq, truong: { ...kq.truong, lien_he: { ...LIEN_HE_RONG, ...kq.truong?.lien_he } } };
}

/**
 * Bản rút gọn của `Truong` — đúng những gì một thẻ trong danh sách cần.
 *
 * Cố tình KHÔNG kế thừa `Truong` bằng Omit<>: nếu về sau ai đó thêm trường vào
 * `Truong`, kiểu Omit sẽ tự động nhận thêm trường đó và TypeScript im lặng cho
 * qua, dù backend `gon=true` không hề trả về. Khai báo tường minh khiến sự lệch
 * giữa hai đầu lộ ra ngay lúc biên dịch.
 */
export interface TruongGon {
  ma: string;
  ten: string;
  ten_ngan: string;
  slug: string;
  tinh: { ten: string; slug: string };
  loai: string;
  cong_lap: boolean;
}

/**
 * Danh sách trường ĐẦY ĐỦ — chỉ dùng khi thật sự cần `mo_ta_md`/`lien_he`.
 * Hầu như mọi trang danh sách nên dùng `layDanhSachTruongGon()` thay thế.
 */
export function layDanhSachTruong(params: { tinh?: string; loai?: string } = {}) {
  const qs = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v) as [string, string][]
  ).toString();
  return goiApi<{ items: Truong[]; tong: number }>(
    `/universities${qs ? `?${qs}` : ""}`,
    { revalidate: 86400, tags: ["danh-sach-truong"] }
  );
}

/**
 * Danh sách trường RÚT GỌN — dùng cho mọi trang chỉ liệt kê tên trường.
 *
 * ⚠️ Bỏ `mo_ta_md` cắt được phần lớn payload của trang hub. Xem chú thích
 * `_dto_truong_gon` ở backend/api/routers/universities.py để hiểu vì sao mỗi KB
 * thừa ở đây bị nhân đôi trong HTML mà Next gửi xuống.
 */
export function layDanhSachTruongGon(params: { tinh?: string; loai?: string } = {}) {
  const qs = new URLSearchParams({
    ...(Object.fromEntries(
      Object.entries(params).filter(([, v]) => v)
    ) as Record<string, string>),
    gon: "true",
  }).toString();
  return goiApi<{ items: TruongGon[]; tong: number }>(`/universities?${qs}`, {
    revalidate: 86400,
    // Tag riêng: bản gọn và bản đầy đủ là hai ô cache khác nhau ở Next,
    // đặt trùng tag sẽ khiến làm mới cái này mà cái kia vẫn cũ.
    tags: ["danh-sach-truong-gon"],
  });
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

export interface NamCoDuLieu {
  nam: number;
  so_ban_ghi: number;
  so_truong: number;
}

/** Các năm đã có điểm chuẩn — dùng cho hub /diem-chuan. */
export function layCacNam() {
  return goiApi<{ cac_nam: NamCoDuLieu[] }>("/benchmark-years", {
    revalidate: 3600,
    tags: ["cac-nam"],
  });
}

export interface NhomNganh {
  ten: string;
  slug: string;
  nganh: {
    ma: string;
    ten: string;
    slug: string;
    so_truong_dao_tao: number;
  }[];
}

/** Toàn bộ ngành, đã gom theo nhóm — dùng cho hub /nganh-hoc. */
export function layDanhSachNganh() {
  return goiApi<{ nhom_nganh: NhomNganh[]; tong_nganh: number }>("/majors", {
    revalidate: 86400,
    tags: ["ds-nganh"],
  });
}

export interface ChiTietToHop {
  ma: string;
  slug: string;
  mon: string[];
  nam: number | null;
  nganh_xet_tuyen: {
    truong: { ten: string; slug: string };
    nganh: { ten: string; slug: string };
    diem: number;
    he_dao_tao: string;
    nam: number;
  }[];
  so_dong: number;
}

export function layToHop(ma: string) {
  return goiApi<ChiTietToHop>(`/combos/${ma}`, {
    revalidate: 86400,
    tags: [`to-hop:${ma}`],
  });
}

export interface TruongDaoTaoNganh {
  nganh: { ten: string; ma: string; slug: string };
  items: {
    truong: { ten: string; ten_ngan: string; slug: string; ma: string };
    nam: number;
    diem: number;
    phuong_thuc: { ma: string; ten: string; thang_diem: number };
    to_hop: string | null;
    he_dao_tao: string;
    nguon_url: string;
  }[];
  so_dong: number;
}

export function layTruongDaoTaoNganh(slug: string) {
  return goiApi<TruongDaoTaoNganh>(`/majors/${slug}/universities`, {
    revalidate: 3600,
    tags: [`nganh-truong:${slug}`],
  });
}

// =============================================================================
// TÌM KIẾM
// =============================================================================

/** Một dòng kết quả. `loai_kq` cho biết đây là trường hay ngành. */
export interface KetQuaTimKiem {
  loai_kq: "truong" | "nganh";
  ten: string;
  ma: string;
  slug: string;
  duong_dan: string;
  /** Chỉ có khi loai_kq === "truong" */
  ten_ngan?: string;
  tinh?: string;
  cong_lap?: boolean;
  /** Chỉ có khi loai_kq === "nganh" */
  linh_vuc?: string;
  so_truong_dao_tao?: number;
}

export interface KetQuaTimKiemTong {
  q: string;
  /** true ⇒ truy vấn quá ngắn để tìm; hiển thị lời nhắc, KHÔNG phải "không có kết quả" */
  qua_ngan: boolean;
  truong: KetQuaTimKiem[];
  nganh: KetQuaTimKiem[];
  tong: number;
}

/**
 * Tìm trường và ngành theo từ khoá.
 *
 * `revalidate: 0` — trang kết quả tìm kiếm render động theo `?q=`, cache ở tầng
 * Next là vô nghĩa (mỗi truy vấn một URL khác nhau, tỉ lệ trùng gần bằng không).
 * Cache thật nằm ở Redis phía FastAPI, khoá theo slug đã chuẩn hoá nên
 * "Bách Khoa" và "bach khoa" dùng chung một ô.
 */
export function timKiem(q: string, gioiHan = 20) {
  const qs = new URLSearchParams({ q, gioi_han: String(gioiHan) });
  return goiApi<KetQuaTimKiemTong>(`/search?${qs}`, { revalidate: 0 });
}

/** Một nguyện vọng gợi ý theo mức điểm. */
export interface NguyenVongGoiY {
  truong: { ten: string; ten_ngan: string; slug: string };
  nganh: { ten: string; slug: string };
  diem: number;
  /** Điểm chuẩn trừ điểm thí sinh. Dương ⇒ còn thiếu, âm ⇒ đang dư. */
  chenh_lech: number;
  to_hop: string | null;
  he_dao_tao: string;
  nguon_url: string;
}

export interface KetQuaTheoDiem {
  diem: number;
  nam: number | null;
  to_hop: string | null;
  /** Điểm chuẩn cao hơn điểm thí sinh — đặt nguyện vọng 1, có cơ hội */
  thu_suc: NguyenVongGoiY[];
  /** Quanh mức điểm (−2 … 0) — nguyện vọng chính */
  vua_suc: NguyenVongGoiY[];
  /** Thấp hơn ≥ 2 điểm — gần như chắc chắn đỗ */
  an_toan: NguyenVongGoiY[];
  tong: number;
}

/**
 * "Với X điểm thì đỗ được đâu" — câu hỏi thật sự trong đầu thí sinh.
 *
 * ⚠️ Backend chỉ đối chiếu phương thức thang 30 (thi tốt nghiệp THPT). Đừng
 * hiển thị kết quả này kèm nhãn chung chung "điểm chuẩn" — phải nói rõ là điểm
 * chuẩn theo phương thức thi THPT, nếu không người dùng sẽ so sai với học bạ.
 */
export function timTheoMucDiem(diem: number, toHop?: string, nam?: number) {
  const qs = new URLSearchParams({ diem: String(diem) });
  if (toHop) qs.set("to_hop", toHop);
  if (nam) qs.set("nam", String(nam));
  return goiApi<KetQuaTheoDiem>(`/search/by-score?${qs}`, { revalidate: 3600 });
}

/**
 * Cấp tham số để sinh URL — dùng trong generateStaticParams và sinh sitemap.
 * Xem tracuudiemthi_kientruc.md mục 8.4.
 */
export function layRouteParams(routeId: string, limit = 1000, cursor?: string) {
  const qs = new URLSearchParams({ limit: String(limit) });
  if (cursor) qs.set("cursor", cursor);

  return goiApi<{
    route_id: string;
    items: { params: Record<string, string>; lastmod: string; rows: number }[];
    next_cursor: string | null;
    total_estimate: number;
  }>(`/seo/route-params/${routeId}?${qs}`, { revalidate: 3600 }, "/internal");
}
