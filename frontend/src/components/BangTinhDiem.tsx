"use client";

/**
 * BẢNG TÍNH ĐIỂM XÉT TUYỂN
 *
 * Archetype: FORM + kết quả tức thời. Quy tắc áp dụng ở đây:
 *   • nhãn nằm TRÊN ô nhập (mắt đọc dọc nhanh hơn đọc ngang)
 *   • gộp nhóm bằng <fieldset> thật, không phải <div> có chữ to
 *   • báo lỗi ngay cạnh ô sai, không dồn hết lên đầu form
 *   • không có nút "Tính" — kết quả cập nhật theo từng lần gõ
 *
 * VÌ SAO KHÔNG CÓ NÚT "TÍNH"
 * Phép tính rẻ và chạy hoàn toàn ở trình duyệt. Bắt bấm thêm một nút chỉ để
 * thấy con số là thêm ma sát vô nghĩa — và học sinh thường muốn thử nhiều mức
 * điểm liên tiếp ("nếu Toán được 8,5 thì sao"). Cập nhật tức thời biến công cụ
 * thành thứ chơi được, đó chính là lý do người ta ở lại trang.
 *
 * ⚠️ Kết quả được bọc trong aria-live="polite": không có nó, người dùng trình
 * đọc màn hình gõ điểm vào rồi không bao giờ biết con số đã đổi.
 */

import { useMemo, useState } from "react";

import {
  DOI_TUONG,
  KHU_VUC,
  THANG_DIEM,
  tinhDiemXetTuyen,
} from "@/lib/diem-uu-tien";

import styles from "./BangTinhDiem.module.css";

/** Ba ô nhập điểm. Nhãn để trống có chủ ý — người dùng tự gán môn của mình. */
const SO_MON = 3;

/** Giá trị ô nhập giữ ở dạng CHUỖI, không phải số — xem ghi chú trong component. */
type ODiem = string;

export function BangTinhDiem() {
  /**
   * ⚠️ Vì sao state là chuỗi chứ không phải number:
   * Người dùng đang gõ "8." là trạng thái hợp lệ giữa đường. Nếu ép sang number
   * ngay, "8." thành 8 và dấu chấm vừa gõ bị xoá khỏi ô — không gõ được số thập
   * phân nữa. Đây là lỗi rất hay gặp ở form nhập số.
   */
  const [diem, setDiem] = useState<ODiem[]>(Array(SO_MON).fill(""));
  const [maKhuVuc, setMaKhuVuc] = useState("KV3");
  const [maDoiTuong, setMaDoiTuong] = useState("0");

  const khuVuc = KHU_VUC.find((k) => k.ma === maKhuVuc) ?? KHU_VUC[0];
  const doiTuong = DOI_TUONG.find((d) => d.ma === maDoiTuong) ?? DOI_TUONG[0];

  /** Chỉ số các ô có giá trị không hợp lệ — dùng để báo lỗi ngay tại ô đó. */
  const oLoi = useMemo(
    () =>
      diem
        .map((v, i) => {
          if (v === "") return -1;
          const n = Number(v);
          return Number.isNaN(n) || n < 0 || n > 10 ? i : -1;
        })
        .filter((i) => i >= 0),
    [diem]
  );

  const daNhapDu = diem.every((v) => v !== "") && oLoi.length === 0;

  const kq = useMemo(
    () => tinhDiemXetTuyen(diem.map((v) => Number(v) || 0), khuVuc.diem, doiTuong.diem),
    [diem, khuVuc.diem, doiTuong.diem]
  );

  function doiDiem(i: number, giaTri: string) {
    setDiem((truoc) => {
      const sau = [...truoc];
      // Chấp nhận cả dấu phẩy — bàn phím tiếng Việt và thói quen viết số của
      // học sinh đều dùng "8,5". Không đổi thì Number("8,5") ra NaN và người
      // dùng thấy ô báo lỗi mà không hiểu vì sao.
      sau[i] = giaTri.replace(",", ".");
      return sau;
    });
  }

  // Tỉ lệ để vẽ thanh đo. Kẹp trong [0,1] vì điểm ưu tiên có thể đẩy tổng vượt 30.
  const tiLe = Math.min(1, Math.max(0, kq.diemXetTuyen / THANG_DIEM));

  return (
    <div className={styles.wrap}>
      {/* ============================================================ FORM */}
      <form className={styles.form} onSubmit={(e) => e.preventDefault()}>
        <fieldset className={styles.fieldset}>
          <legend className={styles.legend}>Điểm ba môn trong tổ hợp</legend>
          <p className={styles.hint}>
            Thang 10 mỗi môn. Nhập điểm thi tốt nghiệp THPT.
          </p>

          <div className={styles.diemRow}>
            {diem.map((v, i) => {
              const coLoi = oLoi.includes(i);
              const id = `mon-${i}`;
              return (
                <div key={id} className={styles.diemField}>
                  <label htmlFor={id} className={styles.label}>
                    Môn {i + 1}
                  </label>
                  <input
                    id={id}
                    // inputMode="decimal" bật bàn phím số CÓ dấu thập phân trên
                    // điện thoại. Dùng type="number" trần sẽ ra bàn phím thiếu
                    // dấu phẩy trên một số máy Android.
                    inputMode="decimal"
                    type="text"
                    className={`${styles.input} ${coLoi ? styles.inputLoi : ""}`}
                    placeholder="0.00"
                    value={v}
                    onChange={(e) => doiDiem(i, e.target.value)}
                    aria-invalid={coLoi}
                    aria-describedby={coLoi ? `${id}-loi` : undefined}
                  />
                  {/* Lỗi nằm NGAY DƯỚI ô sai. Dồn lỗi lên đầu form buộc người
                      dùng tự dò xem ô nào sai — với 3 ô còn đỡ, form dài thì
                      thành ác mộng. */}
                  {coLoi && (
                    <p id={`${id}-loi`} className={styles.loi} role="alert">
                      Từ 0 đến 10
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </fieldset>

        <fieldset className={styles.fieldset}>
          <legend className={styles.legend}>Ưu tiên khu vực</legend>
          <p className={styles.hint}>
            Xác định theo <strong>nơi học THPT</strong>, không theo hộ khẩu.
          </p>

          <label htmlFor="khu-vuc" className="sr-only">
            Khu vực ưu tiên
          </label>
          <select
            id="khu-vuc"
            className={styles.select}
            value={maKhuVuc}
            onChange={(e) => setMaKhuVuc(e.target.value)}
          >
            {KHU_VUC.map((k) => (
              <option key={k.ma} value={k.ma}>
                {k.ten} {k.diem > 0 ? `(+${k.diem})` : "(không cộng điểm)"}
              </option>
            ))}
          </select>
          <p className={styles.moTa}>{khuVuc.mo_ta}</p>
        </fieldset>

        <fieldset className={styles.fieldset}>
          <legend className={styles.legend}>Ưu tiên đối tượng</legend>

          <label htmlFor="doi-tuong" className="sr-only">
            Nhóm đối tượng ưu tiên
          </label>
          <select
            id="doi-tuong"
            className={styles.select}
            value={maDoiTuong}
            onChange={(e) => setMaDoiTuong(e.target.value)}
          >
            {DOI_TUONG.map((d) => (
              <option key={d.ma} value={d.ma}>
                {d.ten} {d.diem > 0 ? `(+${d.diem})` : ""}
              </option>
            ))}
          </select>
        </fieldset>
      </form>

      {/* ========================================================== KẾT QUẢ */}
      <div className={styles.ketQua} aria-live="polite">
        <p className={styles.kqLabel}>Điểm xét tuyển</p>

        {/* Trạng thái rỗng có thiết kế riêng, không phải "0.00" nhạt màu —
            0 điểm là một giá trị CÓ NGHĨA, hiển thị nó khi người dùng chưa nhập
            gì sẽ gây hiểu nhầm. */}
        {daNhapDu ? (
          <p className={styles.kqSo}>{kq.diemXetTuyen.toFixed(2)}</p>
        ) : (
          <p className={styles.kqTrong}>—</p>
        )}

        <div className={styles.meterWrap}>
          <div className="meter">
            <div
              className="meterFill"
              // Dùng scaleX thay vì width: chỉ chạm tới lớp compositor, không
              // buộc trình duyệt tính lại layout mỗi lần gõ một chữ số.
              style={{ transform: `scaleX(${daNhapDu ? tiLe : 0})` }}
            />
          </div>
          <div className={styles.meterScale} aria-hidden="true">
            <span>0</span>
            <span>15</span>
            <span>30</span>
          </div>
        </div>

        {/* Bảng bóc tách — đây là phần tạo NIỀM TIN. Chỉ hiện một con số cuối
            cùng thì người dùng không kiểm chứng được và không học được gì. */}
        <dl className={styles.boc}>
          <div className={styles.bocRow}>
            <dt>Tổng điểm ba môn</dt>
            <dd>{daNhapDu ? kq.tongMon.toFixed(2) : "—"}</dd>
          </div>

          <div className={styles.bocRow}>
            <dt>Mức ưu tiên theo quy chế</dt>
            <dd>{kq.uuTienDanhNghia > 0 ? `+${kq.uuTienDanhNghia.toFixed(2)}` : "0"}</dd>
          </div>

          {/* Dòng quan trọng nhất của cả công cụ: chỉ ra ĐÚNG chỗ mà các công cụ
              khác tính sai. Chỉ hiện khi thật sự bị giảm, để không làm rối người
              không thuộc diện. */}
          {daNhapDu && kq.biGiam && kq.uuTienDanhNghia > 0 && (
            <div className={`${styles.bocRow} ${styles.bocNhanManh}`}>
              <dt>
                Ưu tiên thực nhận
                <span className="badge badge-amber">đã giảm</span>
              </dt>
              <dd>+{kq.uuTienThucNhan.toFixed(2)}</dd>
            </div>
          )}

          <div className={`${styles.bocRow} ${styles.bocTong}`}>
            <dt>Điểm xét tuyển</dt>
            <dd>{daNhapDu ? kq.diemXetTuyen.toFixed(2) : "—"}</dd>
          </div>
        </dl>

        {daNhapDu && kq.biGiam && kq.uuTienDanhNghia > 0 && (
          <p className={styles.canhBao}>
            Tổng ba môn của bạn từ 22,5 trở lên nên điểm ưu tiên bị giảm theo công
            thức: {kq.uuTienDanhNghia} × (30 − {kq.tongMon}) ÷ 7,5 ={" "}
            {kq.uuTienThucNhan.toFixed(2)}.
          </p>
        )}

        <p className={styles.thamKhao}>
          Kết quả mang tính tham khảo, theo thang 30 chuẩn. Ngành có môn nhân hệ số
          hoặc thang điểm riêng sẽ khác — đối chiếu đề án tuyển sinh của trường.
        </p>
      </div>
    </div>
  );
}
