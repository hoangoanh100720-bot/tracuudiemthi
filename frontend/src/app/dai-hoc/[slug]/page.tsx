/**
 * HỒ SƠ TRƯỜNG
 * URL: /dai-hoc/[slug]
 * Render: ISR, revalidate 24 giờ (hồ sơ trường đổi rất chậm)
 *
 * Đây là trang "thực thể" của trường — nơi Google gắn kết mọi trang con
 * (điểm chuẩn, học phí, từng ngành) vào một pháp nhân duy nhất qua schema
 * CollegeOrUniversity. Thiếu trang này, các trang con trở thành những mảnh
 * rời rạc không có gốc.
 */

import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { NutLienHe } from "@/components/NutLienHe";
import { PageHeader } from "@/components/PageHeader";
import { ApiError, layDiemChuanTruong, layRouteParams, layTruong } from "@/lib/api";
import { breadcrumbJsonLd, universityJsonLd } from "@/lib/seo/jsonld";

import styles from "./page.module.css";

export const revalidate = 86400;

interface Props {
  params: Promise<{ slug: string }>;
}

export async function generateStaticParams() {
  try {
    const kq = await layRouteParams("truong", 100);
    return kq.items.map((i) => ({ slug: i.params.slug }));
  } catch {
    return [];
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  try {
    const t = await layTruong(slug);
    const ten = t.ten_ngan || t.ten;
    return {
      title: `${ten} — Điểm chuẩn, ngành đào tạo, học phí`,
      description:
        `${t.ten} (mã ${t.ma}) tại ${t.tinh.ten}. ` +
        `Xem điểm chuẩn các năm, ngành đào tạo và thông tin tuyển sinh.`,
      alternates: { canonical: `/dai-hoc/${slug}` },
    };
  } catch {
    return { title: "Không tìm thấy trường", robots: { index: false, follow: false } };
  }
}

export default async function HoSoTruong({ params }: Props) {
  const { slug } = await params;

  let truong;
  try {
    truong = await layTruong(slug);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  }

  // Lấy điểm chuẩn để hiện các ngành đang tuyển. Lỗi ở đây KHÔNG được làm hỏng
  // cả trang — hồ sơ trường vẫn có giá trị kể cả khi chưa có điểm chuẩn.
  let diemChuan = null;
  try {
    diemChuan = await layDiemChuanTruong(slug);
  } catch {
    diemChuan = null;
  }

  const ten = truong.ten_ngan || truong.ten;
  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Trường đại học", path: "/dai-hoc" },
    { name: truong.ten, path: `/dai-hoc/${slug}` },
  ];

  // Danh sách ngành duy nhất, lấy từ dữ liệu điểm chuẩn năm mới nhất
  const namMoiNhat = diemChuan?.cac_nam[0];
  const nganh = diemChuan
    ? [
        ...new Map(
          diemChuan.diem_chuan
            .filter((d) => d.nam === namMoiNhat)
            .map((d) => [d.nganh.slug, d.nganh])
        ).values(),
      ]
    : [];

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd(duongDan)) }}
      />
      {/* SEO: CollegeOrUniversity — dùng loại cụ thể thay vì Organization chung
          để đủ điều kiện hiển thị knowledge panel và khai được địa chỉ, năm
          thành lập, website chính thức. */}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify(
            universityJsonLd({
              ten: truong.ten,
              slug,
              moTa: truong.mo_ta_md.slice(0, 300),
              website: truong.website,
              logo: truong.logo,
              namThanhLap: truong.nam_thanh_lap ?? undefined,
              tinh: truong.tinh.ten,
            })
          ),
        }}
      />

      <div className="container">
        <Breadcrumbs items={duongDan} />

        <PageHeader
          eyebrow={truong.tinh.ten}
          title={truong.ten}
          aside={
            <div className="row">
              <span className="badge badge-neutral">Mã {truong.ma}</span>
              <span className="badge badge-accent">
                {truong.cong_lap ? "Công lập" : "Tư thục"}
              </span>
            </div>
          }
        />

        <div className={styles.layout}>
          <div className={styles.main}>
            {truong.mo_ta_md && (
              <div className="prose">
                {truong.mo_ta_md.split("\n\n").map((doan, i) => (
                  <p key={i}>{doan.replace(/\*/g, "")}</p>
                ))}
              </div>
            )}

            {nganh.length > 0 && (
              <section className={styles.section} aria-labelledby="nganh">
                <h2 id="nganh" className={styles.sectionTitle}>
                  Ngành đào tạo {namMoiNhat && `năm ${namMoiNhat}`}
                </h2>
                <ul className={styles.majorList}>
                  {nganh.map((n) => (
                    <li key={n.slug}>
                      <Link href={`/nganh-hoc/${n.slug}`} className={styles.majorLink}>
                        <span>{n.ten}</span>
                        <span className={styles.majorCode}>{n.ma}</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </div>

          <aside className={styles.side}>
            <div className="card">
              <h2 className={styles.sideTitle}>Thông tin</h2>
              <dl className={styles.info}>
                <dt>Mã trường</dt>
                <dd className="nums">{truong.ma}</dd>
                <dt>Tỉnh/thành</dt>
                <dd>
                  <Link href={`/truong-dai-hoc-o-${truong.tinh.slug}`}>{truong.tinh.ten}</Link>
                </dd>
                <dt>Loại hình</dt>
                <dd>{truong.cong_lap ? "Công lập" : "Tư thục"}</dd>
                {truong.nam_thanh_lap && (
                  <>
                    <dt>Thành lập</dt>
                    <dd className="nums">{truong.nam_thanh_lap}</dd>
                  </>
                )}
                {truong.website && (
                  <>
                    <dt>Website</dt>
                    <dd>
                      <a href={truong.website} target="_blank" rel="noopener nofollow">
                        Trang chính thức
                      </a>
                    </dd>
                  </>
                )}
                {/* Liên hệ hiển thị cả ở đây lẫn trong nút nổi. Không thừa:
                    khối này nằm trong HTML tĩnh nên Googlebot đọc được và tính
                    vào tín hiệu E-E-A-T, còn nút nổi là lối tắt lúc đang đọc. */}
                {truong.lien_he.dien_thoai && (
                  <>
                    <dt>Điện thoại</dt>
                    <dd className="nums">{truong.lien_he.dien_thoai}</dd>
                  </>
                )}
                {truong.lien_he.email && (
                  <>
                    <dt>Email</dt>
                    <dd className={styles.email}>
                      <a href={`mailto:${truong.lien_he.email}`}>{truong.lien_he.email}</a>
                    </dd>
                  </>
                )}
              </dl>
            </div>

            <nav className={styles.links} aria-label="Trang liên quan">
              <Link href={`/dai-hoc/${slug}/diem-chuan`} className={`card card-link ${styles.linkCard}`}>
                <strong>Điểm chuẩn</strong>
                <span className="text-sm muted">
                  {diemChuan?.so_dong
                    ? `${diemChuan.so_dong} mức điểm qua ${diemChuan.cac_nam.length} năm`
                    : "Đang cập nhật"}
                </span>
              </Link>
              <Link href={`/dai-hoc/${slug}/hoc-phi`} className={`card card-link ${styles.linkCard}`}>
                <strong>Học phí</strong>
                <span className="text-sm muted">Mức học phí theo ngành</span>
              </Link>
            </nav>
          </aside>
        </div>
      </div>

      <NutLienHe
        tenTruong={ten}
        lienHe={truong.lien_he}
        website={truong.website}
      />
    </>
  );
}
