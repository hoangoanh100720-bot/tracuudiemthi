import Link from "next/link";

import styles from "./Header.module.css";

/**
 * Điều hướng chính.
 *
 * Server Component — không có JavaScript phía client. Menu mobile dùng thẻ
 * <details> gốc của HTML thay vì state React: hoạt động khi JS chưa tải xong,
 * đóng/mở được bằng bàn phím sẵn, và không tốn byte JS nào.
 */

const MENU = [
  { nhan: "Điểm chuẩn", href: "/diem-chuan" },
  { nhan: "Trường đại học", href: "/dai-hoc" },
  { nhan: "Ngành học", href: "/nganh-hoc" },
  { nhan: "Tổ hợp môn", href: "/to-hop-mon" },
  { nhan: "Công cụ", href: "/cong-cu" },
];

export function Header() {
  return (
    <header className={styles.header}>
      <div className={`container ${styles.inner}`}>
        <Link href="/" className={styles.logo} aria-label="Về trang chủ">
          {/* Dấu chấm accent — chi tiết nhỏ tạo dấu ấn thương hiệu mà không
              cần tới file ảnh logo, nên không tốn thêm request nào. */}
          <span className={styles.dot} aria-hidden="true" />
          <span className={styles.logoText}>
            Tra cứu<span className={styles.logoAccent}>điểm thi</span>
          </span>
        </Link>

        <nav className={styles.nav} aria-label="Điều hướng chính">
          {MENU.map((m) => (
            <Link key={m.href} href={m.href} className={styles.navLink}>
              {m.nhan}
            </Link>
          ))}
        </nav>

        <details className={styles.mobileMenu}>
          <summary className={styles.mobileToggle} aria-label="Mở menu">
            <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">
              <path
                d="M3 5h14M3 10h14M3 15h14"
                stroke="currentColor"
                strokeWidth="1.6"
                strokeLinecap="round"
              />
            </svg>
          </summary>
          <nav className={styles.mobileNav} aria-label="Điều hướng chính">
            {MENU.map((m) => (
              <Link key={m.href} href={m.href} className={styles.mobileLink}>
                {m.nhan}
              </Link>
            ))}
          </nav>
        </details>
      </div>
    </header>
  );
}
