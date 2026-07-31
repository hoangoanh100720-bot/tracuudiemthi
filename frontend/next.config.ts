import path from "node:path";
import { config as loadEnv } from "dotenv";
import type { NextConfig } from "next";

/**
 * ⚠️ BẪY KỸ THUẬT QUAN TRỌNG
 *
 * Next.js CHỈ tự đọc file .env nằm trong thư mục frontend/. Dự án này dùng MỘT
 * file .env duy nhất ở gốc repo (dùng chung với backend và tools), nên phải nạp
 * thủ công ở đây — trước khi Next đọc bất kỳ biến nào.
 */
loadEnv({ path: path.resolve(__dirname, "../.env") });

const nextConfig: NextConfig = {
  reactStrictMode: true,

  /**
   * ⚠️ Biến NEXT_PUBLIC_* PHẢI liệt kê tường minh ở đây thì mới được nhúng vào
   * bundle phía client. Vì .env được nạp thủ công (ở trên) chứ không qua cơ chế
   * mặc định của Next, việc tự động nhận diện NEXT_PUBLIC_ KHÔNG hoạt động.
   *
   * Thiếu dòng nào ở đây → biến đó là `undefined` trên trình duyệt, dù .env có
   * giá trị đầy đủ. Đây là lỗi rất khó lần ra nên phải giữ danh sách này đồng bộ
   * với src/lib/env.ts.
   *
   * 🔒 TUYỆT ĐỐI không thêm biến bí mật vào đây. Mọi thứ trong khối này đều
   * hiển thị công khai trong JS bundle mà ai cũng xem được.
   */
  env: {
    NEXT_PUBLIC_SITE_URL: process.env.NEXT_PUBLIC_SITE_URL ?? "",
    NEXT_PUBLIC_SITE_NAME: process.env.NEXT_PUBLIC_SITE_NAME ?? "",
    NEXT_PUBLIC_GA_ID: process.env.NEXT_PUBLIC_GA_ID ?? "",
    NEXT_PUBLIC_ADSENSE_CLIENT: process.env.NEXT_PUBLIC_ADSENSE_CLIENT ?? "",
    NEXT_PUBLIC_ZALO_OA: process.env.NEXT_PUBLIC_ZALO_OA ?? "",
    NEXT_PUBLIC_FACEBOOK_PAGE: process.env.NEXT_PUBLIC_FACEBOOK_PAGE ?? "",
    NEXT_PUBLIC_HOTLINE: process.env.NEXT_PUBLIC_HOTLINE ?? "",
  },

  images: {
    formats: ["image/avif", "image/webp"],
  },

  /**
   * GIỚI HẠN ĐỒNG THỜI KHI PRERENDER
   *
   * Build sinh tĩnh ~555 trang, và sẽ lên hàng chục nghìn khi bật các phase sau
   * của routes.manifest.ts. Mỗi trang là một lượt gọi FastAPI, nên mặc định của
   * Next tạo ra một đợt dồn dập lên một tiến trình uvicorn duy nhất.
   *
   * 📌 Đây là hàng rào phòng xa, KHÔNG phải cách chữa cho lỗi build từng gặp.
   * Lỗi "UND_ERR_SOCKET / ECONNREFUSED" hồi trước có nguyên nhân khác hẳn: một
   * lỗi của asyncio ProactorEventLoop trên Windows làm chết vòng accept của
   * API. Đã vá ở backend/api/main.py — xem khối chú thích WinError 64 ở đó.
   *
   * Giữ giới hạn này vì hai lý do vẫn còn đúng: API chạy một worker, và Redis
   * có thể chưa bật ở máy phát triển (khi đó mọi lượt gọi đều xuống Postgres).
   * Build chậm hơn một chút đổi lấy build không đứt — đánh đổi đúng, vì build
   * hỏng thì chặn toàn bộ deploy.
   */
  experimental: {
    staticGenerationMaxConcurrency: 4,
    staticGenerationRetryCount: 3,
  },

  // Cho phép import từ backend/shared nếu cần dùng chung hằng số về sau
  outputFileTracingRoot: path.resolve(__dirname, ".."),

  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        ],
      },
    ];
  },
};

export default nextConfig;
