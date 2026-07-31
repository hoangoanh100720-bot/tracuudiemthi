/**
 * ĐIỂM CHUẨN THEO NĂM
 * URL: /diem-chuan/[nam]
 * Render: ISR, revalidate 1 giờ
 *
 * Nhắm truy vấn "điểm chuẩn đại học 2026" — dạng tìm kiếm phổ biến nhất mùa
 * xét tuyển, khi thí sinh chưa biết mình muốn trường nào mà chỉ muốn xem
 * mặt bằng chung của năm nay.
 */

import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { layCacNam, layDanhSachTruong } from "@/lib/api";
import { breadcrumbJsonLd } from "@/lib/seo/jsonld";
import { getRoute } from "@/lib/seo/routes.manifest";

import styles from "../page.module.css";

const route = getRoute("dc-nam");
export const revalidate = 3600;

interface Props {
  params: Promise<{ nam: string }>;
}

export async function generateStaticParams() {
  try {
    const { cac_nam } = await layCacNam();
    return cac_nam.map((n) => ({ nam: String(n.nam) }));
  } catch {
    return [];
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { nam } = await params;

  try {
    const { cac_nam } = await layCacNam();
    const info = cac_nam.find((n) => String(n.nam) === nam);
    if (!info) {
      return { title: "Không tìm thấy", robots: { index: false, follow: false } };
    }

    return {
      title: `Điểm chuẩn đại học ${nam} tất cả các trường`,
      description:
        `Điểm chuẩn trúng tuyển đại học năm ${nam} của ${info.so_truong} trường, ` +
        `${info.so_ban_ghi} mức điểm theo ngành và phương thức xét tuyển. ` +
        `Có nguồn công bố chính thức.`,
      alternates: { canonical: `/diem-chuan/${nam}` },
      // Chống nội dung mỏng: năm có quá ít dữ liệu thì chưa đáng để index.
      robots:
        info.so_ban_ghi >= route.minRows
          ? { index: true, follow: true }
          : { index: false, follow: true },
    };
  } catch {
    return { title: "Không tìm thấy", robots: { index: false, follow: false } };
  }
}

export default async function DiemChuanTheoNam({ params }: Props) {
  const { nam } = await params;
  const namSo = Number(nam);

  // Chặn tham số vô lý trước khi gọi API — /diem-chuan/abc phải 404 ngay,
  // không được render trang rỗng (Google gọi đó là soft 404 và đánh giá xấu).
  if (!Number.isInteger(namSo) || namSo < 2000 || namSo > 2100) notFound();

  const [{ cac_nam }, { items: truong }] = await Promise.all([
    layCacNam(),
    layDanhSachTruong(),
  ]);

  const info = cac_nam.find((n) => n.nam === namSo);
  if (!info) notFound();

  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Điểm chuẩn", path: "/diem-chuan" },
    { name: `Năm ${nam}`, path: `/diem-chuan/${nam}` },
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
          eyebrow="Tuyển sinh đại học"
          title={<>Điểm chuẩn đại học <span style={{ color: "var(--accent)" }}>{nam}</span></>}
          lead={`Chọn trường để xem điểm chuẩn chi tiết từng ngành năm ${nam}, kèm phương thức xét tuyển và tổ hợp môn.`}
          aside={
            <span className="badge badge-accent">
              {info.so_truong} trường · {info.so_ban_ghi} mức điểm
            </span>
          }
        />

        <ul className={styles.schoolList}>
          {truong.map((t) => (
            <li key={t.slug}>
              <Link
                href={`/dai-hoc/${t.slug}/diem-chuan/${nam}`}
                className={styles.schoolLink}
              >
                <span className={styles.schoolName}>{t.ten}</span>
                <span className={styles.schoolCode}>{t.ma}</span>
              </Link>
            </li>
          ))}
        </ul>

        {/* Liên kết sang các năm khác — vừa tiện cho người dùng, vừa nối các
            trang cùng nhóm route lại với nhau để Googlebot đi hết được. */}
        {cac_nam.length > 1 && (
          <nav className={styles.section} aria-label="Điểm chuẩn năm khác">
            <h2 className={styles.sectionTitle}>Năm khác</h2>
            <div className={styles.yearGrid}>
              {cac_nam
                .filter((n) => n.nam !== namSo)
                .map((n) => (
                  <Link key={n.nam} href={`/diem-chuan/${n.nam}`} className={styles.yearCard}>
                    <span className={styles.yearNum}>{n.nam}</span>
                    <span className={styles.yearMeta}>
                      {n.so_truong} trường · {n.so_ban_ghi} mức điểm
                    </span>
                  </Link>
                ))}
            </div>
          </nav>
        )}
      </div>
    </>
  );
}
