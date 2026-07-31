/**
 * HUB ĐIỂM CHUẨN
 * URL: /diem-chuan
 * Render: ISR, revalidate 1 giờ
 *
 * Vai trò SEO: đây là trang trung tâm phân phối liên kết tới hàng trăm nghìn
 * trang điểm chuẩn con. Ở quy mô này, hub page quyết định Googlebot có tìm thấy
 * và crawl hết được kho dữ liệu hay không — trang con dù tốt đến đâu mà không
 * có đường vào thì cũng không bao giờ được index.
 */

import type { Metadata } from "next";
import Link from "next/link";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { layCacNam, layDanhSachTruong } from "@/lib/api";
import { breadcrumbJsonLd } from "@/lib/seo/jsonld";

import styles from "./page.module.css";

export const revalidate = 3600;

export const metadata: Metadata = {
  title: "Điểm chuẩn đại học tất cả các trường",
  description:
    "Tra cứu điểm chuẩn trúng tuyển đại học của tất cả các trường qua các năm. " +
    "Dữ liệu tổng hợp từ công bố chính thức, có ghi rõ nguồn và ngày cập nhật.",
  alternates: { canonical: "/diem-chuan" },
};

export default async function HubDiemChuan() {
  const [{ cac_nam }, { items: truong, tong }] = await Promise.all([
    layCacNam(),
    layDanhSachTruong(),
  ]);

  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Điểm chuẩn", path: "/diem-chuan" },
  ];

  // Gom trường theo tỉnh để người dùng quét theo khu vực — cách tìm phổ biến
  // thứ hai sau tìm theo tên trường.
  const theoTinh = new Map<string, { ten: string; truong: typeof truong }>();
  for (const t of truong) {
    const cur = theoTinh.get(t.tinh.slug) ?? { ten: t.tinh.ten, truong: [] };
    cur.truong.push(t);
    theoTinh.set(t.tinh.slug, cur);
  }
  const nhomTinh = [...theoTinh.entries()].sort(
    (a, b) => b[1].truong.length - a[1].truong.length
  );

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd(duongDan)) }}
      />

      <div className="container">
        <Breadcrumbs items={duongDan} />

        <PageHeader
          eyebrow="Tuyển sinh đại học"
          title="Điểm chuẩn đại học"
          lead="Chọn trường để xem điểm chuẩn tất cả các ngành qua các năm, kèm phương thức xét tuyển và nguồn công bố gốc."
          aside={
            <span className="badge badge-accent">
              {tong} trường · {cac_nam.length} năm dữ liệu
            </span>
          }
        />

        {/* Điểm chuẩn theo năm — lối vào nhóm route dc-nam */}
        {cac_nam.length > 0 && (
          <section className={styles.section} aria-labelledby="theo-nam">
            <h2 id="theo-nam" className={styles.sectionTitle}>
              Xem theo năm
            </h2>
            <div className={styles.yearGrid}>
              {cac_nam.map((n) => (
                <Link key={n.nam} href={`/diem-chuan/${n.nam}`} className={styles.yearCard}>
                  <span className={styles.yearNum}>{n.nam}</span>
                  <span className={styles.yearMeta}>
                    {n.so_truong} trường · {n.so_ban_ghi} mức điểm
                  </span>
                </Link>
              ))}
            </div>
          </section>
        )}

        {/* Trường theo tỉnh */}
        <section className={styles.section} aria-labelledby="theo-truong">
          <h2 id="theo-truong" className={styles.sectionTitle}>
            Xem theo trường
          </h2>

          {truong.length === 0 ? (
            <div className="empty">
              <p><strong>Chưa có dữ liệu trường.</strong></p>
              <p className="text-sm" style={{ marginTop: "var(--space-2)" }}>
                Dữ liệu đang được cập nhật.
              </p>
            </div>
          ) : (
            <div className="stack-lg">
              {nhomTinh.map(([slug, nhom]) => (
                <div key={slug}>
                  <h3 className={styles.provinceTitle}>
                    {nhom.ten}
                    <span className={styles.provinceCount}>{nhom.truong.length} trường</span>
                  </h3>
                  <ul className={styles.schoolList}>
                    {nhom.truong.map((t) => (
                      <li key={t.slug}>
                        <Link
                          href={`/dai-hoc/${t.slug}/diem-chuan`}
                          className={styles.schoolLink}
                        >
                          <span className={styles.schoolName}>{t.ten}</span>
                          <span className={styles.schoolCode}>{t.ma}</span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </>
  );
}
