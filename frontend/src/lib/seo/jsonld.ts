/**
 * Builder cho dữ liệu có cấu trúc schema.org (JSON-LD).
 *
 * Dữ liệu có cấu trúc là cách nói cho Google biết một trang CHỨA GÌ, thay vì để
 * nó tự đoán từ HTML. Với site dữ liệu như thế này, đó là khác biệt giữa một
 * dòng kết quả thường và một kết quả nổi bật có bảng điểm hiển thị ngay.
 *
 * Mỗi hàm dưới đây ghi rõ loại schema và LÝ DO chọn loại đó.
 */

import { clientEnv } from "@/lib/env";

const SITE = clientEnv.NEXT_PUBLIC_SITE_URL;
const TEN_SITE = clientEnv.NEXT_PUBLIC_SITE_NAME;

function url(path: string): string {
  return new URL(path, SITE).toString();
}

/**
 * Organization — danh tính của site.
 * Khai báo một lần ở layout gốc. Góp phần vào E-E-A-T: Google cần biết ai đứng
 * sau dữ liệu thì mới tin tưởng nội dung mang tính tra cứu.
 */
export function organizationJsonLd() {
  return {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: TEN_SITE,
    url: SITE,
    logo: url("/logo.png"),
    description:
      "Nền tảng tra cứu điểm chuẩn đại học, điểm thi THPT và thông tin tuyển sinh Việt Nam",
  };
}

/**
 * WebSite + SearchAction.
 * SearchAction cho phép Google hiển thị ô tìm kiếm của site ngay trong trang
 * kết quả (sitelinks searchbox) — chiếm nhiều diện tích hơn và tăng tỉ lệ nhấp.
 */
export function websiteJsonLd() {
  return {
    "@context": "https://schema.org",
    "@type": "WebSite",
    name: TEN_SITE,
    url: SITE,
    inLanguage: "vi-VN",
    potentialAction: {
      "@type": "SearchAction",
      target: {
        "@type": "EntryPoint",
        urlTemplate: url("/tim-kiem?q={search_term_string}"),
      },
      "query-input": "required name=search_term_string",
    },
  };
}

/**
 * BreadcrumbList — đường dẫn phân cấp.
 * Đặt trên MỌI trang. Google thay URL thô bằng chuỗi breadcrumb dễ đọc trong
 * kết quả tìm kiếm, và nó giúp Google hiểu cấu trúc phân cấp của 500.000 trang.
 */
export function breadcrumbJsonLd(items: { name: string; path: string }[]) {
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: items.map((item, i) => ({
      "@type": "ListItem",
      position: i + 1,
      name: item.name,
      item: url(item.path),
    })),
  };
}

/**
 * CollegeOrUniversity — trang hồ sơ trường.
 * Dùng loại cụ thể này thay vì Organization chung chung, vì nó cho phép khai báo
 * các thuộc tính riêng của cơ sở giáo dục và đủ điều kiện hiển thị knowledge panel.
 */
export function universityJsonLd(truong: {
  ten: string;
  slug: string;
  moTa?: string;
  website?: string;
  logo?: string;
  namThanhLap?: number;
  tinh?: string;
}) {
  return {
    "@context": "https://schema.org",
    "@type": "CollegeOrUniversity",
    name: truong.ten,
    url: url(`/dai-hoc/${truong.slug}`),
    ...(truong.moTa && { description: truong.moTa }),
    ...(truong.website && { sameAs: truong.website }),
    ...(truong.logo && { logo: truong.logo }),
    ...(truong.namThanhLap && { foundingDate: String(truong.namThanhLap) }),
    ...(truong.tinh && {
      address: {
        "@type": "PostalAddress",
        addressRegion: truong.tinh,
        addressCountry: "VN",
      },
    }),
  };
}

/**
 * Dataset — bảng điểm chuẩn.
 *
 * Đây là lựa chọn có chủ đích và là lợi thế so với đối thủ: điểm chuẩn ĐÚNG NGHĨA
 * là một tập dữ liệu, và Google có kênh riêng cho dữ liệu (Dataset Search).
 * Không đối thủ nào đánh dấu bảng điểm của họ như vậy.
 *
 * `temporalCoverage` và `dateModified` báo cho Google biết dữ liệu này được cập
 * nhật thường xuyên — yếu tố quan trọng với truy vấn theo mùa như tuyển sinh.
 */
export function benchmarkDatasetJsonLd(opts: {
  tenTruong: string;
  slug: string;
  namBatDau: number;
  namKetThuc: number;
  capNhatLuc: string;
  soBanGhi: number;
}) {
  return {
    "@context": "https://schema.org",
    "@type": "Dataset",
    name: `Điểm chuẩn ${opts.tenTruong} ${opts.namBatDau}–${opts.namKetThuc}`,
    description:
      `Điểm chuẩn trúng tuyển tất cả các ngành của ${opts.tenTruong} ` +
      `từ năm ${opts.namBatDau} đến ${opts.namKetThuc}, theo từng phương thức xét tuyển.`,
    url: url(`/dai-hoc/${opts.slug}/diem-chuan`),
    temporalCoverage: `${opts.namBatDau}/${opts.namKetThuc}`,
    dateModified: opts.capNhatLuc,
    inLanguage: "vi-VN",
    creator: { "@type": "Organization", name: TEN_SITE, url: SITE },
    variableMeasured: "Điểm chuẩn trúng tuyển",
  };
}

/**
 * FAQPage — câu hỏi thường gặp.
 *
 * Sinh TỰ ĐỘNG từ dữ liệu thật ("Điểm chuẩn X năm 2026 là bao nhiêu?" → trả lời
 * bằng con số trong database). Đây là cách rẻ nhất để chiếm thêm diện tích trên
 * trang kết quả tìm kiếm.
 *
 * ⚠️ Chỉ dùng khi câu hỏi và câu trả lời CÓ THẬT trên trang. Đánh dấu FAQ cho
 * nội dung không hiển thị là vi phạm chính sách của Google và có thể bị phạt.
 */
export function faqJsonLd(items: { hoi: string; dap: string }[]) {
  return {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: items.map((item) => ({
      "@type": "Question",
      name: item.hoi,
      acceptedAnswer: { "@type": "Answer", text: item.dap },
    })),
  };
}

/**
 * Course — trang ngành đào tạo tại một trường.
 * `provider` nối ngành với trường, giúp Google hiểu quan hệ giữa hai thực thể.
 */
export function courseJsonLd(opts: {
  tenNganh: string;
  moTa: string;
  tenTruong: string;
  duongDan: string;
}) {
  return {
    "@context": "https://schema.org",
    "@type": "Course",
    name: opts.tenNganh,
    description: opts.moTa,
    url: url(opts.duongDan),
    inLanguage: "vi-VN",
    provider: {
      "@type": "CollegeOrUniversity",
      name: opts.tenTruong,
    },
  };
}
