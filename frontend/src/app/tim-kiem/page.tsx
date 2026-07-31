/**
 * TRANG KẾT QUẢ TÌM KIẾM
 * URL: /tim-kiem?q=...
 * Render: động (kết quả phụ thuộc tham số truy vấn)
 *
 * VÌ SAO TRANG NÀY BẮT BUỘC PHẢI CÓ
 * Hai chỗ trong hệ thống đã trỏ vào đây từ trước:
 *   1. Ô tìm kiếm ở hero trang chủ — hành động chính của toàn site
 *   2. `websiteJsonLd()` khai báo SearchAction target = /tim-kiem?q=
 *      → tức là ta đã MỜI Google hiển thị ô tìm kiếm của site ngay trong trang
 *        kết quả (sitelinks searchbox)
 * Thiếu trang này thì cả hai đều dẫn tới 404: người dùng mất niềm tin ngay ở
 * hành động đầu tiên, và Google bỏ luôn sitelinks searchbox đã xin được.
 *
 * ⚠️ NOINDEX — CÓ CHỦ Ý, KHÔNG PHẢI SƠ SUẤT
 * Google nói rõ: không index trang kết quả tìm kiếm nội bộ. Số tổ hợp `?q=` là
 * vô hạn, để index sẽ sinh ra hàng nghìn trang gần-trùng-lặp và làm loãng chất
 * lượng trung bình của site. Vẫn để `follow` để Googlebot đi tiếp sang các trang
 * trường/ngành thật.
 *
 * Truy vấn long-tail được phục vụ bằng các trang TĨNH riêng
 * (/[diem]-diem-khoi-[tohop]-hoc-truong-nao), không phải bằng trang này.
 */

import type { Metadata } from "next";
import Link from "next/link";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { OTimKiem } from "@/components/OTimKiem";
import { PageHeader } from "@/components/PageHeader";
import { ApiError, timKiem } from "@/lib/api";

import styles from "./page.module.css";

export const metadata: Metadata = {
  title: "Tìm trường đại học và ngành học",
  description:
    "Tìm trường đại học, ngành đào tạo và điểm chuẩn theo tên. Gõ không dấu vẫn ra kết quả.",
  robots: { index: false, follow: true },
};

interface Props {
  /** Next 15: searchParams là Promise, phải await */
  searchParams: Promise<{ q?: string }>;
}

/** Gợi ý khi chưa gõ gì — giảm ma sát ở trạng thái rỗng. */
const GOI_Y = ["Bách khoa", "Y Hà Nội", "Công nghệ thông tin", "Kinh tế", "Sư phạm"];

export default async function TrangTimKiem({ searchParams }: Props) {
  const { q } = await searchParams;
  const tuKhoa = (q ?? "").trim();

  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Tìm kiếm", path: "/tim-kiem" },
  ];

  // Chưa gõ gì → không gọi API, hiện luôn ô tìm kiếm và vài gợi ý.
  // Gọi API với chuỗi rỗng chỉ tốn một lượt đi mạng để nhận về danh sách rỗng.
  let kq = null;
  let loi = false;
  if (tuKhoa) {
    try {
      kq = await timKiem(tuKhoa);
    } catch (err) {
      // Lỗi tìm kiếm KHÔNG được làm sập trang. Người dùng còn phải sửa lại từ
      // khoá và thử tiếp — ném lỗi lên error boundary sẽ cuốn mất cả ô tìm kiếm.
      if (!(err instanceof ApiError)) throw err;
      loi = true;
    }
  }

  return (
    <div className="container">
      <Breadcrumbs items={duongDan} />

      <PageHeader
        eyebrow="Tìm kiếm"
        title={tuKhoa ? <>Kết quả cho “{tuKhoa}”</> : <>Tìm trường và ngành</>}
        lead={
          tuKhoa
            ? undefined
            : "Nhập tên trường hoặc tên ngành. Gõ không dấu cũng được — bach khoa vẫn ra Bách khoa."
        }
        aside={
          kq && kq.tong > 0 ? (
            <span className="badge badge-accent">{kq.tong} kết quả</span>
          ) : undefined
        }
      />

      <OTimKiem giaTriBanDau={tuKhoa} tuDongFocus={!tuKhoa} />

      {/* aria-live: khi người dùng gõ rồi submit, trình đọc màn hình phải được
          thông báo có kết quả mới. Không có nó, người dùng khiếm thị hoàn toàn
          không biết trang đã đổi nội dung. */}
      <div aria-live="polite" aria-atomic="false">
        {/* ------------------------------------------------- Chưa gõ gì */}
        {!tuKhoa && (
          <div className={styles.suggest}>
            <p className={styles.suggestLabel}>Thử tìm:</p>
            <div className="chipRow">
              {GOI_Y.map((g) => (
                <Link
                  key={g}
                  href={`/tim-kiem?q=${encodeURIComponent(g)}`}
                  className="chip"
                >
                  {g}
                </Link>
              ))}
            </div>
          </div>
        )}

        {/* ------------------------------------------------------- Lỗi API */}
        {loi && (
          <div className="empty">
            <p>
              <strong>Không tìm được lúc này.</strong>
            </p>
            <p className="text-sm">
              Máy chủ dữ liệu đang quá tải. Thử lại sau vài giây.
            </p>
          </div>
        )}

        {/* --------------------------------------------- Từ khoá quá ngắn */}
        {kq?.qua_ngan && (
          <div className="empty">
            <p>
              <strong>Từ khoá quá ngắn.</strong>
            </p>
            <p className="text-sm">Nhập ít nhất 2 chữ cái để tìm.</p>
          </div>
        )}

        {/* ------------------------------------------- Không có kết quả */}
        {kq && !kq.qua_ngan && kq.tong === 0 && (
          <div className="empty">
            <p>
              <strong>Không tìm thấy “{tuKhoa}”.</strong>
            </p>
            <p className="text-sm">
              Thử gõ ngắn hơn — ví dụ “bach khoa” thay vì “đại học bách khoa hà
              nội”. Hoặc xem{" "}
              <Link href="/dai-hoc">danh sách toàn bộ trường</Link>.
            </p>
          </div>
        )}

        {/* --------------------------------------------------- Nhóm trường */}
        {kq && kq.truong.length > 0 && (
          <section className={styles.group} aria-labelledby="nhom-truong">
            <h2 id="nhom-truong" className={styles.groupTitle}>
              Trường
              <span className={styles.count}>{kq.truong.length}</span>
            </h2>

            <ul className={styles.list}>
              {kq.truong.map((t) => (
                <li key={t.slug}>
                  <Link href={t.duong_dan} className={`card card-link ${styles.item}`}>
                    <span className={styles.itemMain}>
                      <span className={styles.itemName}>{t.ten}</span>
                      <span className={styles.itemMeta}>
                        {t.tinh}
                        {/* Loại hình là thông tin người dùng thật sự cân nhắc
                            (học phí công lập thấp hơn nhiều) → cho vào dòng phụ
                            thay vì bắt họ mở trang mới mới biết. */}
                        {typeof t.cong_lap === "boolean" && (
                          <> · {t.cong_lap ? "Công lập" : "Tư thục"}</>
                        )}
                      </span>
                    </span>
                    <span className={styles.itemCode}>{t.ma}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        )}

        {/* ---------------------------------------------------- Nhóm ngành */}
        {kq && kq.nganh.length > 0 && (
          <section className={styles.group} aria-labelledby="nhom-nganh">
            <h2 id="nhom-nganh" className={styles.groupTitle}>
              Ngành học
              <span className={styles.count}>{kq.nganh.length}</span>
            </h2>

            <ul className={styles.list}>
              {kq.nganh.map((n) => (
                <li key={n.slug}>
                  <Link href={n.duong_dan} className={`card card-link ${styles.item}`}>
                    <span className={styles.itemMain}>
                      <span className={styles.itemName}>{n.ten}</span>
                      <span className={styles.itemMeta}>
                        {n.linh_vuc}
                        {n.so_truong_dao_tao ? (
                          <> · {n.so_truong_dao_tao} trường đào tạo</>
                        ) : null}
                      </span>
                    </span>
                    <span className={styles.itemCode}>{n.ma}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
    </div>
  );
}
