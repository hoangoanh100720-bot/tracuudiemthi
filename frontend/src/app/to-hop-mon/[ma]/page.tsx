/**
 * CHI TIẾT TỔ HỢP MÔN
 * URL: /to-hop-mon/[ma]
 * Render: ISR, revalidate 24 giờ
 *
 * Nhắm truy vấn "khối A00 gồm những môn nào", "khối A00 xét ngành gì".
 * Đây cũng là trang cha của nhóm long-tail /[diem]-diem-khoi-[tohop]-hoc-truong-nao
 * sẽ làm ở Sprint 1.
 */

import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { ApiError, layDanhSachToHop, layToHop } from "@/lib/api";
import { tenMon } from "@/lib/constants";
import { breadcrumbJsonLd, faqJsonLd } from "@/lib/seo/jsonld";

import styles from "./page.module.css";

export const revalidate = 86400;

interface Props {
  params: Promise<{ ma: string }>;
}

export async function generateStaticParams() {
  try {
    const { items } = await layDanhSachToHop();
    return items.map((t) => ({ ma: t.slug }));
  } catch {
    return [];
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { ma } = await params;
  try {
    const th = await layToHop(ma);
    const mon = th.mon.map((m) => tenMon(m)).join(", ");
    return {
      title: `Khối ${th.ma} gồm những môn nào — Xét tuyển ngành gì`,
      description:
        `Tổ hợp ${th.ma} gồm ${mon}. ` +
        (th.so_dong > 0
          ? `Xem ${th.so_dong} ngành đang xét tuyển bằng khối ${th.ma} và điểm chuẩn năm ${th.nam}.`
          : `Danh sách ngành xét tuyển bằng khối ${th.ma}.`),
      alternates: { canonical: `/to-hop-mon/${ma}` },
    };
  } catch {
    return { title: "Không tìm thấy tổ hợp", robots: { index: false, follow: false } };
  }
}

export default async function ChiTietToHop({ params }: Props) {
  const { ma } = await params;

  let th;
  try {
    th = await layToHop(ma);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  }

  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Tổ hợp môn", path: "/to-hop-mon" },
    { name: `Khối ${th.ma}`, path: `/to-hop-mon/${ma}` },
  ];

  const cauHoi = [
    {
      hoi: `Khối ${th.ma} gồm những môn nào?`,
      dap: `Tổ hợp ${th.ma} gồm ba môn: ${th.mon.map((m) => tenMon(m)).join(", ")}.`,
    },
    ...(th.so_dong > 0
      ? [
          {
            hoi: `Khối ${th.ma} xét tuyển được những ngành nào?`,
            dap:
              `Có ${th.so_dong} ngành xét tuyển bằng khối ${th.ma} trong năm ${th.nam}, ` +
              `điểm chuẩn từ ${Math.min(...th.nganh_xet_tuyen.map((n) => n.diem))} đến ` +
              `${Math.max(...th.nganh_xet_tuyen.map((n) => n.diem))} điểm.`,
          },
        ]
      : []),
  ];

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd(duongDan)) }}
      />
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(faqJsonLd(cauHoi)) }}
      />

      <div className="container">
        <Breadcrumbs items={duongDan} />

        <PageHeader
          eyebrow="Tổ hợp xét tuyển"
          title={<>Khối {th.ma}</>}
          lead={`Tổ hợp ${th.ma} gồm ba môn: ${th.mon.map((m) => tenMon(m)).join(", ")}.`}
          aside={
            th.so_dong > 0 ? (
              <span className="badge badge-accent">{th.so_dong} ngành xét tuyển</span>
            ) : undefined
          }
        />

        {/* Ba môn hiển thị rõ ràng ngay đầu trang — đây chính là câu trả lời
            cho truy vấn phổ biến nhất dẫn tới trang này. */}
        <div className={styles.subjects}>
          {th.mon.map((m, i) => (
            <div key={m} className={styles.subject}>
              <span className={styles.subjectNum}>{i + 1}</span>
              <span className={styles.subjectName}>{tenMon(m)}</span>
            </div>
          ))}
        </div>

        {th.so_dong === 0 ? (
          <div className="empty">
            <p><strong>Chưa có dữ liệu ngành xét tuyển bằng khối {th.ma}.</strong></p>
          </div>
        ) : (
          <section aria-labelledby="nganh-xet-tuyen">
            <h2 id="nganh-xet-tuyen" className={styles.sectionTitle}>
              Ngành xét tuyển khối {th.ma}
              {th.nam && <span className={styles.year}> — điểm chuẩn {th.nam}</span>}
            </h2>

            <div className="table-wrap">
              <table className="table">
                <caption className="sr-only">
                  Ngành và trường xét tuyển bằng tổ hợp {th.ma}
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Ngành</th>
                    <th scope="col">Trường</th>
                    <th scope="col">Hệ đào tạo</th>
                    <th scope="col" className="num">Điểm chuẩn</th>
                  </tr>
                </thead>
                <tbody>
                  {th.nganh_xet_tuyen.map((n, i) => (
                    <tr key={`${n.truong.slug}-${n.nganh.slug}-${i}`}>
                      <td>
                        <Link href={`/nganh-hoc/${n.nganh.slug}`} className={styles.link}>
                          {n.nganh.ten}
                        </Link>
                      </td>
                      <td>
                        <Link
                          href={`/dai-hoc/${n.truong.slug}/diem-chuan`}
                          className={styles.linkMuted}
                        >
                          {n.truong.ten}
                        </Link>
                      </td>
                      <td className="text-sm muted">{n.he_dao_tao || "Đại trà"}</td>
                      <td className="num">
                        <span className="score">{n.diem.toFixed(2)}</span>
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
