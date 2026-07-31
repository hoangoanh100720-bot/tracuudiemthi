/**
 * TRANG CHỦ
 * URL: /
 * Render: ISR, revalidate 1 giờ (getRoute("home").revalidate)
 *
 * Vì sao 1 giờ: trang chủ hiển thị mốc thời gian tuyển sinh và các trường được
 * xem nhiều — đủ động để không nên tĩnh hoàn toàn, nhưng không đáng render lại
 * mỗi request. Mùa cao điểm, Django gọi revalidate theo tag khi có dữ liệu mới
 * nên không phải chờ hết chu kỳ.
 */

import type { Metadata } from "next";
import Link from "next/link";

import { getRoute } from "@/lib/seo/routes.manifest";

import styles from "./page.module.css";

const route = getRoute("home");
export const revalidate = 3600;

export const metadata: Metadata = {
  // SEO: title trang chủ KHÔNG dùng template hậu tố — nó tự mang tên thương hiệu.
  title: "Tra cứu điểm chuẩn đại học 2026, điểm thi THPT",
  description:
    "Tra cứu điểm chuẩn đại học tất cả các trường từ 2016 đến 2026, điểm thi " +
    "tốt nghiệp THPT, phổ điểm và thông tin tuyển sinh. Dữ liệu tổng hợp từ " +
    "công bố chính thức.",
  alternates: { canonical: "/" },
};

/** Lối tắt tới các tác vụ người dùng hay làm nhất. */
const LOI_TAT = [
  {
    href: "/diem-chuan",
    tieu_de: "Điểm chuẩn đại học",
    mo_ta: "Tra theo trường, theo ngành hoặc theo tổ hợp môn. Dữ liệu 10 năm gần nhất.",
    nhan: "Xem nhiều nhất",
  },
  {
    href: "/dai-hoc",
    tieu_de: "Trường đại học",
    mo_ta: "Hồ sơ hơn 450 trường: ngành đào tạo, điểm chuẩn nhiều năm và thông tin liên hệ.",
    nhan: null,
  },
  {
    href: "/nganh-hoc",
    tieu_de: "Ngành học",
    mo_ta: "Học gì, ra trường làm gì, trường nào đào tạo và cần bao nhiêu điểm.",
    nhan: null,
  },
  {
    // ⚠️ Chỉ trỏ tới công cụ đã có trang thật. Xem lib/cong-cu.ts — công cụ có
    // `san_sang: false` chưa tồn tại, đưa vào đây là tạo liên kết gãy ngay trên
    // trang chủ, nơi Googlebot ghé nhiều nhất.
    href: "/cong-cu/tinh-diem-xet-tuyen",
    tieu_de: "Tính điểm xét tuyển",
    mo_ta: "Tính điểm theo tổ hợp, cộng ưu tiên khu vực và đối tượng theo đúng quy chế hiện hành.",
    nhan: "Mới",
  },
];

/** Các mốc thời gian tuyển sinh — nội dung mà người dùng quay lại xem nhiều lần. */
const MOC_THOI_GIAN = [
  { moc: "26/06 – 29/06", viec: "Thi tốt nghiệp THPT", trang_thai: "xong" },
  { moc: "16/07", viec: "Công bố điểm thi", trang_thai: "xong" },
  { moc: "10/08 – 13/08", viec: "Công bố điểm chuẩn đại học", trang_thai: "sap-toi" },
  { moc: "trước 30/08", viec: "Xác nhận nhập học", trang_thai: "cho" },
];

export default function TrangChu() {
  return (
    <>
      {/* ------------------------------------------------------------- Hero */}
      <section className={styles.hero}>
        <div className="container">
          <div className={styles.heroInner}>
            <p className={styles.eyebrow}>Mùa tuyển sinh 2026</p>

            <h1 className={styles.title}>
              Tra cứu điểm chuẩn,
              <br />
              <span className={styles.titleAccent}>chọn đúng nguyện vọng</span>
            </h1>

            <p className={styles.lead}>
              Dữ liệu điểm chuẩn của tất cả các trường đại học từ 2016 đến nay,
              tổng hợp từ công bố chính thức. Có ghi rõ nguồn và ngày cập nhật để
              bạn kiểm chứng được.
            </p>

            {/* Ô tìm kiếm là hành động chính của trang — dùng form gốc để hoạt
                động cả khi JavaScript chưa tải xong. Với người đang lo lắng tra
                cứu trên mạng yếu, đó là khác biệt thật sự. */}
            <form action="/tim-kiem" method="get" className={styles.searchForm} role="search">
              <label htmlFor="q" className="sr-only">
                Tìm trường đại học hoặc ngành học
              </label>
              <input
                id="q"
                name="q"
                type="search"
                className={styles.searchInput}
                placeholder="Tìm trường hoặc ngành — ví dụ: Bách khoa, Công nghệ thông tin"
                autoComplete="off"
              />
              <button type="submit" className={`btn btn-primary ${styles.searchBtn}`}>
                Tra cứu
              </button>
            </form>

            <p className={styles.hint}>
              Gõ không dấu cũng được — <em>bach khoa</em> vẫn ra{" "}
              <em>Bách khoa</em>.
            </p>
          </div>
        </div>
      </section>

      {/* ------------------------------------------------------- Mốc thời gian */}
      <section className="container">
        <div className={styles.timeline}>
          {MOC_THOI_GIAN.map((m) => (
            <div
              key={m.viec}
              className={styles.timelineItem}
              data-trang-thai={m.trang_thai}
            >
              <span className={styles.timelineDot} aria-hidden="true" />
              <div>
                <p className={styles.timelineDate}>{m.moc}</p>
                <p className={styles.timelineLabel}>{m.viec}</p>
              </div>
              {/* Không bao giờ chỉ dùng màu để truyền tải thông tin —
                  luôn kèm chữ cho người không phân biệt được màu sắc. */}
              {m.trang_thai === "sap-toi" && (
                <span className="badge badge-amber">Sắp tới</span>
              )}
            </div>
          ))}
        </div>
      </section>

      {/* ----------------------------------------------------------- Lối tắt */}
      <section className="container section">
        <h2 className={styles.sectionTitle}>Bắt đầu từ đâu</h2>

        <div className={styles.grid}>
          {LOI_TAT.map((lt) => (
            <Link key={lt.href} href={lt.href} className={`card card-link ${styles.tile}`}>
              <div className={styles.tileHead}>
                <h3 className={styles.tileTitle}>{lt.tieu_de}</h3>
                {lt.nhan && <span className="badge badge-accent">{lt.nhan}</span>}
              </div>
              <p className={styles.tileDesc}>{lt.mo_ta}</p>
              <span className={styles.tileArrow} aria-hidden="true">
                →
              </span>
            </Link>
          ))}
        </div>
      </section>

      {/* ------------------------------------------------------- Nguồn dữ liệu */}
      <section className="container section">
        <div className={styles.trust}>
          <div>
            <h2 className={styles.trustTitle}>Dữ liệu đến từ đâu</h2>
            <p className={styles.trustText}>
              Mọi con số trên trang đều kèm liên kết tới công bố gốc của trường và
              ngày cập nhật. Dữ liệu chưa được kiểm chứng thì không hiển thị — thà
              thiếu còn hơn sai, vì đây là thông tin bạn dùng để ra quyết định
              quan trọng.
            </p>
            <Link href="/nguon-du-lieu" className={styles.trustLink}>
              Xem quy trình kiểm chứng dữ liệu →
            </Link>
          </div>

          <dl className={styles.stats}>
            <div className={styles.stat}>
              <dt className={styles.statLabel}>Trường đại học</dt>
              <dd className={styles.statValue}>450+</dd>
            </div>
            <div className={styles.stat}>
              <dt className={styles.statLabel}>Ngành đào tạo</dt>
              <dd className={styles.statValue}>500+</dd>
            </div>
            <div className={styles.stat}>
              <dt className={styles.statLabel}>Năm dữ liệu</dt>
              <dd className={styles.statValue}>10</dd>
            </div>
          </dl>
        </div>
      </section>
    </>
  );
}
