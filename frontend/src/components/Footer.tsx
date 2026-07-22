import Link from "next/link";

import styles from "./Footer.module.css";

/**
 * Chân trang.
 *
 * Ngoài vai trò điều hướng, đây còn là nơi phục vụ E-E-A-T: liên kết "Nguồn dữ
 * liệu" và "Ban biên tập" cho Google thấy đứng sau dữ liệu là người thật, có
 * trách nhiệm. Với site tra cứu, đó là yếu tố xếp hạng thực sự chứ không phải
 * hình thức.
 */

const COT = [
  {
    tieu_de: "Tuyển sinh đại học",
    lien_ket: [
      { nhan: "Điểm chuẩn tất cả các trường", href: "/diem-chuan" },
      { nhan: "Danh sách trường đại học", href: "/dai-hoc" },
      { nhan: "Ngành đào tạo", href: "/nganh-hoc" },
      { nhan: "Tổ hợp môn xét tuyển", href: "/to-hop-mon" },
    ],
  },
  {
    tieu_de: "Công cụ",
    lien_ket: [
      { nhan: "Tính điểm xét tuyển", href: "/cong-cu/tinh-diem-xet-tuyen" },
      { nhan: "Tính điểm học bạ", href: "/cong-cu/tinh-diem-hoc-ba" },
      { nhan: "Quy đổi điểm giữa phương thức", href: "/cong-cu/quy-doi-diem" },
      { nhan: "Đếm ngược kỳ thi", href: "/cong-cu/dem-nguoc" },
    ],
  },
  {
    tieu_de: "Về chúng tôi",
    lien_ket: [
      { nhan: "Nguồn dữ liệu", href: "/nguon-du-lieu" },
      { nhan: "Ban biên tập", href: "/ban-bien-tap" },
      { nhan: "Liên hệ", href: "/lien-he" },
      { nhan: "Điều khoản sử dụng", href: "/dieu-khoan" },
    ],
  },
];

export function Footer() {
  return (
    <footer className={styles.footer}>
      <div className="container">
        <div className={styles.grid}>
          <div className={styles.brand}>
            <div className={styles.logo}>
              <span className={styles.dot} aria-hidden="true" />
              <span className={styles.logoText}>Tra cứu điểm thi</span>
            </div>
            <p className={styles.tagline}>
              Dữ liệu điểm chuẩn, tuyển sinh và hướng nghiệp — tổng hợp từ công bố
              chính thức của các trường và Bộ Giáo dục &amp; Đào tạo.
            </p>
          </div>

          {COT.map((cot) => (
            <nav key={cot.tieu_de} aria-labelledby={`ft-${cot.tieu_de}`}>
              <h2 id={`ft-${cot.tieu_de}`} className={styles.colTitle}>
                {cot.tieu_de}
              </h2>
              <ul className={styles.list}>
                {cot.lien_ket.map((lk) => (
                  <li key={lk.href}>
                    <Link href={lk.href} className={styles.link}>
                      {lk.nhan}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          ))}
        </div>

        <div className={styles.bottom}>
          <p className="text-xs muted">
            © {new Date().getFullYear()} Tra cứu điểm thi. Dữ liệu mang tính tham
            khảo — vui lòng đối chiếu với công bố chính thức của trường trước khi
            đăng ký nguyện vọng.
          </p>
        </div>
      </div>
    </footer>
  );
}
