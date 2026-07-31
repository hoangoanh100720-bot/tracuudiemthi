/**
 * CÔNG CỤ TÍNH ĐIỂM XÉT TUYỂN
 * URL: /cong-cu/tinh-diem-xet-tuyen
 * Render: tĩnh (toàn bộ tính toán chạy ở trình duyệt, không gọi API)
 *
 * ⚠️ NOINDEX — xem routes.manifest.ts, route "cong-cu". Trang tương tác không có
 * nội dung để xếp hạng. Vẫn `follow` để Googlebot đi tiếp sang trang dữ liệu.
 *
 * Server Component bọc ngoài chỉ để khai báo metadata; phần tính toán nằm ở
 * BangTinhDiem (Client Component). Tách như vậy để metadata vẫn được sinh ở
 * server — "use client" ở đầu file page.tsx sẽ làm `export const metadata` bị
 * bỏ qua không báo lỗi, một cái bẫy rất khó phát hiện.
 */

import type { Metadata } from "next";
import Link from "next/link";

import { BangTinhDiem } from "@/components/BangTinhDiem";
import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";

import styles from "./page.module.css";

export const metadata: Metadata = {
  title: "Tính điểm xét tuyển đại học 2026",
  description:
    "Tính điểm xét tuyển theo tổ hợp môn, cộng điểm ưu tiên khu vực và đối tượng " +
    "theo đúng công thức giảm tuyến tính của quy chế hiện hành.",
  alternates: { canonical: "/cong-cu/tinh-diem-xet-tuyen" },
  robots: { index: false, follow: true },
};

export default function TrangTinhDiem() {
  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Công cụ", path: "/cong-cu" },
    { name: "Tính điểm xét tuyển", path: "/cong-cu/tinh-diem-xet-tuyen" },
  ];

  return (
    <div className="container">
      <Breadcrumbs items={duongDan} />

      <PageHeader
        eyebrow={<Link href="/cong-cu">Công cụ</Link>}
        title="Tính điểm xét tuyển"
        lead="Nhập điểm ba môn, chọn khu vực và đối tượng ưu tiên. Kết quả tính theo đúng công thức giảm tuyến tính của quy chế hiện hành."
      />

      <BangTinhDiem />

      {/* Phần giải thích đặt SAU công cụ, không phải trước.
          Người vào đây muốn tính ngay; bắt đọc một bài giảng trước khi thấy ô
          nhập là cách nhanh nhất khiến họ bấm back. */}
      <section className={`prose ${styles.giaiThich}`} aria-labelledby="cach-tinh">
        <h2 id="cach-tinh">Điểm ưu tiên được tính thế nào</h2>

        <p>
          Từ mùa tuyển sinh 2023, điểm ưu tiên <strong>không còn được cộng thẳng</strong>.
          Thí sinh có tổng điểm ba môn từ 22,5 trở lên chỉ được cộng một phần, giảm
          dần về 0 khi đạt 30 điểm:
        </p>

        <p className={styles.congThuc}>
          điểm ưu tiên thực nhận = mức ưu tiên × (30 − tổng điểm ba môn) ÷ 7,5
        </p>

        <p>
          Quy định này để thí sinh điểm rất cao không vượt lên trên thí sinh đạt
          30/30 nhờ điểm cộng. Hầu hết công cụ tính điểm trên mạng vẫn cộng thẳng
          theo lối cũ nên cho kết quả <strong>cao hơn thực tế</strong> — đủ để dẫn
          tới chọn sai nguyện vọng.
        </p>

        <h3>Ví dụ</h3>
        <p>
          Thí sinh 24 điểm ba môn, khu vực 1 (0,75) và không thuộc đối tượng ưu tiên:
          vì 24 ≥ 22,5 nên điểm ưu tiên chỉ còn 0,75 × (30 − 24) ÷ 7,5 =
          <strong> 0,6</strong>. Điểm xét tuyển là <strong>24,6</strong>, không phải 24,75.
        </p>

        <h3>Lưu ý</h3>
        <ul>
          <li>
            Khu vực ưu tiên xác định theo <strong>nơi học THPT</strong>, không theo
            hộ khẩu thường trú.
          </li>
          <li>
            Một số trường và một số ngành có <strong>môn nhân hệ số</strong> hoặc
            thang điểm riêng. Kết quả ở đây là thang 30 chuẩn — hãy đối chiếu với
            đề án tuyển sinh của trường bạn nhắm tới.
          </li>
          <li>
            Công cụ này mang tính tham khảo. Con số quyết định là con số trên hệ
            thống xét tuyển của Bộ GD&amp;ĐT.
          </li>
        </ul>

        <p>
          Xem thêm <Link href="/diem-chuan">điểm chuẩn các trường</Link> để so mức
          điểm vừa tính với thực tế những năm trước.
        </p>
      </section>
    </div>
  );
}
