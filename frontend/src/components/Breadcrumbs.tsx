import Link from "next/link";

import styles from "./Breadcrumbs.module.css";

/**
 * Đường dẫn phân cấp.
 *
 * Đặt trên MỌI trang dữ liệu. Hai vai trò:
 *
 *   1. Người dùng — biết mình đang ở đâu trong cấu trúc site và quay lui được
 *      một cấp mà không cần nút Back của trình duyệt.
 *
 *   2. SEO — Google thay URL thô bằng chuỗi breadcrumb dễ đọc trong kết quả
 *      tìm kiếm, và hiểu được quan hệ phân cấp giữa 500.000 trang.
 *
 * JSON-LD BreadcrumbList được khai báo riêng ở từng trang (xem lib/seo/jsonld.ts)
 * chứ không đặt ở đây, vì nó phải nằm cạnh các schema khác của trang để dễ rà soát.
 */

interface Props {
  items: { name: string; path: string }[];
}

export function Breadcrumbs({ items }: Props) {
  return (
    <nav aria-label="Đường dẫn" className={styles.nav}>
      <ol className={styles.list}>
        {items.map((item, i) => {
          const cuoiCung = i === items.length - 1;
          return (
            <li key={item.path} className={styles.item}>
              {cuoiCung ? (
                // Mục cuối là trang hiện tại — không phải liên kết.
                // aria-current cho trình đọc màn hình biết đây là vị trí hiện tại.
                <span aria-current="page" className={styles.current}>
                  {item.name}
                </span>
              ) : (
                <>
                  <Link href={item.path} className={styles.link}>
                    {item.name}
                  </Link>
                  <span className={styles.sep} aria-hidden="true">
                    /
                  </span>
                </>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
