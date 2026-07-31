/**
 * NGUỒN DỮ LIỆU & QUY TRÌNH KIỂM CHỨNG
 * URL: /nguon-du-lieu
 * Render: tĩnh
 *
 * ⭐ ĐÂY LÀ TRANG E-E-A-T QUAN TRỌNG NHẤT CỦA SITE, KHÔNG PHẢI TRANG PHỤ.
 *
 * Với truy vấn tra cứu mà người dùng dùng để ra quyết định lớn, Google đánh giá
 * rất nặng câu hỏi "ai đứng sau con số này và họ lấy ở đâu". Một site điểm chuẩn
 * không có trang nguồn dữ liệu là một site không chứng minh được độ tin cậy —
 * và đó chính là chỗ toàn bộ đối thủ đang bỏ trống.
 *
 * Trang này được liên kết từ CẢ trang chủ lẫn footer, nên nó cũng là một nút
 * điều hướng nội bộ có trọng lượng.
 *
 * ⚠️ Mọi điều viết ở đây phải ĐÚNG với những gì hệ thống thật sự làm. Trang cam
 * kết chất lượng mà nói sai là rủi ro lớn hơn nhiều so với không có trang.
 */

import type { Metadata } from "next";
import Link from "next/link";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { breadcrumbJsonLd } from "@/lib/seo/jsonld";

import styles from "./page.module.css";

export const metadata: Metadata = {
  title: "Nguồn dữ liệu và quy trình kiểm chứng",
  description:
    "Dữ liệu điểm chuẩn trên site lấy từ đâu, được kiểm chứng thế nào, cập nhật " +
    "bao lâu một lần và cách báo lỗi khi bạn phát hiện số liệu sai.",
  alternates: { canonical: "/nguon-du-lieu" },
};

/** Các bước dữ liệu đi qua trước khi hiển thị. Phải khớp với hệ thống thật. */
const QUY_TRINH = [
  {
    ten: "Thu thập",
    mo_ta:
      "Bot tự động đọc trang công bố điểm chuẩn trên website chính thức của từng " +
      "trường và cổng thông tin của Bộ GD&ĐT. Mỗi bản ghi được lưu kèm đường dẫn " +
      "tới đúng trang đã lấy số liệu.",
  },
  {
    ten: "Đối chiếu",
    mo_ta:
      "Số liệu mới được so với dữ liệu các năm trước của cùng ngành. Chênh lệch " +
      "bất thường (ví dụ điểm chuẩn nhảy hơn 5 điểm trong một năm) bị đánh dấu để " +
      "người kiểm tra xem lại thay vì đăng thẳng.",
  },
  {
    ten: "Kiểm chứng thủ công",
    mo_ta:
      "Người thật mở đường dẫn gốc và đối chiếu từng con số trước khi duyệt. " +
      "Bản ghi chưa qua bước này KHÔNG hiển thị ra ngoài — không có ngoại lệ, " +
      "kể cả trong ngày cao điểm.",
  },
  {
    ten: "Công bố",
    mo_ta:
      "Chỉ bản ghi đã duyệt mới lên trang, kèm ngày cập nhật và liên kết tới công " +
      "bố gốc để bạn tự kiểm chứng.",
  },
];

const NGUON = [
  {
    ten: "Website chính thức của các trường",
    mo_ta: "Thông báo điểm chuẩn, đề án tuyển sinh, thông báo chỉ tiêu.",
  },
  {
    ten: "Cổng thông tin tuyển sinh — Bộ GD&ĐT",
    mo_ta: "Danh mục mã trường, mã ngành cấp IV, quy chế tuyển sinh, lịch tuyển sinh.",
  },
  {
    ten: "Sở GD&ĐT các tỉnh, thành phố",
    mo_ta: "Điểm chuẩn tuyển sinh lớp 10, thống kê điểm thi theo địa phương.",
  },
];

export default function TrangNguonDuLieu() {
  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Nguồn dữ liệu", path: "/nguon-du-lieu" },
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
          eyebrow="Minh bạch"
          title="Dữ liệu đến từ đâu"
          lead="Mọi con số trên trang đều truy ngược được về một công bố chính thức. Dưới đây là nguồn, quy trình kiểm chứng và giới hạn của dữ liệu."
        />

        {/* ----------------------------------------------------- Nguyên tắc */}
        <section className={styles.nguyenTac} aria-labelledby="nguyen-tac">
          <h2 id="nguyen-tac" className={styles.nguyenTacTitle}>
            Thà thiếu còn hơn sai
          </h2>
          <p className={styles.nguyenTacText}>
            Đây là thông tin bạn dùng để chọn nguyện vọng — một quyết định không
            làm lại được trong năm. Vì vậy dữ liệu chưa kiểm chứng thì không hiển
            thị, kể cả khi điều đó khiến một trường tạm thời trống dữ liệu trong
            lúc các nơi khác đã đăng.
          </p>
        </section>

        {/* ------------------------------------------------------ Quy trình */}
        <section className="section" aria-labelledby="quy-trinh">
          <h2 id="quy-trinh" className={styles.h2}>
            Dữ liệu đi qua bốn bước
          </h2>

          <ol className={styles.buoc}>
            {QUY_TRINH.map((b, i) => (
              <li key={b.ten} className={styles.buocItem}>
                <span className={styles.buocSo} aria-hidden="true">
                  {i + 1}
                </span>
                <div>
                  <h3 className={styles.buocTen}>{b.ten}</h3>
                  <p className={styles.buocMoTa}>{b.mo_ta}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>

        {/* --------------------------------------------------------- Nguồn */}
        <section className="section" aria-labelledby="nguon">
          <h2 id="nguon" className={styles.h2}>
            Nguồn chính thức
          </h2>

          <ul className={styles.nguon}>
            {NGUON.map((n) => (
              <li key={n.ten} className={`card ${styles.nguonItem}`}>
                <h3 className={styles.nguonTen}>{n.ten}</h3>
                <p className={styles.nguonMoTa}>{n.mo_ta}</p>
              </li>
            ))}
          </ul>
        </section>

        {/* ----------------------------------------------------- Giới hạn */}
        <section className="section" aria-labelledby="gioi-han">
          <h2 id="gioi-han" className={styles.h2}>
            Giới hạn bạn cần biết
          </h2>

          <div className={`prose ${styles.gioiHan}`}>
            <p>
              Nói rõ những gì dữ liệu <em>không</em> làm được cũng quan trọng như
              nói nó làm được gì:
            </p>

            <ul>
              <li>
                <strong>Điểm chuẩn năm trước không dự đoán được năm nay.</strong>{" "}
                Nó phụ thuộc phổ điểm, chỉ tiêu và số nguyện vọng — ba yếu tố thay
                đổi mỗi năm. Hãy dùng như một mốc tham chiếu, không phải một lời hứa.
              </li>
              <li>
                <strong>Không so trực tiếp điểm giữa các phương thức khác thang.</strong>{" "}
                Điểm 85 thang 150 của đánh giá năng lực và 85 thang 100 của học bạ
                là hai thứ khác nhau. Trang luôn hiển thị điểm kèm tên phương thức
                vì lý do này.
              </li>
              <li>
                <strong>Dữ liệu lịch sử gắn với đơn vị hành chính cũ.</strong> Từ
                01/07/2025 cả nước còn 34 tỉnh, thành. Điểm chuẩn các năm trước vẫn
                thuộc về tỉnh tại thời điểm đó; site có bảng ánh xạ nhưng vẫn nên
                đối chiếu khi tra cứu theo địa phương.
              </li>
              <li>
                <strong>Con số quyết định nằm ở hệ thống của Bộ GD&amp;ĐT.</strong>{" "}
                Trang này là công cụ tra cứu và so sánh, không thay thế công bố
                chính thức.
              </li>
            </ul>
          </div>
        </section>

        {/* ------------------------------------------------------ Báo lỗi */}
        <section className={styles.baoLoi} aria-labelledby="bao-loi">
          <h2 id="bao-loi" className={styles.baoLoiTitle}>
            Thấy số liệu sai?
          </h2>
          <p className={styles.baoLoiText}>
            Báo cho chúng tôi kèm tên trường, tên ngành và năm. Mỗi báo cáo đều
            được kiểm tra lại với nguồn gốc, và dữ liệu sai được sửa hoặc gỡ xuống.
          </p>
          <Link href="/lien-he" className="btn btn-primary">
            Báo lỗi dữ liệu
          </Link>
        </section>
      </div>
    </>
  );
}
