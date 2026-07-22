import type { Metadata, Viewport } from "next";
import { Be_Vietnam_Pro, Lora } from "next/font/google";

import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";
import { clientEnv } from "@/lib/env";
import { organizationJsonLd, websiteJsonLd } from "@/lib/seo/jsonld";

import "./globals.css";

/**
 * CHỮ
 *
 * Be Vietnam Pro — font UI/body. Chọn vì được thiết kế riêng cho tiếng Việt:
 * dấu thanh đặt cân đối, không bị chồng lên dấu mũ ở các chữ như "ế", "ữ", "ợ".
 * Phần lớn font phương Tây xử lý tổ hợp hai dấu của tiếng Việt rất tệ.
 *
 * Lora — font serif cho tiêu đề. Tạo chất editorial ấm áp, tách site khỏi cảm
 * giác "bảng điều khiển" khô khan mà các đối thủ đang có. Cũng hỗ trợ đầy đủ
 * dấu tiếng Việt.
 *
 * Cả hai đều self-host qua next/font (không gọi Google Fonts lúc chạy) —
 * bắt buộc để tránh chặn render và tránh lộ IP người dùng sang bên thứ ba.
 */
const sans = Be_Vietnam_Pro({
  subsets: ["vietnamese", "latin"],
  weight: ["400", "500", "600"],
  variable: "--font-sans-loaded",
  display: "swap",
});

const serif = Lora({
  subsets: ["vietnamese", "latin"],
  weight: ["500", "600"],
  variable: "--font-serif-loaded",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL(clientEnv.NEXT_PUBLIC_SITE_URL),
  title: {
    default: "Tra cứu điểm chuẩn đại học, điểm thi THPT",
    // %s là title của từng trang; hậu tố giữ ngắn để không ăn mất 60 ký tự
    // hiển thị trên kết quả tìm kiếm.
    template: "%s | Tra cứu điểm thi",
  },
  description:
    "Tra cứu điểm chuẩn đại học tất cả các trường, điểm thi tốt nghiệp THPT, " +
    "phổ điểm và thông tin tuyển sinh. Dữ liệu 10 năm, cập nhật liên tục.",
  alternates: { canonical: "/" },
  robots: { index: true, follow: true },
  openGraph: {
    type: "website",
    locale: "vi_VN",
    siteName: clientEnv.NEXT_PUBLIC_SITE_NAME,
  },
};

export const viewport: Viewport = {
  // Hai giá trị để thanh địa chỉ trình duyệt đổi màu theo chế độ sáng/tối,
  // giữ cảm giác liền mạch với nền giấy ấm của trang.
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "hsl(38 44% 97.5%)" },
    { media: "(prefers-color-scheme: dark)", color: "hsl(28 16% 8.5%)" },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi" className={`${sans.variable} ${serif.variable}`}>
      <body>
        {/* SEO: schema toàn site, khai báo một lần ở layout gốc.
            WebSite + SearchAction cho phép Google hiển thị ô tìm kiếm
            ngay trong kết quả tìm kiếm (sitelinks searchbox). */}
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(organizationJsonLd()) }}
        />
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(websiteJsonLd()) }}
        />

        {/* Bỏ qua phần điều hướng — bắt buộc cho người dùng bàn phím,
            đặc biệt quan trọng vì header có nhiều liên kết. */}
        <a href="#noi-dung" className="skip-link">
          Bỏ qua, tới nội dung chính
        </a>

        <Header />
        <main id="noi-dung">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
