/**
 * BAN BIÊN TẬP
 * URL: /ban-bien-tap
 * Render: tĩnh
 *
 * ⭐ TRANG E-E-A-T THUẦN TUÝ.
 * Chữ đầu tiên trong E-E-A-T là Experience, chữ thứ ba là Authoritativeness —
 * cả hai đều hỏi cùng một câu: AI làm ra nội dung này. Với truy vấn ảnh hưởng
 * tới quyết định lớn của người dùng, Google đánh giá rất nặng việc site có nêu
 * rõ người chịu trách nhiệm hay không.
 *
 * ⚠️ KHÔNG BỊA TÊN NGƯỜI THẬT. Bịa danh tính biên tập viên là vi phạm chính sách
 * nội dung của Google và huỷ hoại uy tín nếu bị phát hiện. Trang này mô tả trung
 * thực CÁCH LÀM VIỆC và VAI TRÒ; điền tên thật khi đội ngũ đã hình thành.
 */

import type { Metadata } from "next";
import Link from "next/link";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { breadcrumbJsonLd } from "@/lib/seo/jsonld";

import styles from "./page.module.css";

export const metadata: Metadata = {
  title: "Ban biên tập",
  description:
    "Ai làm ra dữ liệu trên trang, nguyên tắc biên tập và cách chúng tôi xử lý " +
    "khi phát hiện số liệu sai.",
  alternates: { canonical: "/ban-bien-tap" },
};

/** Vai trò trong quy trình. Mô tả công việc thật, không phải chức danh trang trí. */
const VAI_TRO = [
  {
    ten: "Biên tập dữ liệu tuyển sinh",
    mo_ta:
      "Đối chiếu từng bản ghi điểm chuẩn với công bố gốc của trường trước khi duyệt " +
      "hiển thị. Quyết định gỡ dữ liệu khi nguồn mâu thuẫn nhau.",
  },
  {
    ten: "Kỹ thuật dữ liệu",
    mo_ta:
      "Xây và vận hành hệ thống thu thập, phát hiện bất thường và cảnh báo khi số " +
      "liệu lệch khỏi xu hướng nhiều năm.",
  },
  {
    ten: "Nội dung hướng nghiệp",
    mo_ta:
      "Viết và rà soát phần mô tả ngành nghề, bảo đảm bám sát danh mục ngành cấp IV " +
      "của Bộ GD&ĐT thay vì mô tả cảm tính.",
  },
];

const NGUYEN_TAC = [
  {
    ten: "Không đăng dữ liệu chưa kiểm chứng",
    mo_ta:
      "Bản ghi chưa có người đối chiếu với nguồn gốc thì không hiển thị, kể cả trong " +
      "ngày công bố điểm chuẩn khi áp lực đăng nhanh là lớn nhất.",
  },
  {
    ten: "Luôn dẫn nguồn",
    mo_ta:
      "Mỗi con số kèm đường dẫn tới công bố gốc và ngày cập nhật, để bạn tự kiểm " +
      "chứng mà không cần tin lời chúng tôi.",
  },
  {
    ten: "Sửa lỗi công khai",
    mo_ta:
      "Khi phát hiện sai, dữ liệu được sửa hoặc gỡ ngay và ngày cập nhật thay đổi " +
      "theo. Chúng tôi không âm thầm chỉnh số.",
  },
  {
    ten: "Tách bạch nội dung và quảng cáo",
    mo_ta:
      "Nội dung có tài trợ được ghi nhãn rõ. Không có khoản chi trả nào làm thay đổi " +
      "số liệu điểm chuẩn hoặc thứ tự hiển thị của các trường.",
  },
];

export default function TrangBanBienTap() {
  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Ban biên tập", path: "/ban-bien-tap" },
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
          eyebrow="Về chúng tôi"
          title="Ban biên tập"
          lead="Dữ liệu tuyển sinh ảnh hưởng tới quyết định lớn của học sinh. Bạn có quyền biết ai làm ra nó và họ làm theo nguyên tắc nào."
        />

        <section className="section" aria-labelledby="vai-tro">
          <h2 id="vai-tro" className={styles.h2}>
            Công việc được chia thế nào
          </h2>

          <ul className={styles.ds}>
            {VAI_TRO.map((v) => (
              <li key={v.ten} className={`card ${styles.item}`}>
                <h3 className={styles.itemTen}>{v.ten}</h3>
                <p className={styles.itemMoTa}>{v.mo_ta}</p>
              </li>
            ))}
          </ul>
        </section>

        <section className="section" aria-labelledby="nguyen-tac">
          <h2 id="nguyen-tac" className={styles.h2}>
            Bốn nguyên tắc biên tập
          </h2>

          <ol className={styles.nguyenTac}>
            {NGUYEN_TAC.map((n, i) => (
              <li key={n.ten} className={styles.ntItem}>
                <span className={styles.ntSo} aria-hidden="true">
                  {i + 1}
                </span>
                <div>
                  <h3 className={styles.itemTen}>{n.ten}</h3>
                  <p className={styles.itemMoTa}>{n.mo_ta}</p>
                </div>
              </li>
            ))}
          </ol>
        </section>

        <section className={styles.cta} aria-labelledby="gop-y">
          <h2 id="gop-y" className={styles.ctaTitle}>
            Góp ý cho chúng tôi
          </h2>
          <p className={styles.ctaText}>
            Phát hiện số liệu sai, hoặc thấy một phần nội dung viết chưa rõ? Đó là
            phản hồi có giá trị nhất chúng tôi nhận được.
          </p>
          <div className="row">
            <Link href="/lien-he" className="btn btn-primary">
              Gửi góp ý
            </Link>
            <Link href="/nguon-du-lieu" className="btn btn-secondary">
              Xem quy trình kiểm chứng
            </Link>
          </div>
        </section>
      </div>
    </>
  );
}
