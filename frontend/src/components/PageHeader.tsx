import styles from "./PageHeader.module.css";

/**
 * Tiêu đề trang dùng chung cho các trang danh mục.
 *
 * Tách ra thành phần riêng để mọi trang có cùng nhịp khoảng cách và cùng cấu
 * trúc heading. Trước đây mỗi trang tự viết sẽ dẫn tới chỗ thì `--space-6`,
 * chỗ thì `--space-8` — mắt nhận ra sự lệch đó ngay cả khi không chỉ được tên.
 */

interface Props {
  /**
   * Nhãn nhỏ phía trên tiêu đề, định vị trang trong phân cấp site.
   * Nhận ReactNode chứ không chỉ chuỗi, vì nhiều trang muốn nhãn này là liên
   * kết ngược lên trang cha (ví dụ tên nhóm ngành trỏ về hub ngành học).
   */
  eyebrow?: React.ReactNode;
  title: React.ReactNode;
  /** Mô tả ngắn. Nên viết cho người đọc, không nhồi từ khoá. */
  lead?: string;
  /** Thông tin phụ bên phải: ngày cập nhật, số lượng bản ghi... */
  aside?: React.ReactNode;
}

export function PageHeader({ eyebrow, title, lead, aside }: Props) {
  return (
    <header className={styles.header}>
      <div className={styles.main}>
        {eyebrow && <p className={styles.eyebrow}>{eyebrow}</p>}
        <h1 className={styles.title}>{title}</h1>
        {lead && <p className={styles.lead}>{lead}</p>}
      </div>
      {aside && <div className={styles.aside}>{aside}</div>}
    </header>
  );
}
