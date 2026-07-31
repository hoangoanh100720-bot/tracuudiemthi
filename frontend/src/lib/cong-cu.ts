/**
 * DANH SÁCH CÔNG CỤ — nguồn sự thật duy nhất.
 *
 * ⚠️ VÌ SAO PHẢI TÁCH RA FILE RIÊNG
 * Trước đây danh sách này nằm trong `app/cong-cu/page.tsx`, còn Footer tự viết
 * lại một danh sách của mình. Hai bản sao lệch nhau ngay: hub biết công cụ nào
 * chưa xong (cờ `san_sang`) và hiển thị thẻ chết, nhưng Footer vẫn trỏ liên kết
 * thật vào — ra 404.
 *
 * Liên kết gãy ở footer đặc biệt tai hại vì footer nằm trên MỌI trang: Googlebot
 * gặp nó ở mọi lượt crawl, và người dùng gặp nó ở bất kỳ đâu trong site.
 *
 * Từ nay: thêm công cụ = thêm một dòng ở đây. Cả hub lẫn footer tự cập nhật.
 */

export interface CongCu {
  slug: string;
  ten: string;
  /** Nhãn ngắn cho footer — tên đầy đủ làm vỡ cột footer ở màn hẹp */
  ten_ngan: string;
  mo_ta: string;
  /**
   * false ⇒ chưa có trang. Hub hiển thị thẻ chết kèm nhãn "Sắp có";
   * Footer bỏ qua hoàn toàn, KHÔNG render liên kết.
   */
  san_sang: boolean;
}

export const CONG_CU: readonly CongCu[] = [
  {
    slug: "tinh-diem-xet-tuyen",
    ten: "Tính điểm xét tuyển",
    ten_ngan: "Tính điểm xét tuyển",
    mo_ta:
      "Nhập điểm ba môn theo tổ hợp, cộng điểm ưu tiên khu vực và đối tượng theo " +
      "đúng công thức giảm tuyến tính của quy chế hiện hành.",
    san_sang: true,
  },
  {
    slug: "tinh-diem-hoc-ba",
    ten: "Tính điểm học bạ",
    ten_ngan: "Tính điểm học bạ",
    mo_ta:
      "Tính điểm trung bình học bạ theo các cách xét phổ biến: 3 học kỳ, 5 học kỳ " +
      "hoặc cả năm lớp 12.",
    san_sang: false,
  },
  {
    slug: "quy-doi-diem",
    ten: "Quy đổi điểm giữa phương thức",
    ten_ngan: "Quy đổi điểm",
    mo_ta:
      "Đổi điểm giữa THPT, học bạ và đánh giá năng lực về cùng một thang theo bảng " +
      "quy đổi từng trường.",
    san_sang: false,
  },
  {
    slug: "dem-nguoc",
    ten: "Đếm ngược kỳ thi",
    ten_ngan: "Đếm ngược kỳ thi",
    mo_ta: "Còn bao nhiêu ngày tới các mốc quan trọng của mùa tuyển sinh.",
    san_sang: false,
  },
] as const;

/** Công cụ đã có trang thật — dùng cho footer và mọi chỗ sinh liên kết tự động. */
export function congCuSanSang(): CongCu[] {
  return CONG_CU.filter((c) => c.san_sang);
}
