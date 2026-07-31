import { layRouteParams } from "@/lib/api";
import { clientEnv } from "@/lib/env";
import { getRoute } from "@/lib/seo/routes.manifest";

/**
 * SITEMAP CHO MỘT ROUTE
 * URL: /sitemaps/[id].xml — ví dụ /sitemaps/truong-dc.xml
 *
 * Sinh URL thật từ Route Params API. Đây là nơi manifest (~29 khai báo) biến
 * thành hàng trăm nghìn URL cụ thể.
 *
 * HAI QUY TẮC SỐNG CÒN
 *
 * 1. `lastmod` LẤY TỪ updated_at TRONG DATABASE, không bao giờ dùng now().
 *    Google đối chiếu lastmod với nội dung thật; khai man khiến toàn bộ sitemap
 *    mất độ tin cậy và Google bắt đầu bỏ qua tín hiệu này.
 *
 * 2. Trang chưa đủ dữ liệu (`rows < minRows`) KHÔNG được vào sitemap.
 *    Đưa trang rỗng vào sitemap là chủ động mời Google index nội dung mỏng.
 */

export const revalidate = 3600;

function escapeXml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/** Điền tham số vào pattern: /dai-hoc/[slug]/diem-chuan → /dai-hoc/bach-khoa/diem-chuan */
function dienPattern(pattern: string, params: Record<string, string>): string {
  return pattern.replace(/\[(\w+)\]/g, (_, ten) => params[ten] ?? "");
}

export async function GET(
  _req: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params;
  // Route được gọi là /sitemaps/truong-dc.xml → bỏ đuôi .xml
  const routeId = id.replace(/\.xml$/, "");

  let route;
  try {
    route = getRoute(routeId);
  } catch {
    return new Response("Không tìm thấy route", { status: 404 });
  }

  if (!route.index) {
    // Route noindex không có sitemap. Trả 404 thay vì file rỗng để phát hiện
    // ngay nếu có chỗ nào lỡ trỏ tới.
    return new Response("Route này không được index", { status: 404 });
  }

  const site = clientEnv.NEXT_PUBLIC_SITE_URL;
  const urls: string[] = [];

  try {
    let cursor: string | undefined;
    let vongLap = 0;

    do {
      // Truyền cursor sang lần gọi kế tiếp — thiếu tham số này thì vòng lặp
      // luôn nhận lại đúng trang đầu và sitemap chỉ có 5000 URL đầu tiên.
      const kq = await layRouteParams(routeId, 5000, cursor);

      for (const item of kq.items) {
        // ⭐ CHỐNG NỘI DUNG MỎNG — bỏ qua trang chưa đủ dữ liệu
        if (item.rows < route.minRows) continue;

        const path = dienPattern(route.pattern, item.params);
        urls.push(
          `  <url>
    <loc>${escapeXml(site + path)}</loc>
    <lastmod>${item.lastmod}</lastmod>
    <priority>${route.priority.toFixed(1)}</priority>
  </url>`
        );
      }

      cursor = kq.next_cursor ?? undefined;
      vongLap++;

      // Chặn vòng lặp vô hạn nếu API trả cursor lỗi. 10 vòng × 5000 = 50.000 URL,
      // đúng bằng giới hạn của một file sitemap nên dừng ở đây là hợp lý.
      if (vongLap >= 10) break;
    } while (cursor);
  } catch (err) {
    console.error(`[sitemap] Lỗi khi sinh ${routeId}:`, err);
    // Trả sitemap rỗng thay vì lỗi 500 — Googlebot gặp 500 nhiều lần sẽ giảm
    // tần suất crawl toàn site, thiệt hại lớn hơn nhiều so với một file rỗng.
    return new Response(
      `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>`,
      { headers: { "Content-Type": "application/xml; charset=utf-8" } }
    );
  }

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls.join("\n")}
</urlset>`;

  return new Response(xml, {
    headers: {
      "Content-Type": "application/xml; charset=utf-8",
      "Cache-Control": "public, max-age=3600, stale-while-revalidate=86400",
    },
  });
}
