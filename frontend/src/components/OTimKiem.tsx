/**
 * Ô TÌM KIẾM DÙNG CHUNG
 *
 * ⚠️ VÌ SAO LÀ <form method="get"> CHỨ KHÔNG PHẢI onSubmit + router.push
 *
 * Đây là Client Component, nhưng phần tìm kiếm vẫn dựa hoàn toàn vào form gốc
 * của HTML. Lý do rất cụ thể với nhóm người dùng này: rất nhiều học sinh vào
 * site bằng 3G/4G yếu ở vùng xa, và bundle JavaScript có thể chưa tải xong khi
 * họ đã gõ và bấm Enter. Form gốc hoạt động ngay khi HTML về tới, không cần chờ
 * JS. Với người đang lo lắng tra điểm, đó là khác biệt thật sự.
 *
 * JavaScript ở đây chỉ THÊM tiện nghi (autofocus, xoá nhanh), không bao giờ là
 * điều kiện để tìm kiếm hoạt động. Đây là progressive enhancement đúng nghĩa.
 */

"use client";

import { useEffect, useRef, useState } from "react";

import styles from "./OTimKiem.module.css";

interface Props {
  /** Giá trị lấy từ ?q= để người dùng sửa lại từ khoá thay vì gõ lại từ đầu */
  giaTriBanDau?: string;
  /** Chỉ nên bật khi ô tìm kiếm LÀ mục đích của trang (trang /tim-kiem rỗng) */
  tuDongFocus?: boolean;
}

export function OTimKiem({ giaTriBanDau = "", tuDongFocus = false }: Props) {
  const [giaTri, setGiaTri] = useState(giaTriBanDau);
  const oNhap = useRef<HTMLInputElement>(null);

  useEffect(() => {
    // Dùng useEffect chứ không dùng thuộc tính autoFocus của HTML: autoFocus
    // cuộn trang xuống ô nhập ngay khi tải, làm mất tiêu đề khỏi màn hình trên
    // điện thoại. Ở đây focus mà KHÔNG cuộn.
    if (tuDongFocus) oNhap.current?.focus({ preventScroll: true });
  }, [tuDongFocus]);

  // Giữ ô nhập đồng bộ khi người dùng bấm Back/Forward — Next tái dùng
  // component nên state cũ sẽ dính lại và hiện từ khoá không khớp với URL.
  useEffect(() => {
    setGiaTri(giaTriBanDau);
  }, [giaTriBanDau]);

  return (
    <form action="/tim-kiem" method="get" className={styles.form} role="search">
      <label htmlFor="q" className="sr-only">
        Tìm trường đại học hoặc ngành học
      </label>

      <div className={styles.field}>
        <span className={styles.icon} aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 20 20" fill="none">
            <circle cx="8.5" cy="8.5" r="5.5" stroke="currentColor" strokeWidth="1.7" />
            <path
              d="m12.8 12.8 4 4"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
            />
          </svg>
        </span>

        <input
          ref={oNhap}
          id="q"
          name="q"
          type="search"
          className={styles.input}
          placeholder="Tên trường hoặc ngành — ví dụ: bach khoa"
          value={giaTri}
          onChange={(e) => setGiaTri(e.target.value)}
          autoComplete="off"
          // enterKeyHint đổi nhãn phím Enter trên bàn phím ảo thành "tìm kiếm".
          // Chi tiết nhỏ nhưng loại bỏ được một khoảnh khắc do dự trên điện thoại.
          enterKeyHint="search"
        />

        {/* Nút xoá chỉ hiện khi có chữ. Là <button type="button"> — nếu để
            type mặc định ("submit") thì bấm xoá lại gửi form. */}
        {giaTri && (
          <button
            type="button"
            className={styles.clear}
            onClick={() => {
              setGiaTri("");
              oNhap.current?.focus();
            }}
            aria-label="Xoá từ khoá"
          >
            <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">
              <path
                d="m3.5 3.5 7 7m0-7-7 7"
                stroke="currentColor"
                strokeWidth="1.7"
                strokeLinecap="round"
              />
            </svg>
          </button>
        )}
      </div>

      <button type="submit" className={`btn btn-primary ${styles.submit}`}>
        Tìm
      </button>
    </form>
  );
}
