import Link from "next/link";

import { congCuSanSang } from "@/lib/cong-cu";

import styles from "./Footer.module.css";

/**
 * Chân trang.
 *
 * Ngoài vai trò điều hướng, đây còn là nơi phục vụ E-E-A-T: liên kết "Nguồn dữ
 * liệu" và "Ban biên tập" cho Google thấy đứng sau dữ liệu là người thật, có
 * trách nhiệm. Với site tra cứu, đó là yếu tố xếp hạng thực sự chứ không phải
 * hình thức.
 *
 * ⚠️ MỌI LIÊN KẾT Ở ĐÂY PHẢI TRỎ TỚI TRANG CÓ THẬT.
 * Footer xuất hiện trên mọi trang, nên một liên kết gãy ở đây là một liên kết
 * gãy nhân với toàn bộ site — Googlebot gặp nó ở mọi lượt crawl. Vì vậy cột
 * "Công cụ" lấy từ `congCuSanSang()` (đã lọc cờ `san_sang`) thay vì viết tay:
 * công cụ chưa làm xong sẽ tự động không xuất hiện.
 */

const COT_CHINH = {
  tieu_de: "Tuyển sinh đại học",
  lien_ket: [
    { nhan: "Điểm chuẩn tất cả các trường", href: "/diem-chuan" },
    { nhan: "Danh sách trường đại học", href: "/dai-hoc" },
    { nhan: "Ngành đào tạo", href: "/nganh-hoc" },
    { nhan: "Tổ hợp môn xét tuyển", href: "/to-hop-mon" },
  ],
};

const COT_VE_CHUNG_TOI = {
  tieu_de: "Về chúng tôi",
  lien_ket: [
    { nhan: "Nguồn dữ liệu", href: "/nguon-du-lieu" },
    { nhan: "Ban biên tập", href: "/ban-bien-tap" },
    { nhan: "Liên hệ", href: "/lien-he" },
    { nhan: "Điều khoản sử dụng", href: "/dieu-khoan" },
  ],
};

const COT = [
  COT_CHINH,
  {
    tieu_de: "Công cụ",
    lien_ket: [
      ...congCuSanSang().map((c) => ({
        nhan: c.ten_ngan,
        href: `/cong-cu/${c.slug}`,
      })),
      // Luôn có ít nhất một mục để cột không rỗng khi mọi công cụ đều chưa xong
      { nhan: "Tất cả công cụ", href: "/cong-cu" },
    ],
  },
  COT_VE_CHUNG_TOI,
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
