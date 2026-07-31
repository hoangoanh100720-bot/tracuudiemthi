/**
 * QUY TẮC CỘNG ĐIỂM ƯU TIÊN — thi tốt nghiệp THPT, thang 30.
 *
 * ⚠️ ĐÂY LÀ NGHIỆP VỤ, KHÔNG PHẢI TIỆN ÍCH GIAO DIỆN
 * Tách khỏi component để: (a) kiểm thử được bằng unit test không cần dựng DOM,
 * (b) khi Bộ đổi quy chế thì sửa đúng một chỗ.
 *
 * NGUỒN: Quy chế tuyển sinh đại học hiện hành của Bộ GD&ĐT.
 *
 * ⚠️ ĐIỂM DỄ LÀM SAI NHẤT — CÔNG THỨC GIẢM TUYẾN TÍNH
 * Từ mùa tuyển sinh 2023, điểm ưu tiên KHÔNG còn được cộng thẳng. Thí sinh có
 * tổng điểm ba môn từ 22,5 trở lên chỉ được cộng một phần, giảm dần tới 0 khi
 * đạt 30 điểm:
 *
 *     điểm ưu tiên thực nhận = mức ưu tiên × (30 − tổng điểm ba môn) / 7,5
 *
 * Mục đích của quy định: tránh việc thí sinh điểm rất cao vẫn được cộng đủ và
 * vượt lên trên thí sinh 30/30. Gần như mọi công cụ tính điểm trên mạng vẫn cộng
 * thẳng theo lối cũ, nên cho ra kết quả CAO HƠN THỰC TẾ — với thí sinh đang cân
 * nhắc nguyện vọng, sai số này đủ để chọn sai trường.
 */

/** Ngưỡng bắt đầu giảm điểm ưu tiên. */
const NGUONG_GIAM = 22.5;

/** Thang điểm tối đa của ba môn thi THPT. */
export const THANG_DIEM = 30;

/** Mẫu số của công thức giảm tuyến tính: 30 − 22,5. */
const KHOANG_GIAM = THANG_DIEM - NGUONG_GIAM;

export interface KhuVuc {
  ma: string;
  ten: string;
  diem: number;
  mo_ta: string;
}

/** Khu vực ưu tiên. Xác định theo nơi học THPT, KHÔNG theo hộ khẩu. */
export const KHU_VUC: readonly KhuVuc[] = [
  {
    ma: "KV3",
    ten: "Khu vực 3",
    diem: 0,
    mo_ta: "Quận nội thành của thành phố trực thuộc trung ương. Không được cộng điểm.",
  },
  {
    ma: "KV2",
    ten: "Khu vực 2",
    diem: 0.25,
    mo_ta: "Thành phố, thị xã trực thuộc tỉnh; các huyện ngoại thành thành phố lớn.",
  },
  {
    ma: "KV2-NT",
    ten: "Khu vực 2 — nông thôn",
    diem: 0.5,
    mo_ta: "Các địa phương không thuộc KV1, KV2, KV3.",
  },
  {
    ma: "KV1",
    ten: "Khu vực 1",
    diem: 0.75,
    mo_ta: "Xã, thôn đặc biệt khó khăn; miền núi, vùng dân tộc thiểu số, biên giới, hải đảo.",
  },
] as const;

export interface DoiTuong {
  ma: string;
  ten: string;
  diem: number;
}

/**
 * Nhóm đối tượng ưu tiên.
 *
 * Cố tình KHÔNG liệt kê đủ 7 đối tượng chi tiết: chúng chỉ chia làm hai mức
 * cộng điểm (2,0 và 1,0), và việc bắt học sinh tự chọn đúng "đối tượng 03" hay
 * "đối tượng 04" là nguồn nhập sai lớn nhất. Ta hỏi theo MỨC, kèm mô tả nhóm.
 */
export const DOI_TUONG: readonly DoiTuong[] = [
  { ma: "0", ten: "Không thuộc đối tượng ưu tiên", diem: 0 },
  { ma: "UT2", ten: "Nhóm ưu tiên 2 — đối tượng 05, 06, 07", diem: 1 },
  { ma: "UT1", ten: "Nhóm ưu tiên 1 — đối tượng 01, 02, 03, 04", diem: 2 },
] as const;

export interface KetQuaTinhDiem {
  /** Tổng điểm ba môn, chưa cộng ưu tiên */
  tongMon: number;
  /** Mức ưu tiên theo quy chế, TRƯỚC khi áp dụng giảm tuyến tính */
  uuTienDanhNghia: number;
  /** Điểm ưu tiên THỰC NHẬN sau giảm tuyến tính */
  uuTienThucNhan: number;
  /** Điểm xét tuyển cuối cùng */
  diemXetTuyen: number;
  /** true ⇒ đã bị giảm điểm ưu tiên (tổng môn ≥ 22,5) */
  biGiam: boolean;
}

/**
 * Tính điểm xét tuyển.
 *
 * @param diemMon Mảng điểm từng môn, thang 10. Số lượng môn tuỳ tổ hợp (thường 3).
 * @param diemKhuVuc Mức ưu tiên khu vực (0 · 0,25 · 0,5 · 0,75)
 * @param diemDoiTuong Mức ưu tiên đối tượng (0 · 1 · 2)
 */
export function tinhDiemXetTuyen(
  diemMon: number[],
  diemKhuVuc: number,
  diemDoiTuong: number
): KetQuaTinhDiem {
  // Làm tròn 2 chữ số ở từng bước: cộng dồn số thực nhị phân sẽ cho ra những
  // giá trị kiểu 23.799999999999997 và hiển thị lệch so với cách trường tính.
  const tongMon = lamTron(diemMon.reduce((a, b) => a + b, 0));

  const uuTienDanhNghia = lamTron(diemKhuVuc + diemDoiTuong);

  const biGiam = tongMon >= NGUONG_GIAM;

  // Công thức giảm tuyến tính. Math.max(0, …) là hàng rào: nếu về sau ai đó
  // truyền vào tổng điểm > 30 (lỗi nhập liệu, hoặc tổ hợp có môn nhân hệ số),
  // hệ số sẽ âm và điểm ưu tiên biến thành điểm TRỪ — sai thầm lặng, không báo lỗi.
  const uuTienThucNhan = biGiam
    ? lamTron(uuTienDanhNghia * Math.max(0, (THANG_DIEM - tongMon) / KHOANG_GIAM))
    : uuTienDanhNghia;

  return {
    tongMon,
    uuTienDanhNghia,
    uuTienThucNhan,
    diemXetTuyen: lamTron(tongMon + uuTienThucNhan),
    biGiam,
  };
}

/** Làm tròn 2 chữ số thập phân — đúng cách các trường công bố điểm chuẩn. */
function lamTron(n: number): number {
  return Math.round(n * 100) / 100;
}
