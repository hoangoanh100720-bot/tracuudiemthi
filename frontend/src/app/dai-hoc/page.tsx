/**
 * DANH SÁCH TRƯỜNG ĐẠI HỌC
 * URL: /dai-hoc
 * Render: ISR, revalidate 24 giờ (danh sách trường đổi rất chậm)
 *
 * Hub phân phối liên kết tới ~450 trang hồ sơ trường. Cùng với /diem-chuan,
 * đây là hai cửa chính để Googlebot đi vào kho dữ liệu.
 */

import type { Metadata } from "next";
import Link from "next/link";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { layDanhSachTruong } from "@/lib/api";
import { breadcrumbJsonLd } from "@/lib/seo/jsonld";

import styles from "./page.module.css";

export const revalidate = 86400;

export const metadata: Metadata = {
  title: "Danh sách các trường đại học, học viện Việt Nam",
  description:
    "Danh sách trường đại học, học viện và cao đẳng trên cả nước theo tỉnh thành. " +
    "Xem điểm chuẩn, ngành đào tạo và thông tin tuyển sinh từng trường.",
  alternates: { canonical: "/dai-hoc" },
};

export default async function DanhSachTruong() {
  const { items: truong, tong } = await layDanhSachTruong();

  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Trường đại học", path: "/dai-hoc" },
  ];

  const theoTinh = new Map<string, { ten: string; ds: typeof truong }>();
  for (const t of truong) {
    const cur = theoTinh.get(t.tinh.slug) ?? { ten: t.tinh.ten, ds: [] };
    cur.ds.push(t);
    theoTinh.set(t.tinh.slug, cur);
  }
  const nhomTinh = [...theoTinh.entries()].sort((a, b) => b[1].ds.length - a[1].ds.length);

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd(duongDan)) }}
      />

      <div className="container">
        <Breadcrumbs items={duongDan} />

        <PageHeader
          eyebrow="Cơ sở đào tạo"
          title="Trường đại học Việt Nam"
          lead="Danh sách trường đại học, học viện và cao đẳng theo tỉnh thành. Chọn trường để xem điểm chuẩn, ngành đào tạo và học phí."
          aside={<span className="badge badge-accent">{tong} trường</span>}
        />

        {truong.length === 0 ? (
          <div className="empty">
            <p><strong>Chưa có dữ liệu trường.</strong></p>
          </div>
        ) : (
          <div className="stack-lg">
            {nhomTinh.map(([slug, nhom]) => (
              <section key={slug} aria-labelledby={`tinh-${slug}`}>
                <h2 id={`tinh-${slug}`} className={styles.provinceTitle}>
                  <Link href={`/truong-dai-hoc-o-${slug}`} className={styles.provinceLink}>
                    {nhom.ten}
                  </Link>
                  <span className={styles.provinceCount}>{nhom.ds.length} trường</span>
                </h2>

                <div className={styles.grid}>
                  {nhom.ds.map((t) => (
                    <Link key={t.slug} href={`/dai-hoc/${t.slug}`} className={`card card-link ${styles.card}`}>
                      <span className={styles.cardName}>{t.ten}</span>
                      <span className={styles.cardMeta}>
                        <span className="badge badge-neutral">{t.ma}</span>
                        <span className={styles.cardType}>
                          {t.cong_lap ? "Công lập" : "Tư thục"}
                        </span>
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
