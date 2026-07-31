"use client";

/**
 * TRANG LỖI (error boundary của App Router)
 *
 * Bắt lỗi xảy ra khi render bất kỳ trang nào. Bắt buộc là Client Component —
 * React cần nút "thử lại" chạy ở phía trình duyệt.
 *
 * BỐI CẢNH RIÊNG CỦA SITE NÀY
 * Ngày công bố điểm chuẩn (~10–13/08) lưu lượng tăng vọt và API có thể quá tải.
 * Đúng lúc đó, đúng nhóm người đang căng thẳng nhất, sẽ có người gặp trang này.
 * Nên nó phải: nói rõ đây là lỗi phía hệ thống (không phải lỗi người dùng), cho
 * nút thử lại, và cho đường đi tiếp.
 *
 * 🔒 KHÔNG BAO GIỜ in `error.message` ra trang. Thông điệp lỗi phía server có
 * thể chứa đường dẫn nội bộ, tên biến môi trường hoặc câu SQL. `error.digest`
 * là mã băm an toàn do Next sinh ra — đủ để đối chiếu với log server.
 */

import Link from "next/link";
import { useEffect } from "react";

import styles from "./error.module.css";

interface Props {
  error: Error & { digest?: string };
  reset: () => void;
}

export default function TrangLoi({ error, reset }: Props) {
  useEffect(() => {
    // Ghi log ở console trình duyệt để còn lần ra được khi debug.
    // Chỗ này là nơi gắn Sentry/GlitchTip khi dựng giám sát lỗi.
    console.error("[error boundary]", error);
  }, [error]);

  return (
    <div className="container">
      <div className={styles.wrap}>
        <span className={styles.icon} aria-hidden="true">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
            <path
              d="M12 8v5m0 3.5v.01M10.3 3.9 2.4 17.6A2 2 0 0 0 4.1 20.6h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </span>

        <h1 className={styles.title}>Không tải được dữ liệu</h1>

        <p className={styles.lead}>
          Lỗi nằm ở phía hệ thống, không phải do bạn. Thường là do máy chủ dữ liệu
          đang quá tải — bấm thử lại sau vài giây thường là được.
        </p>

        <div className={styles.actions}>
          {/* reset() render lại nhánh bị lỗi mà không nạp lại cả trang —
              nhanh hơn nhiều so với F5 và giữ được vị trí cuộn. */}
          <button type="button" onClick={reset} className="btn btn-primary">
            Thử lại
          </button>
          <Link href="/" className="btn btn-secondary">
            Về trang chủ
          </Link>
        </div>

        {/* Mã lỗi chỉ hiện khi Next có sinh digest. Đây là thứ người dùng gửi
            cho ta khi báo lỗi, nên phải chọn/copy được — không đặt trong ảnh. */}
        {error.digest && (
          <p className={styles.digest}>
            Mã lỗi: <code>{error.digest}</code>
          </p>
        )}
      </div>
    </div>
  );
}
