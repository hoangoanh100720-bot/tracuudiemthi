import { clientEnv } from "@/lib/env";
import { routesDangBat } from "@/lib/seo/routes.manifest";

/**
 * SITEMAP INDEX
 * URL: /sitemap.xml
 *
 * Hệ thống có ~500.000 URL. Google giới hạn 50.000 URL mỗi file sitemap, nên
 * phải dùng sitemap index trỏ tới nhiều file con — mỗi route một file.
 *
 * Chỉ liệt kê các route ĐÃ BẬT ở phase hiện tại (xem PHASE_HIEN_TAI trong
 * routes.manifest.ts). Roll-out theo đợt để Google hấp thụ dần thay vì đổ
 * nửa triệu URL cùng lúc — cách đó dễ bị đánh giá là site chất lượng thấp.
 */

export const revalidate = 3600;

export async function GET() {
  const site = clientEnv.NEXT_PUBLIC_SITE_URL;
  const routes = routesDangBat();

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${routes
  .map(
    (r) => `  <sitemap>
    <loc>${site}/sitemaps/${r.id}.xml</loc>
  </sitemap>`
  )
  .join("\n")}
</sitemapindex>`;

  return new Response(xml, {
    headers: {
      "Content-Type": "application/xml; charset=utf-8",
      // Cho Cloudflare cache 1 giờ, và phục vụ bản cũ trong lúc làm mới —
      // sitemap không bao giờ được trả lỗi cho Googlebot.
      "Cache-Control": "public, max-age=3600, stale-while-revalidate=86400",
    },
  });
}
