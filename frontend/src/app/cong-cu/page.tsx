/**
 * HUB CÔNG CỤ
 * URL: /cong-cu
 * Render: tĩnh (danh sách công cụ là nội dung cố định)
 *
 * ⚠️ NOINDEX — xem routes.manifest.ts, route "cong-cu".
 * Trang công cụ mang tính tương tác, không có nội dung để xếp hạng. Để Google
 * index sẽ làm loãng chất lượng trung bình của site mà không đem lại traffic.
 * Vẫn để `follow` để Googlebot đi tiếp sang các trang dữ liệu được liên kết.
 */

import type { Metadata } from "next";
import Link from "next/link";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { CONG_CU } from "@/lib/cong-cu";

import styles from "./page.module.css";

export const metadata: Metadata = {
  title: "Công cụ tính điểm xét tuyển đại học",
  description:
    "Bộ công cụ tính điểm xét tuyển, tính điểm học bạ, quy đổi điểm giữa các " +
    "phương thức và đếm ngược kỳ thi.",
  alternates: { canonical: "/cong-cu" },
  robots: { index: false, follow: true },
};

export default function HubCongCu() {
  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Công cụ", path: "/cong-cu" },
  ];

  return (
    <div className="container">
      <Breadcrumbs items={duongDan} />

      <PageHeader
        eyebrow="Tiện ích"
        title="Công cụ tính điểm"
        lead="Các công cụ hỗ trợ tính toán và so sánh điểm khi chọn nguyện vọng."
      />

      <div className={styles.grid}>
        {CONG_CU.map((c) => {
          const noiDung = (
            <>
              <span className={styles.head}>
                <span className={styles.name}>{c.ten}</span>
                {!c.san_sang && <span className="badge badge-amber">Sắp có</span>}
              </span>
              <span className={styles.desc}>{c.mo_ta}</span>
            </>
          );

          // Công cụ chưa làm xong thì hiển thị dạng thẻ chết, không phải liên
          // kết. Cho nhấp vào rồi dẫn tới trang 404 là cách nhanh nhất làm mất
          // lòng tin — và tạo ra liên kết gãy cho Googlebot.
          return c.san_sang ? (
            <Link key={c.slug} href={`/cong-cu/${c.slug}`} className={`card card-link ${styles.card}`}>
              {noiDung}
            </Link>
          ) : (
            <div key={c.slug} className={`card ${styles.card} ${styles.disabled}`}>
              {noiDung}
            </div>
          );
        })}
      </div>
    </div>
  );
}
