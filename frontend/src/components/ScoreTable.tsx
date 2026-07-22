import type { DiemChuan } from "@/lib/api";

import styles from "./ScoreTable.module.css";

/**
 * Bảng điểm chuẩn — thành phần dữ liệu quan trọng nhất của site.
 *
 * SERVER COMPONENT, KHÔNG DÙNG JAVASCRIPT PHÍA CLIENT
 * Toàn bộ nội dung phải nằm trong HTML trả về. Nếu bảng chỉ hiện sau khi JS chạy,
 * Googlebot có thể không thấy nó và trang sẽ không bao giờ được xếp hạng — dù
 * trên trình duyệt nhìn vẫn hoàn toàn bình thường. Đây là lỗi SEO tốn kém nhất
 * và khó phát hiện nhất.
 *
 * Vì vậy: gộp nhóm theo năm bằng <details> gốc của HTML thay vì state React.
 * Nội dung các năm cũ vẫn nằm trong HTML (chỉ bị ẩn bằng CSS), nên Google vẫn
 * đọc được, và người dùng không cần chờ JS tải xong mới mở rộng được.
 *
 * MẬT ĐỘ LÀ TÍNH NĂNG
 * Người dùng cần so sánh nhiều dòng cùng lúc để chọn nguyện vọng. Bảng dùng
 * cỡ chữ nhỏ hơn body và khoảng cách chặt — đây là chủ đích, không phải cẩu thả.
 */

interface Props {
  diemChuan: DiemChuan[];
  cacNam: number[];
  tenTruong: string;
}

/**
 * Hiển thị điểm kèm thang điểm khi KHÁC thang 30.
 *
 * ⚠️ CẠM BẪY NGHIỆP VỤ QUAN TRỌNG NHẤT CỦA DỰ ÁN
 * Mỗi phương thức xét tuyển có thang điểm riêng: THPT và học bạ thang 30,
 * đánh giá năng lực HSA thang 150, đánh giá tư duy TSA thang 100, V-ACT thang 1200.
 *
 * Hiển thị "85" trần trụi là gây hiểu nhầm nghiêm trọng — người đọc mặc định
 * thang 30 và tưởng ngành đó cực kỳ khó vào. Với người đang chọn nguyện vọng,
 * hiểu nhầm này có thể khiến họ bỏ qua một cơ hội thật.
 */
function HienThiDiem({ diem, thangDiem }: { diem: number; thangDiem: number }) {
  const khacThangChuan = thangDiem !== 30;
  return (
    <span className={styles.scoreCell}>
      <span className="score">{diem.toFixed(2)}</span>
      {khacThangChuan && (
        <span className={styles.scale} title={`Thang điểm ${thangDiem}`}>
          /{thangDiem}
        </span>
      )}
    </span>
  );
}

function BangMotNam({ ds }: { ds: DiemChuan[] }) {
  return (
    <div className="table-wrap">
      <table className="table">
        <caption className="sr-only">
          Điểm chuẩn theo ngành, phương thức xét tuyển và tổ hợp môn
        </caption>
        <thead>
          <tr>
            <th scope="col">Ngành</th>
            <th scope="col">Phương thức</th>
            <th scope="col">Tổ hợp</th>
            <th scope="col" className="num">
              Điểm chuẩn
            </th>
            <th scope="col" className="num">
              Chỉ tiêu
            </th>
            <th scope="col">Ghi chú</th>
          </tr>
        </thead>
        <tbody>
          {ds.map((d, i) => (
            <tr key={`${d.nganh.slug}-${d.phuong_thuc.ma}-${d.to_hop ?? ""}-${i}`}>
              <td>
                <span className={styles.majorName}>{d.nganh.ten}</span>
                {/* Hệ đào tạo và cơ sở ảnh hưởng lớn tới điểm chuẩn và học phí —
                    cùng một ngành ở phân hiệu thường thấp hơn đáng kể, nên phải
                    hiện rõ chứ không được gộp chung. */}
                {(d.he_dao_tao || d.co_so) && (
                  <span className={styles.majorMeta}>
                    {[d.he_dao_tao, d.co_so].filter(Boolean).join(" · ")}
                  </span>
                )}
                <span className={styles.majorCode}>Mã {d.nganh.ma}</span>
              </td>

              <td className={styles.method}>{d.phuong_thuc.ten}</td>

              <td>
                {d.to_hop ? (
                  <span className="badge badge-neutral">{d.to_hop}</span>
                ) : (
                  <span className="muted text-xs">—</span>
                )}
              </td>

              <td className="num">
                <HienThiDiem diem={d.diem} thangDiem={d.phuong_thuc.thang_diem} />
              </td>

              <td className="num muted">{d.chi_tieu?.toLocaleString("vi-VN") ?? "—"}</td>

              <td className={styles.note}>
                {/* Tiêu chí phụ phải hiển thị NGUYÊN VĂN. Đủ điểm chuẩn nhưng
                    trượt tiêu chí phụ (vd "Toán ≥ 8.0") là tình huống rất hay
                    gặp và gây thiệt hại thật cho thí sinh. */}
                {d.ghi_chu || <span className="muted">—</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ScoreTable({ diemChuan, cacNam, tenTruong }: Props) {
  const namMoiNhat = cacNam[0];
  const cacNamCu = cacNam.slice(1);

  const theoNam = (nam: number) => diemChuan.filter((d) => d.nam === nam);

  // Nguồn công bố — gom các URL duy nhất của năm mới nhất.
  // E-E-A-T: người dùng phải kiểm chứng được mọi con số. Đây cũng là điểm
  // Google đánh giá cao ở nội dung mang tính tra cứu.
  const nguon = Array.from(
    new Set(theoNam(namMoiNhat).map((d) => d.nguon_url).filter(Boolean))
  );

  return (
    <div className={styles.wrap}>
      <section aria-labelledby={`nam-${namMoiNhat}`}>
        <div className={styles.yearHead}>
          <h2 id={`nam-${namMoiNhat}`} className={styles.yearTitle}>
            Năm {namMoiNhat}
          </h2>
          <span className={styles.count}>
            {theoNam(namMoiNhat).length} mức điểm
          </span>
        </div>

        <BangMotNam ds={theoNam(namMoiNhat)} />

        {nguon.length > 0 && (
          <p className={styles.source}>
            Nguồn:{" "}
            {nguon.slice(0, 3).map((url, i) => (
              <span key={url}>
                {i > 0 && ", "}
                <a href={url} target="_blank" rel="noopener nofollow">
                  công bố của {tenTruong}
                </a>
              </span>
            ))}
          </p>
        )}
      </section>

      {/* Các năm trước dùng <details>: nội dung VẪN nằm trong HTML để Google
          đọc được, chỉ ẩn bằng CSS. Mặc định đóng để không làm ngợp người dùng
          — phần lớn chỉ quan tâm năm gần nhất. */}
      {cacNamCu.map((nam) => (
        <details key={nam} className={styles.oldYear}>
          <summary className={styles.oldYearSummary}>
            <span className={styles.yearTitle}>Năm {nam}</span>
            <span className={styles.count}>{theoNam(nam).length} mức điểm</span>
          </summary>
          <div className={styles.oldYearBody}>
            <BangMotNam ds={theoNam(nam)} />
          </div>
        </details>
      ))}
    </div>
  );
}
