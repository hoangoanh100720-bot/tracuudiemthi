/**
 * HUB NGÀNH HỌC
 * URL: /nganh-hoc
 * Render: ISR, revalidate 24 giờ
 *
 * Nội dung EVERGREEN — người tìm "ngành công nghệ thông tin học gì" quanh năm,
 * không chỉ mùa tuyển sinh. Đây là điểm khác biệt lớn nhất so với các đối thủ
 * chỉ sống được hai tuần mỗi năm.
 */

import type { Metadata } from "next";
import Link from "next/link";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { layDanhSachNganh } from "@/lib/api";
import { breadcrumbJsonLd } from "@/lib/seo/jsonld";

import styles from "./page.module.css";

export const revalidate = 86400;

export const metadata: Metadata = {
  title: "Ngành học đại học — Danh sách đầy đủ theo nhóm ngành",
  description:
    "Tổng hợp các ngành đào tạo đại học theo nhóm ngành: học gì, ra trường làm gì, " +
    "trường nào đào tạo và điểm chuẩn bao nhiêu.",
  alternates: { canonical: "/nganh-hoc" },
};

export default async function HubNganhHoc() {
  const { nhom_nganh, tong_nganh } = await layDanhSachNganh();

  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Ngành học", path: "/nganh-hoc" },
  ];

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd(duongDan)) }}
      />

      <div className="container">
        <Breadcrumbs items={duongDan} />

        <PageHeader
          eyebrow="Hướng nghiệp"
          title="Ngành học đại học"
          lead="Chọn ngành để xem học những gì, cơ hội nghề nghiệp, trường nào đào tạo và cần bao nhiêu điểm."
          aside={<span className="badge badge-accent">{tong_nganh} ngành</span>}
        />

        {nhom_nganh.length === 0 ? (
          <div className="empty">
            <p><strong>Chưa có dữ liệu ngành.</strong></p>
          </div>
        ) : (
          <div className="stack-lg">
            {nhom_nganh.map((nhom) => (
              <section key={nhom.slug} aria-labelledby={`nhom-${nhom.slug}`}>
                <h2 id={`nhom-${nhom.slug}`} className={styles.groupTitle}>
                  {nhom.ten}
                  <span className={styles.groupCount}>{nhom.nganh.length} ngành</span>
                </h2>

                <div className={styles.grid}>
                  {nhom.nganh.map((n) => (
                    <Link
                      key={n.slug}
                      href={`/nganh-hoc/${n.slug}`}
                      className={`card card-link ${styles.card}`}
                    >
                      <span className={styles.cardName}>{n.ten}</span>
                      <span className={styles.cardMeta}>
                        <span className="badge badge-neutral">{n.ma}</span>
                        {n.so_truong_dao_tao > 0 && (
                          <span className={styles.cardCount}>
                            {n.so_truong_dao_tao} trường đào tạo
                          </span>
                        )}
                      </span>
                    </Link>
                  ))}
                </div>
              </section>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
