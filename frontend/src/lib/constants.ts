/**
 * Hằng số nghiệp vụ phía frontend.
 *
 * ⚠️ Phải khớp với backend/shared/constants.py. Hai file này là bản sao của
 * cùng một sự thật — lệch nhau sẽ khiến giao diện hiển thị tên môn khác với
 * dữ liệu trong database.
 *
 * Chỉ chứa thứ dùng để HIỂN THỊ. Mọi quy tắc nghiệp vụ (thang điểm, quy đổi)
 * đều do backend quyết định và gửi kèm trong response.
 */

/** Mã môn → tên hiển thị. Khớp shared.constants.MON_THI. */
export const TEN_MON: Record<string, string> = {
  toan: "Toán",
  "ngu-van": "Ngữ văn",
  "vat-li": "Vật lí",
  "hoa-hoc": "Hoá học",
  "sinh-hoc": "Sinh học",
  "lich-su": "Lịch sử",
  "dia-li": "Địa lí",
  "gdkt-pl": "Giáo dục kinh tế và pháp luật",
  "tin-hoc": "Tin học",
  "cong-nghe": "Công nghệ",
  "tieng-anh": "Tiếng Anh",
};

/** Trả tên môn; mã lạ thì trả lại chính mã để không hiển thị chuỗi rỗng. */
export function tenMon(ma: string): string {
  return TEN_MON[ma] ?? ma;
}
