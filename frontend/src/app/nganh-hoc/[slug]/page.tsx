/**
 * CHI TIẾT NGÀNH
 * URL: /nganh-hoc/[slug]
 * Render: ISR, revalidate 24 giờ
 *
 * Nhắm truy vấn evergreen: "ngành công nghệ thông tin", "học công nghệ thông
 * tin ra làm gì", "công nghệ thông tin bao nhiêu điểm". Trang này có traffic
 * quanh năm chứ không dồn vào hai tuần như trang điểm thi.
 */

import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { ApiError, layNganh, layRouteParams, layTruongDaoTaoNganh } from "@/lib/api";
import { breadcrumbJsonLd, courseJsonLd, faqJsonLd } from "@/lib/seo/jsonld";

import styles from "./page.module.css";

export const revalidate = 86400;

interface Props {
  params: Promise<{ slug: string }>;
}

export async function generateStaticParams() {
  try {
    const kq = await layRouteParams("nganh", 100);
    return kq.items.map((i) => ({ slug: i.params.slug }));
  } catch {
    return [];
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  try {
    const n = await layNganh(slug);
    return {
      title: `Ngành ${n.ten} — Học gì, trường nào đào tạo, điểm chuẩn`,
      description:
        `Ngành ${n.ten} (mã ${n.ma}): chương trình đào tạo, cơ hội nghề nghiệp, ` +
        `${n.so_truong_dao_tao} trường đào tạo và điểm chuẩn các năm.`,
      alternates: { canonical: `/nganh-hoc/${slug}` },
    };
  } catch {
    return { title: "Không tìm thấy ngành", robots: { index: false, follow: false } };
  }
}

export default async function ChiTietNganh({ params }: Props) {
  const { slug } = await params;

  let nganh;
  try {
    nganh = await layNganh(slug);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  }

  // Danh sách trường đào tạo — hỏng thì trang vẫn còn giá trị mô tả ngành.
  let dsTruong = null;
  try {
    dsTruong = await layTruongDaoTaoNganh(slug);
  } catch {
    dsTruong = null;
  }

  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Ngành học", path: "/nganh-hoc" },
    { name: nganh.ten, path: `/nganh-hoc/${slug}` },
  ];

  // Chỉ lấy năm mới nhất để bảng không bị trộn nhiều năm gây khó so sánh
  const namMoiNhat = dsTruong?.items[0]?.nam;
  const theoNamMoiNhat = (dsTruong?.items ?? []).filter((i) => i.nam === namMoiNhat);

  const cauHoi =
    theoNamMoiNhat.length > 0
      ? [
          {
            hoi: `Ngành ${nganh.ten} lấy bao nhiêu điểm?`,
            dap:
              `Năm ${namMoiNhat}, điểm chuẩn ngành ${nganh.ten} dao động từ ` +
              `${Math.min(...theoNamMoiNhat.map((i) => i.diem))} đến ` +
              `${Math.max(...theoNamMoiNhat.map((i) => i.diem))} điểm tuỳ trường.`,
          },
          {
            hoi: `Có bao nhiêu trường đào tạo ngành ${nganh.ten}?`,
            dap: `Hiện có ${nganh.so_truong_dao_tao} trường đào tạo ngành ${nganh.ten}.`,
          },
        ]
      : [];

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd(duongDan)) }}
      />
      {cauHoi.length > 0 && (
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(faqJsonLd(cauHoi)) }}
        />
      )}

      <div className="container">
        <Breadcrumbs items={duongDan} />

        <PageHeader
          eyebrow={
            <Link href={`/nganh-hoc#nhom-${nganh.nhom_nganh.slug}`} className={styles.groupLink}>
              {nganh.nhom_nganh.ten}
            </Link>
          }
          title={nganh.ten}
          lead={nganh.mo_ta_md.replace(/[*#]/g, "").slice(0, 220)}
          aside={
            <div className="row">
              <span className="badge badge-neutral">Mã {nganh.ma}</span>
              {nganh.so_truong_dao_tao > 0 && (
                <span className="badge badge-accent">
                  {nganh.so_truong_dao_tao} trường đào tạo
                </span>
              )}
            </div>
          }
        />

        {theoNamMoiNhat.length === 0 ? (
          <div className="empty">
            <p><strong>Chưa có dữ liệu điểm chuẩn cho ngành này.</strong></p>
            <p className="text-sm" style={{ marginTop: "var(--space-2)" }}>
              Dữ liệu sẽ được cập nhật khi các trường công bố.
            </p>
          </div>
        ) : (
          <section aria-labelledby="truong-dao-tao">
            <h2 id="truong-dao-tao" className={styles.sectionTitle}>
              Trường đào tạo ngành {nganh.ten}
              {namMoiNhat && <span className={styles.year}> — điểm chuẩn {namMoiNhat}</span>}
            </h2>

            <div className="table-wrap">
              <table className="table">
                <caption className="sr-only">
                  Điểm chuẩn ngành {nganh.ten} theo từng trường
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Trường</th>
                    <th scope="col">Tổ hợp</th>
                    <th scope="col">Hệ đào tạo</th>
                    <th scope="col" className="num">Điểm chuẩn</th>
                  </tr>
                </thead>
                <tbody>
                  {theoNamMoiNhat.map((i, idx) => (
                    <tr key={`${i.truong.slug}-${i.to_hop}-${idx}`}>
                      <td>
                        <Link href={`/dai-hoc/${i.truong.slug}/diem-chuan`} className={styles.schoolLink}>
                          {i.truong.ten_ngan || i.truong.ten}
                        </Link>
                      </td>
                      <td>
                        {i.to_hop ? (
                          <span className="badge badge-neutral">{i.to_hop}</span>
                        ) : (
                          <span className="muted text-xs">—</span>
                        )}
                      </td>
                      <td className="text-sm muted">{i.he_dao_tao || "Đại trà"}</td>
                      <td className="num">
                        <span className="score">{i.diem.toFixed(2)}</span>
                        {/* Thang điểm chỉ hiện khi khác 30 — xem ghi chú trong
                            ScoreTable về vì sao điều này bắt buộc. */}
                        {i.phuong_thuc.thang_diem !== 30 && (
                          <span className={styles.scale}>/{i.phuong_thuc.thang_diem}</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}
      </div>
    </>
  );
}
