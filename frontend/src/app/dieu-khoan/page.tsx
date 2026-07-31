/**
 * ĐIỀU KHOẢN SỬ DỤNG & CHÍNH SÁCH RIÊNG TƯ
 * URL: /dieu-khoan
 * Render: tĩnh
 *
 * Gộp hai nội dung vào một trang có chủ ý: site chưa có tài khoản người dùng nên
 * chính sách riêng tư rất ngắn, tách ra thành trang riêng sẽ tạo hai trang mỏng
 * thay vì một trang đủ dày.
 *
 * BẮT BUỘC vì:
 *   • Google AdSense không duyệt site thiếu chính sách riêng tư
 *   • Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân yêu cầu công khai việc
 *     xử lý dữ liệu — kể cả khi chỉ là cookie đo lường
 *   • E-E-A-T: site tra cứu không có điều khoản trông như site rác
 *
 * ⚠️ Đây là văn bản mẫu để site không thiếu trang. Trước khi chạy thương mại
 * (bật quảng cáo, thu thập dữ liệu), phải nhờ người có chuyên môn pháp lý rà lại.
 */

import type { Metadata } from "next";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { PageHeader } from "@/components/PageHeader";
import { breadcrumbJsonLd } from "@/lib/seo/jsonld";

export const metadata: Metadata = {
  title: "Điều khoản sử dụng và chính sách riêng tư",
  description:
    "Điều kiện sử dụng dữ liệu trên trang, giới hạn trách nhiệm và cách chúng tôi " +
    "xử lý dữ liệu của bạn.",
  alternates: { canonical: "/dieu-khoan" },
};

/** Ngày rà soát gần nhất. Cập nhật thủ công mỗi lần sửa nội dung trang này. */
const CAP_NHAT = "30/07/2026";

export default function TrangDieuKhoan() {
  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Điều khoản sử dụng", path: "/dieu-khoan" },
  ];

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd(duongDan)) }}
      />

      <div className="container">
        <Breadcrumbs items={duongDan} />

        <PageHeader
          eyebrow="Pháp lý"
          title="Điều khoản sử dụng"
          lead="Điều kiện sử dụng dữ liệu trên trang và cách chúng tôi xử lý dữ liệu của bạn."
          aside={<span className="text-sm muted">Cập nhật {CAP_NHAT}</span>}
        />

        <div className="prose" style={{ paddingBottom: "var(--space-20)" }}>
          <h2>1. Tính chất của dữ liệu</h2>
          <p>
            Nội dung trên trang là dữ liệu <strong>tổng hợp từ nguồn công khai</strong>:
            thông báo của các trường đại học, cổng thông tin của Bộ GD&amp;ĐT và các
            Sở GD&amp;ĐT. Chúng tôi không phải cơ quan quản lý giáo dục và không đại
            diện cho bất kỳ trường nào.
          </p>
          <p>
            Dữ liệu mang tính <strong>tham khảo</strong>. Con số có giá trị pháp lý
            là con số trên công bố chính thức của trường và trên hệ thống xét tuyển
            của Bộ GD&amp;ĐT. Trước khi đăng ký nguyện vọng, hãy đối chiếu với nguồn
            gốc — mỗi bản ghi trên trang đều kèm liên kết tới đó.
          </p>

          <h2>2. Giới hạn trách nhiệm</h2>
          <p>
            Chúng tôi nỗ lực bảo đảm dữ liệu chính xác và cập nhật thông qua quy
            trình kiểm chứng thủ công, nhưng không cam kết dữ liệu hoàn toàn không
            có sai sót. Chúng tôi không chịu trách nhiệm cho quyết định chọn trường,
            chọn ngành hay đăng ký nguyện vọng dựa trên thông tin ở đây.
          </p>
          <p>
            Nếu bạn phát hiện số liệu sai, xin <a href="/lien-he">báo cho chúng tôi</a> —
            dữ liệu sai sẽ được sửa hoặc gỡ xuống.
          </p>

          <h2>3. Sử dụng lại nội dung</h2>
          <p>
            Bạn được tự do tra cứu, in ấn và chia sẻ liên kết cho mục đích cá nhân
            và học tập. Việc sao chép hàng loạt dữ liệu bằng công cụ tự động, hoặc
            đăng lại nội dung với quy mô lớn mà không dẫn nguồn, là không được phép.
          </p>

          <h2>4. Dữ liệu cá nhân</h2>
          <p>
            <strong>Chúng tôi không yêu cầu và không lưu trữ điểm thi cá nhân, số
            báo danh hay thông tin định danh của thí sinh.</strong> Trang không có
            chức năng đăng ký tài khoản.
          </p>
          <p>Dữ liệu duy nhất được xử lý khi bạn truy cập:</p>
          <ul>
            <li>
              <strong>Cookie đo lường truy cập</strong> — thống kê tổng hợp về số
              lượt xem và trang được xem, dùng để cải thiện nội dung. Không dùng để
              định danh cá nhân.
            </li>
            <li>
              <strong>Nhật ký máy chủ</strong> — địa chỉ IP và loại trình duyệt, lưu
              tạm thời để phát hiện tấn công và gỡ lỗi kỹ thuật.
            </li>
            <li>
              <strong>Giá trị bạn nhập vào công cụ tính điểm</strong> — xử lý hoàn
              toàn trong trình duyệt của bạn và <em>không</em> được gửi về máy chủ.
            </li>
          </ul>
          <p>
            Bạn có thể chặn cookie trong cài đặt trình duyệt; mọi chức năng tra cứu
            của trang vẫn hoạt động bình thường.
          </p>

          <h2>5. Quảng cáo</h2>
          <p>
            Trang có thể hiển thị quảng cáo từ mạng quảng cáo bên thứ ba. Các mạng
            này có thể dùng cookie riêng theo chính sách của họ. Nội dung có tài trợ
            luôn được ghi nhãn rõ ràng và <strong>không bao giờ</strong> làm thay đổi
            số liệu điểm chuẩn hiển thị.
          </p>

          <h2>6. Thay đổi điều khoản</h2>
          <p>
            Điều khoản có thể được cập nhật. Ngày rà soát gần nhất luôn hiển thị ở
            đầu trang này.
          </p>
        </div>
      </div>
    </>
  );
}
