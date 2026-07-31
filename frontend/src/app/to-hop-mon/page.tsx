/**
 * HUB TỔ HỢP MÔN
 * URL: /to-hop-mon
 * Render: ISR, revalidate 24 giờ (tổ hợp môn gần như không đổi)
 *
 * Tổ hợp môn là điểm vào của nhóm truy vấn long-tail giá trị nhất:
 * "khối A00 gồm những môn nào", "24 điểm khối A00 học trường nào".
 */

import type { Metadata } from "next";
import Link from "next/link";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { layDanhSachToHop } from "@/lib/api";
import { tenMon } from "@/lib/constants";
import { breadcrumbJsonLd } from "@/lib/seo/jsonld";

import styles from "./page.module.css";

export const revalidate = 86400;

export const metadata: Metadata = {
  title: "Tổ hợp môn xét tuyển đại học — Các khối thi",
  description:
    "Danh sách đầy đủ các tổ hợp môn xét tuyển đại học: khối A00, A01, B00, C00, D01… " +
    "Mỗi khối gồm những môn nào và xét tuyển được ngành gì.",
  alternates: { canonical: "/to-hop-mon" },
};

export default async function HubToHop() {
  const { items } = await layDanhSachToHop();

  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Tổ hợp môn", path: "/to-hop-mon" },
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
          eyebrow="Xét tuyển"
          title="Tổ hợp môn xét tuyển"
          lead="Mỗi tổ hợp gồm ba môn. Chọn một tổ hợp để xem những ngành và trường đang xét tuyển bằng tổ hợp đó."
          aside={<span className="badge badge-accent">{items.length} tổ hợp</span>}
        />

        {items.length === 0 ? (
          <div className="empty">
            <p><strong>Chưa có dữ liệu tổ hợp môn.</strong></p>
          </div>
        ) : (
          <div className={styles.grid}>
            {items.map((th) => (
              <Link
                key={th.ma}
                href={`/to-hop-mon/${th.slug}`}
                className={`card card-link ${styles.card}`}
              >
                <span className={styles.code}>{th.ma}</span>
                <span className={styles.subjects}>
                  {th.mon.map((m) => tenMon(m)).join(" · ")}
                </span>
              </Link>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
