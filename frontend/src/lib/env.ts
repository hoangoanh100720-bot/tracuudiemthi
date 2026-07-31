import { z } from "zod";

/**
 * Kiểm tra biến môi trường ngay khi khởi động — fail nhanh và rõ ràng.
 *
 * VÌ SAO CẦN
 * Dự án dùng chung một file .env cho cả frontend, backend và tools. Nếu thiếu
 * một biến, Next.js sẽ chạy bình thường rồi lỗi ở đâu đó rất xa nguồn gốc
 * (thường là "fetch failed" giữa lúc render). Kiểm tra ở đây biến lỗi đó thành
 * thông báo chỉ đúng tên biến còn thiếu.
 *
 * 🔒 RANH GIỚI BẢO MẬT
 * Quá trình build có quyền đọc TOÀN BỘ .env — bao gồm cả POSTGRES_PASSWORD.
 * Schema dưới đây là danh sách trắng: chỉ những biến ghi ở đây mới được code
 * frontend chạm tới. Bí mật của backend không bao giờ được thêm vào.
 */

/** Biến chỉ dùng phía server — KHÔNG BAO GIỜ lộ ra trình duyệt. */
const serverSchema = z.object({
  API_INTERNAL_URL: z.string().url("API_INTERNAL_URL phải là URL hợp lệ"),
  API_INTERNAL_TOKEN: z.string().min(1, "Thiếu API_INTERNAL_TOKEN trong .env"),
  REVALIDATE_SECRET: z.string().min(1, "Thiếu REVALIDATE_SECRET trong .env"),
});

/**
 * Biến công khai — ⚠️ được nhúng thẳng vào JS bundle, ai cũng đọc được.
 * Phải khai báo trùng khớp với khối `env` trong next.config.ts.
 */
const clientSchema = z.object({
  NEXT_PUBLIC_SITE_URL: z.string().url("NEXT_PUBLIC_SITE_URL phải là URL hợp lệ"),
  NEXT_PUBLIC_SITE_NAME: z.string().min(1).default("Tra cứu điểm thi"),
  NEXT_PUBLIC_GA_ID: z.string().optional().default(""),
  NEXT_PUBLIC_ADSENSE_CLIENT: z.string().optional().default(""),

  // Kênh tư vấn CỦA SITE — dùng khi thí sinh hỏi về cách nộp hồ sơ, quy chế,
  // chọn nguyện vọng: những câu hỏi không thuộc riêng một trường nào.
  // Để rỗng thì nút liên hệ chỉ hiện kênh chính thức của trường.
  NEXT_PUBLIC_ZALO_OA: z.string().optional().default(""),
  NEXT_PUBLIC_FACEBOOK_PAGE: z.string().optional().default(""),
  NEXT_PUBLIC_HOTLINE: z.string().optional().default(""),
});

function doc<T extends z.ZodTypeAny>(schema: T, nguon: unknown, nhan: string): z.infer<T> {
  const kq = schema.safeParse(nguon);
  if (!kq.success) {
    const chiTiet = kq.error.issues
      .map((i) => `  • ${i.path.join(".")}: ${i.message}`)
      .join("\n");
    throw new Error(
      `\n❌ Cấu hình môi trường ${nhan} không hợp lệ:\n${chiTiet}\n\n` +
        `Kiểm tra file .env ở gốc repo. Tham khảo .env.example.\n`
    );
  }
  return kq.data;
}

/**
 * Biến phía client. An toàn khi dùng ở bất cứ đâu.
 * Phải viết `process.env.TÊN_ĐẦY_ĐỦ` — Next thay thế theo văn bản lúc build nên
 * không thể truy cập động kiểu process.env[key].
 */
export const clientEnv = doc(
  clientSchema,
  {
    NEXT_PUBLIC_SITE_URL: process.env.NEXT_PUBLIC_SITE_URL,
    NEXT_PUBLIC_SITE_NAME: process.env.NEXT_PUBLIC_SITE_NAME,
    NEXT_PUBLIC_GA_ID: process.env.NEXT_PUBLIC_GA_ID,
    NEXT_PUBLIC_ADSENSE_CLIENT: process.env.NEXT_PUBLIC_ADSENSE_CLIENT,
    NEXT_PUBLIC_ZALO_OA: process.env.NEXT_PUBLIC_ZALO_OA,
    NEXT_PUBLIC_FACEBOOK_PAGE: process.env.NEXT_PUBLIC_FACEBOOK_PAGE,
    NEXT_PUBLIC_HOTLINE: process.env.NEXT_PUBLIC_HOTLINE,
  },
  "phía client"
);

/**
 * Biến phía server. Gọi hàm này CHỈ trong Server Component, Route Handler hoặc
 * Server Action. Gọi ở client sẽ ném lỗi ngay — đây là hàng rào cố ý.
 */
export function serverEnv() {
  if (typeof window !== "undefined") {
    throw new Error(
      "serverEnv() bị gọi ở phía client. Biến server chứa bí mật và " +
        "không bao giờ được gửi xuống trình duyệt."
    );
  }
  return doc(
    serverSchema,
    {
      API_INTERNAL_URL: process.env.API_INTERNAL_URL,
      API_INTERNAL_TOKEN: process.env.API_INTERNAL_TOKEN,
      REVALIDATE_SECRET: process.env.REVALIDATE_SECRET,
    },
    "phía server"
  );
}
