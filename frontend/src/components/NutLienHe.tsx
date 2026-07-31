"use client";

/**
 * NÚT LIÊN HỆ NỔI — trên trang hồ sơ trường
 *
 * VÌ SAO CÓ COMPONENT NÀY
 * Thí sinh xem điểm chuẩn xong thường vướng đúng một câu: "vậy giờ nộp hồ sơ
 * kiểu gì?". Câu đó không có trong bảng số, và nếu phải mở tab mới đi tìm thì
 * họ rời site. Nút này giữ họ lại đúng khoảnh khắc đó.
 *
 * HAI NHÓM KÊNH, CỐ Ý TÁCH RIÊNG
 *   • Của TRƯỜNG — hỏi về ngành, chỉ tiêu, hồ sơ riêng của trường đó.
 *     Nguồn: cổng tuyển sinh Bộ GD&ĐT, nên là số/email CHÍNH THỨC.
 *   • Của SITE — hỏi về quy chế chung, cách chọn nguyện vọng, so sánh trường.
 *     Cấu hình qua NEXT_PUBLIC_ZALO_OA / _FACEBOOK_PAGE / _HOTLINE.
 *
 * Gộp hai nhóm vào một danh sách phẳng sẽ khiến người dùng gọi nhầm trường để
 * hỏi việc site nên trả lời, và ngược lại.
 *
 * KHÔNG THU THẬP DỮ LIỆU CÁ NHÂN
 * Mọi kênh đều là link ra ngoài (tel:, mailto:, zalo.me, m.me). Không có form,
 * không lưu gì vào database — tránh hoàn toàn nghĩa vụ theo Nghị định
 * 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân.
 */

import { useCallback, useEffect, useId, useRef, useState } from "react";

import type { LienHeTruong } from "@/lib/api";
import { clientEnv } from "@/lib/env";

import styles from "./NutLienHe.module.css";

interface Props {
  tenTruong: string;
  lienHe: LienHeTruong;
  website: string;
}

interface Kenh {
  khoa: string;
  nhan: string;
  phu: string;
  href: string;
  icon: React.ReactNode;
  /** Kênh ra ngoài site — cần rel="noopener" và target="_blank". */
  ngoai: boolean;
}

/* Icon vẽ inline thay vì dùng thư viện: bộ này chỉ 5 hình, thêm một dependency
   cho ngần ấy là đánh đổi tồi về kích thước bundle và Core Web Vitals. */

function IconZalo() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M12 3C6.9 3 2.8 6.5 2.8 10.9c0 2.5 1.3 4.7 3.4 6.1-.1.6-.5 2-.6 2.3-.1.4.2.4.4.3.2-.1 2.4-1.6 3.3-2.2.9.2 1.8.3 2.7.3 5.1 0 9.2-3.5 9.2-7.9S17.1 3 12 3Z"
      />
    </svg>
  );
}

function IconMessenger() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M12 3C6.9 3 3 6.8 3 11.1c0 2.4 1.2 4.6 3.1 6v3.1l2.9-1.6c.8.2 1.6.3 2.5.3 5.1 0 9-3.8 9-8.1S17.1 3 12 3Zm.9 10.7-2.3-2.4-4.4 2.4 4.9-5.2 2.3 2.4 4.4-2.4-4.9 5.2Z"
      />
    </svg>
  );
}

function IconDienThoai() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.2.2 2.4.6 3.6.1.3 0 .7-.2 1l-2.3 2.2Z"
      />
    </svg>
  );
}

function IconEmail() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M20 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2Zm0 4.2-8 5-8-5V6l8 5 8-5v2.2Z"
      />
    </svg>
  );
}

function IconWeb() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm6.9 6h-3a15.6 15.6 0 0 0-1.4-3.6A8 8 0 0 1 18.9 8ZM12 4.2c.7 1 1.2 2.2 1.6 3.8h-3.2c.4-1.6.9-2.8 1.6-3.8ZM4.3 14a8 8 0 0 1 0-4h3.4a16.9 16.9 0 0 0 0 4H4.3Zm.8 2h3a15.6 15.6 0 0 0 1.4 3.6A8 8 0 0 1 5.1 16Zm3-8h-3a8 8 0 0 1 4.4-3.6A15.6 15.6 0 0 0 8.1 8Zm3.9 11.8c-.7-1-1.2-2.2-1.6-3.8h3.2c-.4 1.6-.9 2.8-1.6 3.8ZM14 14h-4a15 15 0 0 1 0-4h4a15 15 0 0 1 0 4Zm.5 5.6a15.6 15.6 0 0 0 1.4-3.6h3a8 8 0 0 1-4.4 3.6Zm1.8-5.6a16.9 16.9 0 0 0 0-4h3.4a8 8 0 0 1 0 4h-3.4Z"
      />
    </svg>
  );
}

function IconChat() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M20 2H4a2 2 0 0 0-2 2v18l4-4h14a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2ZM7 9h10v2H7V9Zm0 4h7v2H7v-2ZM7 5h10v2H7V5Z"
      />
    </svg>
  );
}

function IconDong() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M19 6.4 17.6 5 12 10.6 6.4 5 5 6.4l5.6 5.6L5 17.6 6.4 19l5.6-5.6 5.6 5.6 1.4-1.4-5.6-5.6L19 6.4Z"
      />
    </svg>
  );
}

/**
 * Bỏ ký tự trang trí khỏi số điện thoại để dựng link `tel:`.
 *
 * Trường công bố số kiểu '0283.896.3883' hoặc '(84-236)3967585'. Cột `phone`
 * lưu nguyên văn (chuẩn hoá lúc lưu dễ làm hỏng mã vùng), nên phải làm sạch ở
 * đây. Giữ dấu '+' đầu chuỗi vì đó là phần có nghĩa của số quốc tế.
 */
function soDienThoaiThanhTel(so: string): string {
  const sach = so.replace(/[^\d+]/g, "");
  return sach.startsWith("+") ? sach : sach.replace(/\+/g, "");
}

/** Link Zalo: nhận cả ID thuần lẫn URL đầy đủ. */
function linkZalo(gia_tri: string): string {
  return gia_tri.startsWith("http") ? gia_tri : `https://zalo.me/${gia_tri}`;
}

/** Link Messenger: nhận cả tên page lẫn URL đầy đủ. */
function linkMessenger(gia_tri: string): string {
  return gia_tri.startsWith("http") ? gia_tri : `https://m.me/${gia_tri}`;
}

export function NutLienHe({ tenTruong, lienHe, website }: Props) {
  const [mo, datMo] = useState(false);
  const boc = useRef<HTMLDivElement>(null);
  const nutRef = useRef<HTMLButtonElement>(null);
  const maMenu = useId();

  const dong = useCallback(() => {
    datMo(false);
    // Trả tiêu điểm về nút mở. Không làm bước này thì người dùng bàn phím bị
    // "rơi" về đầu trang sau khi đóng menu.
    nutRef.current?.focus();
  }, []);

  useEffect(() => {
    if (!mo) return;

    function xuLyPhim(e: KeyboardEvent) {
      if (e.key === "Escape") dong();
    }
    function xuLyBamNgoai(e: MouseEvent) {
      if (boc.current && !boc.current.contains(e.target as Node)) datMo(false);
    }

    document.addEventListener("keydown", xuLyPhim);
    document.addEventListener("mousedown", xuLyBamNgoai);
    return () => {
      document.removeEventListener("keydown", xuLyPhim);
      document.removeEventListener("mousedown", xuLyBamNgoai);
    };
  }, [mo, dong]);

  // --- Kênh của trường ---
  const kenhTruong: Kenh[] = [];

  if (lienHe.zalo) {
    kenhTruong.push({
      khoa: "zalo-truong",
      nhan: "Zalo của trường",
      phu: "Nhắn tin trực tiếp",
      href: linkZalo(lienHe.zalo),
      icon: <IconZalo />,
      ngoai: true,
    });
  }
  if (lienHe.facebook) {
    kenhTruong.push({
      khoa: "fb-truong",
      nhan: "Messenger của trường",
      phu: "Nhắn tin trực tiếp",
      href: linkMessenger(lienHe.facebook),
      icon: <IconMessenger />,
      ngoai: true,
    });
  }
  if (lienHe.dien_thoai) {
    kenhTruong.push({
      khoa: "tel-truong",
      nhan: lienHe.dien_thoai,
      phu: "Điện thoại tuyển sinh",
      href: `tel:${soDienThoaiThanhTel(lienHe.dien_thoai)}`,
      icon: <IconDienThoai />,
      ngoai: false,
    });
  }
  if (lienHe.email) {
    kenhTruong.push({
      khoa: "mail-truong",
      nhan: lienHe.email,
      phu: "Email tuyển sinh",
      // Soạn sẵn tiêu đề: thí sinh ngại viết email, một dòng gợi ý làm giảm
      // rào cản đáng kể.
      href: `mailto:${lienHe.email}?subject=${encodeURIComponent(
        `Hỏi về tuyển sinh ${tenTruong}`
      )}`,
      icon: <IconEmail />,
      ngoai: false,
    });
  }
  if (website) {
    kenhTruong.push({
      khoa: "web-truong",
      nhan: "Website tuyển sinh",
      phu: "Trang chính thức",
      href: website,
      icon: <IconWeb />,
      ngoai: true,
    });
  }

  // --- Kênh tư vấn của site ---
  const kenhSite: Kenh[] = [];

  if (clientEnv.NEXT_PUBLIC_ZALO_OA) {
    kenhSite.push({
      khoa: "zalo-site",
      nhan: "Chat Zalo tư vấn",
      phu: "Hỏi về hồ sơ, nguyện vọng",
      href: linkZalo(clientEnv.NEXT_PUBLIC_ZALO_OA),
      icon: <IconZalo />,
      ngoai: true,
    });
  }
  if (clientEnv.NEXT_PUBLIC_FACEBOOK_PAGE) {
    kenhSite.push({
      khoa: "fb-site",
      nhan: "Chat Messenger",
      phu: "Hỏi về hồ sơ, nguyện vọng",
      href: linkMessenger(clientEnv.NEXT_PUBLIC_FACEBOOK_PAGE),
      icon: <IconMessenger />,
      ngoai: true,
    });
  }
  if (clientEnv.NEXT_PUBLIC_HOTLINE) {
    kenhSite.push({
      khoa: "tel-site",
      nhan: clientEnv.NEXT_PUBLIC_HOTLINE,
      phu: "Hotline tư vấn",
      href: `tel:${soDienThoaiThanhTel(clientEnv.NEXT_PUBLIC_HOTLINE)}`,
      icon: <IconDienThoai />,
      ngoai: false,
    });
  }

  // Không có kênh nào thì không render gì. Nút mở ra danh sách rỗng còn tệ hơn
  // là không có nút.
  if (kenhTruong.length === 0 && kenhSite.length === 0) return null;

  return (
    <div className={styles.boc} ref={boc}>
      {mo && (
        <div className={styles.bang} id={maMenu} role="dialog" aria-label="Kênh liên hệ">
          <div className={styles.bangDau}>
            <strong className={styles.bangTieuDe}>Liên hệ &amp; tư vấn</strong>
            <button
              type="button"
              className={styles.nutDong}
              onClick={dong}
              aria-label="Đóng"
            >
              <IconDong />
            </button>
          </div>

          {kenhSite.length > 0 && (
            <>
              <p className={styles.nhomNhan}>Tư vấn chung</p>
              <ul className={styles.dsKenh}>
                {kenhSite.map((k) => (
                  <MucKenh key={k.khoa} kenh={k} />
                ))}
              </ul>
            </>
          )}

          {kenhTruong.length > 0 && (
            <>
              <p className={styles.nhomNhan}>Liên hệ trực tiếp {tenTruong}</p>
              <ul className={styles.dsKenh}>
                {kenhTruong.map((k) => (
                  <MucKenh key={k.khoa} kenh={k} />
                ))}
              </ul>
            </>
          )}

          <p className={styles.ghiChu}>
            Thông tin liên hệ lấy từ cổng tuyển sinh Bộ GD&amp;ĐT.
          </p>
        </div>
      )}

      <button
        type="button"
        ref={nutRef}
        className={styles.nut}
        onClick={() => datMo((v) => !v)}
        aria-expanded={mo}
        aria-controls={mo ? maMenu : undefined}
        aria-label={mo ? "Đóng kênh liên hệ" : "Mở kênh liên hệ và tư vấn"}
      >
        <span className={styles.nutIcon}>{mo ? <IconDong /> : <IconChat />}</span>
        <span className={styles.nutChu}>Tư vấn</span>
      </button>
    </div>
  );
}

function MucKenh({ kenh }: { kenh: Kenh }) {
  return (
    <li>
      <a
        href={kenh.href}
        className={styles.kenh}
        {...(kenh.ngoai
          ? // nofollow: link ra ngoài do dữ liệu sinh, không phải liên kết
            // biên tập — không nên truyền link equity cho hàng trăm domain.
            { target: "_blank", rel: "noopener noreferrer nofollow" }
          : {})}
      >
        <span className={styles.kenhIcon} aria-hidden="true">
          {kenh.icon}
        </span>
        <span className={styles.kenhChu}>
          <strong>{kenh.nhan}</strong>
          <span className={styles.kenhPhu}>{kenh.phu}</span>
        </span>
      </a>
    </li>
  );
}
