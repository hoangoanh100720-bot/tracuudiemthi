/**
 * WEB APP MANIFEST
 * URL: /manifest.webmanifest (Next.js sinh tự động từ file này)
 *
 * VÌ SAO CẦN, cụ thể cho site này:
 * Phần lớn học sinh vào site bằng điện thoại và quay lại nhiều lần trong mùa
 * tuyển sinh. Có manifest thì Chrome/Safari mời họ "Thêm vào màn hình chính" —
 * lần sau vào trực tiếp, không qua Google. Đó là kênh traffic không phụ thuộc
 * thứ hạng tìm kiếm, thứ duy nhất không thể bị thuật toán lấy đi.
 *
 * Đây cũng là một hạng mục trong Lighthouse PWA/Best-practices.
 */

import type { MetadataRoute } from "next";

import { clientEnv } from "@/lib/env";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: `${clientEnv.NEXT_PUBLIC_SITE_NAME} — Điểm chuẩn & tuyển sinh`,
    // short_name hiện dưới icon ở màn hình chính. Quá 12 ký tự sẽ bị cắt bằng
    // dấu "…" trên Android, nên phải tự cắt cho gọn ngay từ đây.
    short_name: "Điểm thi",
    description:
      "Tra cứu điểm chuẩn đại học 10 năm, điểm thi THPT, tổ hợp môn và công cụ " +
      "tính điểm xét tuyển.",
    start_url: "/",
    display: "standalone",
    lang: "vi",
    dir: "ltr",
    // Khớp với themeColor trong layout.tsx — lệch nhau sẽ tạo một vệt màu lạ
    // ở thanh trạng thái khi mở từ màn hình chính.
    background_color: "#fbf7f0",
    theme_color: "#fbf7f0",
    categories: ["education", "reference"],
    icons: [
      { src: "/icon.svg", sizes: "any", type: "image/svg+xml" },
      // maskable: Android cắt icon theo hình của hãng (tròn, vuông tròn góc…).
      // Không khai báo purpose này thì icon bị cắt mất phần rìa.
      { src: "/icon.svg", sizes: "any", type: "image/svg+xml", purpose: "maskable" },
    ],
    shortcuts: [
      { name: "Điểm chuẩn đại học", url: "/diem-chuan" },
      { name: "Tính điểm xét tuyển", url: "/cong-cu/tinh-diem-xet-tuyen" },
      { name: "Tra theo mức điểm", url: "/tim-kiem" },
    ],
  };
}
