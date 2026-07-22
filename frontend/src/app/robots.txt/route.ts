import { clientEnv } from "@/lib/env";

/**
 * robots.txt
 *
 * Mục tiêu: hướng crawl budget của Googlebot vào trang DỮ LIỆU, tránh phí vào
 * trang công cụ và tham số theo dõi. Ở quy mô 500.000 URL, crawl budget là tài
 * nguyên hữu hạn thật sự — Googlebot không crawl hết site mỗi ngày.
 */

export const revalidate = 86400;

export function GET() {
  const site = clientEnv.NEXT_PUBLIC_SITE_URL;

  // Chặn index ở môi trường không phải production. Đây là biện pháp bảo vệ
  // quan trọng: staging bị Google index sẽ tạo nội dung trùng lặp với
  // production và cả hai cùng bị tụt hạng.
  const laProduction = site.includes("://") && !site.includes("localhost");

  const noiDung = laProduction
    ? `User-agent: *
Allow: /

# Trang công cụ: tương tác, không có nội dung để xếp hạng
Disallow: /cong-cu/
Disallow: /tra-cuu-diem-thi

# API nội bộ
Disallow: /api/

# Tham số theo dõi tạo vô số biến thể URL của cùng một trang
Disallow: /*?utm_
Disallow: /*?fbclid
Disallow: /*?gclid

# Trang tìm kiếm sinh URL vô hạn theo từ khoá — chặn để không phí crawl budget
Disallow: /tim-kiem

Sitemap: ${site}/sitemap.xml
`
    : `User-agent: *
Disallow: /
`;

  return new Response(noiDung, {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "public, max-age=86400",
    },
  });
}
