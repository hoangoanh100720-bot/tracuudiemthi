/**
 * ROUTE MANIFEST — nguồn sự thật duy nhất cho toàn bộ URL của hệ thống.
 *
 * Hệ thống có ~500.000 URL. File này KHÔNG liệt kê chúng — nó khai báo ~29
 * pattern, còn URL thật được sinh tự động từ database qua Route Params API.
 *
 * BA NƠI CÙNG ĐỌC FILE NÀY:
 *   1. generateStaticParams()  — quyết định trang nào pre-render
 *   2. Sinh sitemap            — quyết định URL nào vào sitemap
 *   3. Internal linking engine — quyết định liên kết chéo giữa các trang
 *
 * Vì cả ba dùng chung một khai báo nên không bao giờ lệch nhau. Trước đây kiểu
 * lỗi hay gặp nhất là sitemap có URL mà site không render được (hoặc ngược lại)
 * — rất khó phát hiện vì site trông vẫn bình thường, chỉ có thứ hạng âm thầm tụt.
 *
 * THÊM ROUTE MỚI = thêm 1 dòng ở đây + 1 query builder ở
 * backend/api/services/route_params.py. Không phải sửa code generator.
 */

export type RenderStrategy = "static" | "isr" | "dynamic";

export interface RouteDef {
  /** Khớp với key của Route Params API ở backend */
  id: string;
  /** Pattern theo cú pháp Next.js App Router */
  pattern: string;
  /** Công thức ước lượng số URL — để dự trù dung lượng, KHÔNG phải số thật */
  estimate: string;
  render: RenderStrategy;
  /** Giây. Chỉ có ý nghĩa khi render = "isr" */
  revalidate?: number;
  /** false ⇒ gắn noindex và không đưa vào sitemap */
  index: boolean;
  /**
   * Ngưỡng chống nội dung mỏng: trang có ít hơn ngần này dòng dữ liệu sẽ tự
   * động bị noindex cho tới khi đủ dữ liệu.
   *
   * ⚠️ Đây là cơ chế BẮT BUỘC. Publish 500.000 trang rỗng cùng lúc là cách
   * nhanh nhất khiến Google đánh giá toàn site là chất lượng thấp.
   */
  minRows: number;
  /** Độ ưu tiên trong sitemap, 0.0–1.0 */
  priority: number;
  /** Sprint bật route này. Roll-out theo đợt để Google hấp thụ dần. */
  phase: 0 | 1 | 2 | 3 | 4;
  /** Nhãn tiếng Việt hiển thị trong công cụ quản trị SEO */
  label: string;
}

const H = 3600; // một giờ, tính bằng giây
const D = 86400; // một ngày

export const ROUTES: readonly RouteDef[] = [
  // ---------------------------------------------------------------- Phase 0
  {
    id: "home", pattern: "/", label: "Trang chủ",
    estimate: "1", render: "isr", revalidate: H,
    index: true, minRows: 0, priority: 1.0, phase: 0,
  },
  {
    id: "dc-hub", pattern: "/diem-chuan", label: "Hub điểm chuẩn",
    estimate: "1", render: "isr", revalidate: H,
    index: true, minRows: 0, priority: 0.9, phase: 0,
  },
  {
    id: "dc-nam", pattern: "/diem-chuan/[nam]", label: "Điểm chuẩn theo năm",
    estimate: "~10", render: "isr", revalidate: H,
    index: true, minRows: 20, priority: 0.8, phase: 0,
  },
  {
    id: "truong-hub", pattern: "/dai-hoc", label: "Hub trường đại học",
    estimate: "1", render: "isr", revalidate: D,
    index: true, minRows: 0, priority: 0.9, phase: 0,
  },
  {
    id: "truong", pattern: "/dai-hoc/[slug]", label: "Hồ sơ trường",
    estimate: "~450", render: "isr", revalidate: D,
    index: true, minRows: 1, priority: 0.8, phase: 0,
  },
  {
    // Trang quan trọng nhất hệ thống về mặt traffic
    id: "truong-dc", pattern: "/dai-hoc/[slug]/diem-chuan", label: "Điểm chuẩn theo trường",
    estimate: "~450", render: "isr", revalidate: H,
    index: true, minRows: 3, priority: 0.9, phase: 0,
  },
  {
    id: "nganh-hub", pattern: "/nganh-hoc", label: "Hub ngành học",
    estimate: "1", render: "isr", revalidate: D,
    index: true, minRows: 0, priority: 0.9, phase: 0,
  },
  {
    id: "nganh", pattern: "/nganh-hoc/[slug]", label: "Chi tiết ngành",
    estimate: "~500", render: "isr", revalidate: D,
    index: true, minRows: 1, priority: 0.8, phase: 0,
  },
  {
    id: "to-hop-hub", pattern: "/to-hop-mon", label: "Hub tổ hợp môn",
    estimate: "1", render: "isr", revalidate: D,
    index: true, minRows: 0, priority: 0.8, phase: 0,
  },
  {
    id: "to-hop", pattern: "/to-hop-mon/[ma]", label: "Tổ hợp môn",
    estimate: "~40", render: "isr", revalidate: D,
    index: true, minRows: 1, priority: 0.7, phase: 0,
  },

  // ---------------------------------------------------------------- Phase 1
  {
    id: "truong-dc-nam", pattern: "/dai-hoc/[slug]/diem-chuan/[nam]",
    label: "Điểm chuẩn trường theo năm",
    estimate: "450 × 10", render: "isr", revalidate: 6 * H,
    index: true, minRows: 3, priority: 0.7, phase: 1,
  },
  {
    id: "truong-nganh", pattern: "/dai-hoc/[slug]/nganh/[nganh]",
    label: "Ngành tại trường",
    estimate: "450 × ~30", render: "isr", revalidate: D,
    index: true, minRows: 1, priority: 0.6, phase: 1,
  },
  {
    id: "nganh-dc", pattern: "/nganh-hoc/[slug]/diem-chuan",
    label: "Điểm chuẩn theo ngành",
    estimate: "~500", render: "isr", revalidate: H,
    index: true, minRows: 3, priority: 0.8, phase: 1,
  },
  {
    id: "nganh-truong", pattern: "/nganh-hoc/[slug]/truong-dao-tao",
    label: "Trường đào tạo ngành",
    estimate: "~500", render: "isr", revalidate: D,
    index: true, minRows: 3, priority: 0.7, phase: 1,
  },
  {
    id: "to-hop-nganh", pattern: "/to-hop-mon/[ma]/nganh",
    label: "Ngành xét theo tổ hợp",
    estimate: "~40", render: "isr", revalidate: D,
    index: true, minRows: 3, priority: 0.6, phase: 1,
  },
  {
    // ⭐ VŨ KHÍ LONG-TAIL
    // Truy vấn "24 điểm khối A00 học trường nào" có lượng tìm kiếm rất lớn mùa
    // xét tuyển. Mọi đối thủ đều trả về trang tìm kiếm ĐỘNG → Googlebot không
    // index được. Ta render sẵn với dữ liệu thật.
    id: "lt-diem-khoi", pattern: "/[diem]-diem-khoi-[tohop]-hoc-truong-nao",
    label: "Long-tail: X điểm khối Y",
    estimate: "16 điểm × 40 tổ hợp ≈ 640", render: "isr", revalidate: 6 * H,
    index: true, minRows: 5, priority: 0.7, phase: 1,
  },
  {
    id: "lt-diem-nganh", pattern: "/[diem]-diem-co-do-[nganh]-khong",
    label: "Long-tail: X điểm có đỗ ngành Y",
    estimate: "~2.000", render: "isr", revalidate: 6 * H,
    index: true, minRows: 5, priority: 0.6, phase: 1,
  },
  {
    id: "truong-tinh", pattern: "/truong-dai-hoc-o-[tinh]",
    label: "Trường theo tỉnh",
    estimate: "34", render: "isr", revalidate: D,
    index: true, minRows: 3, priority: 0.7, phase: 1,
  },
  {
    id: "cong-cu", pattern: "/cong-cu/[slug]", label: "Công cụ tính toán",
    estimate: "~8", render: "static",
    // Trang công cụ là tương tác, không có nội dung để xếp hạng.
    index: false, minRows: 0, priority: 0.3, phase: 1,
  },

  // ---------------------------------------------------------------- Phase 2
  {
    id: "truong-hp", pattern: "/dai-hoc/[slug]/hoc-phi", label: "Học phí",
    estimate: "~450", render: "isr", revalidate: D,
    index: true, minRows: 1, priority: 0.6, phase: 2,
  },
  {
    id: "truong-da", pattern: "/dai-hoc/[slug]/de-an-tuyen-sinh", label: "Đề án tuyển sinh",
    estimate: "~450", render: "isr", revalidate: D,
    index: true, minRows: 1, priority: 0.6, phase: 2,
  },
  {
    id: "nganh-tinh", pattern: "/nganh-[nganh]-o-[tinh]", label: "Ngành theo tỉnh",
    estimate: "ngành × 34", render: "isr", revalidate: D,
    index: true, minRows: 3, priority: 0.5, phase: 2,
  },
  {
    id: "nghe-nghiep", pattern: "/nghe-nghiep/[slug]", label: "Nghề nghiệp",
    estimate: "~300", render: "isr", revalidate: D,
    index: true, minRows: 1, priority: 0.6, phase: 2,
  },

  // ---------------------------------------------------------------- Phase 3
  {
    id: "lop10-dc", pattern: "/lop-10/[tinh]/diem-chuan/[nam]", label: "Điểm chuẩn lớp 10",
    estimate: "34 × 10", render: "isr", revalidate: 6 * H,
    index: true, minRows: 3, priority: 0.7, phase: 3,
  },
  {
    id: "lop10-truong", pattern: "/lop-10/[tinh]/truong/[slug]", label: "Trường THPT",
    estimate: "~2.000", render: "isr", revalidate: D,
    index: true, minRows: 1, priority: 0.5, phase: 3,
  },
  {
    id: "dgnl", pattern: "/danh-gia-nang-luc/[ky-thi]", label: "Đánh giá năng lực",
    estimate: "3", render: "isr", revalidate: D,
    index: true, minRows: 1, priority: 0.7, phase: 3,
  },

  // ---------------------------------------------------------------- Phase 4
  {
    id: "thpt-nam", pattern: "/diem-thi-thpt/[nam]", label: "Điểm thi THPT",
    estimate: "~10", render: "isr", revalidate: H,
    index: true, minRows: 1, priority: 0.8, phase: 4,
  },
  {
    id: "thpt-phodiem", pattern: "/diem-thi-thpt/[nam]/pho-diem/[mon]", label: "Phổ điểm",
    estimate: "10 × ~11", render: "isr", revalidate: 6 * H,
    index: true, minRows: 1, priority: 0.7, phase: 4,
  },
  {
    id: "thpt-xephang", pattern: "/diem-thi-thpt/[nam]/xep-hang", label: "Xếp hạng",
    estimate: "~10", render: "isr", revalidate: H,
    index: true, minRows: 1, priority: 0.7, phase: 4,
  },
  {
    id: "thpt-tinh", pattern: "/diem-thi-thpt/[nam]/tinh/[tinh]", label: "Thống kê theo tỉnh",
    estimate: "10 × 34", render: "isr", revalidate: 6 * H,
    index: true, minRows: 1, priority: 0.6, phase: 4,
  },
  {
    // Công cụ tra cứu điểm cá nhân — luôn động, không bao giờ index.
    // Xem tracuudiemthi_kientruc.md mục 3.2 về ràng buộc pháp lý.
    id: "tra-cuu", pattern: "/tra-cuu-diem-thi", label: "Tra cứu điểm cá nhân",
    estimate: "1", render: "dynamic",
    index: false, minRows: 0, priority: 0.3, phase: 4,
  },
] as const;

/** Phase đang bật. Tăng dần theo tiến độ Sprint. */
export const PHASE_HIEN_TAI: RouteDef["phase"] = 0;

export function getRoute(id: string): RouteDef {
  const route = ROUTES.find((r) => r.id === id);
  if (!route) {
    throw new Error(
      `Không tìm thấy route "${id}" trong manifest. ` +
        `Các id hợp lệ: ${ROUTES.map((r) => r.id).join(", ")}`
    );
  }
  return route;
}

/** Các route đã được bật ở phase hiện tại — dùng khi sinh sitemap. */
export function routesDangBat(): RouteDef[] {
  return ROUTES.filter((r) => r.phase <= PHASE_HIEN_TAI && r.index);
}
