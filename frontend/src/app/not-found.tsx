/**
 * TRANG 404
 *
 * VÌ SAO ĐÁNG LÀM TỬ TẾ
 * Hệ thống có ~500.000 URL sinh từ dữ liệu. Slug đổi, trường sáp nhập, người
 * dùng gõ tay sai — 404 là chuyện xảy ra hàng ngày ở quy mô này. Mặc định của
 * Next.js là một dòng chữ tiếng Anh trên nền trắng: người dùng thoát ngay, và
 * Googlebot ghi nhận một trang chất lượng thấp.
 *
 * Trang này làm ba việc:
 *   1. Nói rõ đã xảy ra chuyện gì, bằng tiếng Việt, không dùng từ kỹ thuật
 *   2. Cho ô tìm kiếm ngay tại chỗ — phần lớn người tới đây đang tìm một trường
 *   3. Cho đường ra tới các hub chính, để phiên truy cập không kết thúc ở đây
 *
 * ⚠️ Next.js tự trả HTTP 404 cho file này. KHÔNG được tự render trang "không tìm
 * thấy" ở page.tsx với status 200 — đó là "soft 404", và Google sẽ index nó như
 * một trang bình thường rồi hạ đánh giá chất lượng toàn site.
 */

import type { Metadata } from "next";
import Link from "next/link";

import styles from "./not-found.module.css";

export const metadata: Metadata = {
  title: "Không tìm thấy trang",
  // noindex là BẮT BUỘC: trang 404 không bao giờ được vào chỉ mục tìm kiếm.
  robots: { index: false, follow: true },
};

/** Đường ra — đặt đúng những hub mà người bị 404 hay đang tìm. */
const DUONG_RA = [
  { href: "/diem-chuan", nhan: "Điểm chuẩn đại học", mo_ta: "Tra theo trường, ngành hoặc năm" },
  { href: "/dai-hoc", nhan: "Danh sách trường", mo_ta: "Hơn 450 trường đại học, cao đẳng" },
  { href: "/nganh-hoc", nhan: "Ngành học", mo_ta: "Học gì, ra trường làm gì" },
  { href: "/to-hop-mon", nhan: "Tổ hợp môn", mo_ta: "Khối A00, D01, B00…" },
];

export default function KhongTimThay() {
  return (
    <div className="container">
      <div className={styles.wrap}>
        {/* Con số 404 để ở dạng trang trí và aria-hidden — nó không mang thông
            tin nào cho người dùng trình đọc màn hình, câu chữ bên dưới mới có. */}
        <p className={styles.code} aria-hidden="true">
          404
        </p>

        <h1 className={styles.title}>Không tìm thấy trang này</h1>

        <p className={styles.lead}>
          Có thể đường dẫn đã thay đổi, hoặc trường/ngành bạn tìm chưa có trong dữ
          liệu. Thử tìm lại bằng tên — gõ không dấu cũng được.
        </p>

        {/* Form gốc của HTML, không cần JavaScript. Người đang ở mạng yếu vẫn
            tìm được — và đây chính là nhóm hay gặp lỗi tải trang nhất. */}
        <form action="/tim-kiem" method="get" className={styles.form} role="search">
          <label htmlFor="q-404" className="sr-only">
            Tìm trường đại học hoặc ngành học
          </label>
          <input
            id="q-404"
            name="q"
            type="search"
            className={styles.input}
            placeholder="Ví dụ: Bách khoa, Công nghệ thông tin"
            autoComplete="off"
          />
          <button type="submit" className="btn btn-primary">
            Tìm
          </button>
        </form>

        <nav className={styles.grid} aria-label="Các trang chính">
          {DUONG_RA.map((d) => (
            <Link key={d.href} href={d.href} className={`card card-link ${styles.tile}`}>
              <span className={styles.tileTitle}>{d.nhan}</span>
              <span className={styles.tileDesc}>{d.mo_ta}</span>
            </Link>
          ))}
        </nav>
      </div>
    </div>
  );
}
