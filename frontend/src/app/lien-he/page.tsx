/**
 * LIÊN HỆ
 * URL: /lien-he
 * Render: tĩnh
 *
 * Bắt buộc phải có, vì ba lý do độc lập nhau:
 *   1. E-E-A-T — Google cần thấy có người thật chịu trách nhiệm sau dữ liệu
 *   2. Điều kiện của Google AdSense (site phải có cách liên hệ rõ ràng)
 *   3. Kênh nhận báo lỗi dữ liệu — vòng phản hồi chất lượng thật sự
 *
 * ⚠️ Các kênh liên hệ đọc từ .env và CHỈ hiện khi có giá trị. Render nút Zalo
 * trỏ tới chuỗi rỗng là tạo liên kết chết cho cả người dùng lẫn Googlebot.
 */

import type { Metadata } from "next";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { clientEnv } from "@/lib/env";
import { breadcrumbJsonLd } from "@/lib/seo/jsonld";

import styles from "./page.module.css";

export const metadata: Metadata = {
  title: "Liên hệ",
  description:
    "Liên hệ để báo lỗi dữ liệu điểm chuẩn, góp ý về nội dung hoặc đề nghị hợp tác.",
  alternates: { canonical: "/lien-he" },
};

export default function TrangLienHe() {
  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Liên hệ", path: "/lien-he" },
  ];

  // Lọc bỏ kênh chưa cấu hình ngay tại đây thay vì kiểm tra rải rác trong JSX.
  const kenh = [
    clientEnv.NEXT_PUBLIC_HOTLINE && {
      nhan: "Hotline",
      giaTri: clientEnv.NEXT_PUBLIC_HOTLINE,
      href: `tel:${clientEnv.NEXT_PUBLIC_HOTLINE.replace(/\s/g, "")}`,
    },
    clientEnv.NEXT_PUBLIC_ZALO_OA && {
      nhan: "Zalo",
      giaTri: "Nhắn tin qua Zalo",
      href: `https://zalo.me/${clientEnv.NEXT_PUBLIC_ZALO_OA}`,
    },
    clientEnv.NEXT_PUBLIC_FACEBOOK_PAGE && {
      nhan: "Facebook",
      giaTri: "Nhắn tin qua Facebook",
      href: clientEnv.NEXT_PUBLIC_FACEBOOK_PAGE,
    },
  ].filter(Boolean) as { nhan: string; giaTri: string; href: string }[];

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd(duongDan)) }}
      />

      <div className="container">
        <Breadcrumbs items={duongDan} />

        <PageHeader
          eyebrow="Liên hệ"
          title="Gửi tin cho chúng tôi"
          lead="Báo lỗi dữ liệu, góp ý nội dung hoặc đề nghị hợp tác — tin nhắn nào cũng được đọc."
        />

        {kenh.length > 0 && (
          <ul className={styles.kenh}>
            {kenh.map((k) => (
              <li key={k.nhan}>
                <a
                  href={k.href}
                  className={`card card-link ${styles.kenhItem}`}
                  // rel="noopener" bắt buộc với mọi liên kết target="_blank":
                  // thiếu nó, trang đích truy cập được window.opener của ta.
                  {...(k.href.startsWith("http")
                    ? { target: "_blank", rel: "noopener noreferrer" }
                    : {})}
                >
                  <span className={styles.kenhNhan}>{k.nhan}</span>
                  <span className={styles.kenhGiaTri}>{k.giaTri}</span>
                </a>
              </li>
            ))}
          </ul>
        )}

        <div className={`prose ${styles.noiDung}`}>
          <h2>Báo lỗi dữ liệu</h2>
          <p>
            Đây là loại tin nhắn chúng tôi ưu tiên nhất. Để xử lý nhanh, xin ghi rõ:
          </p>
          <ul>
            <li>Tên trường và tên ngành</li>
            <li>Năm của số liệu bị sai</li>
            <li>Con số đang hiển thị và con số đúng</li>
            <li>Đường dẫn tới công bố chính thức của trường, nếu bạn có</li>
          </ul>
          <p>
            Mỗi báo cáo đều được đối chiếu lại với nguồn gốc. Dữ liệu sai sẽ được
            sửa hoặc gỡ xuống — xem{" "}
            <a href="/nguon-du-lieu">quy trình kiểm chứng dữ liệu</a>.
          </p>

          <h2>Hợp tác và quảng cáo</h2>
          <p>
            Chúng tôi nhận hợp tác về nội dung hướng nghiệp và tuyển sinh với các
            trường. Nội dung có tài trợ luôn được ghi nhãn rõ ràng và không bao giờ
            làm thay đổi số liệu điểm chuẩn hiển thị trên trang.
          </p>

          <h2>Chúng tôi không làm gì</h2>
          <p>
            Chúng tôi <strong>không</strong> nhận tra cứu điểm cá nhân theo số báo
            danh qua tin nhắn, và <strong>không</strong> lưu trữ điểm thi cá nhân
            của thí sinh. Điểm cá nhân xin tra tại cổng chính thức của Bộ GD&amp;ĐT
            hoặc Sở GD&amp;ĐT nơi bạn dự thi.
          </p>
        </div>
      </div>
    </>
  );
}
