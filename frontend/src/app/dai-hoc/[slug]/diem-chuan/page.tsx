/**
 * ĐIỂM CHUẨN THEO TRƯỜNG
 * URL: /dai-hoc/[slug]/diem-chuan
 * Render: ISR, revalidate 1 giờ
 *
 * VÌ SAO 1 GIỜ: mùa cao điểm (10–20/08) các trường công bố điểm chuẩn rải rác
 * trong ngày. Một giờ là mức cân bằng giữa độ tươi của dữ liệu và tải hệ thống —
 * và khi admin duyệt dữ liệu mới, Django gọi revalidate theo tag nên không phải
 * chờ hết chu kỳ.
 *
 * VÌ SAO KHÔNG DÙNG SSR: đây là trang có traffic cao nhất hệ thống. Render lại
 * ở mỗi request sẽ làm sập backend trong ngày công bố điểm.
 *
 * Đây cũng là trang quan trọng nhất về SEO — xem các chú thích `// SEO:` bên dưới.
 */

import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Breadcrumbs } from "@/components/Breadcrumbs";
import { ScoreTable } from "@/components/ScoreTable";
import { ApiError, layDiemChuanTruong, layRouteParams } from "@/lib/api";
import { benchmarkDatasetJsonLd, breadcrumbJsonLd, faqJsonLd } from "@/lib/seo/jsonld";
import { getRoute } from "@/lib/seo/routes.manifest";

import styles from "./page.module.css";

const route = getRoute("truong-dc");
export const revalidate = 3600;

interface Props {
  params: Promise<{ slug: string }>;
}

/**
 * Pre-render sẵn 100 trường có traffic cao nhất.
 *
 * Không pre-render cả 450 trường vì thời gian build sẽ kéo dài vô ích — phần
 * còn lại sinh on-demand ở request đầu tiên rồi được cache lại, người dùng thứ
 * hai trở đi đã có bản tĩnh.
 */
export async function generateStaticParams() {
  try {
    const kq = await layRouteParams(route.id, 100);
    return kq.items.map((i) => ({ slug: i.params.slug }));
  } catch {
    // Build không được phép hỏng chỉ vì API chưa sẵn sàng. Trả mảng rỗng thì
    // mọi trang sinh on-demand — chậm hơn nhưng vẫn chạy đúng.
    console.warn("[build] Không lấy được route params, bỏ qua pre-render");
    return [];
  }
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;

  try {
    const data = await layDiemChuanTruong(slug);
    const ten = data.truong.ten_ngan || data.truong.ten;
    const namMoiNhat = data.cac_nam[0];

    // SEO: title có NĂM ĐỘNG. Truy vấn tuyển sinh luôn kèm năm ("điểm chuẩn
    // bách khoa 2026") — thiếu năm là mất phần lớn lượng tìm kiếm.
    // Giữ dưới 60 ký tự để không bị cắt trên trang kết quả.
    const title = `Điểm chuẩn ${ten} ${namMoiNhat ?? ""}`.trim();

    // SEO: description sinh từ DỮ LIỆU THẬT, không phải mẫu rỗng. Nêu số ngành
    // và khoảng điểm để người tìm kiếm biết ngay trang có thứ họ cần.
    const diemThapNhat = Math.min(...data.diem_chuan.map((d) => d.diem));
    const diemCaoNhat = Math.max(...data.diem_chuan.map((d) => d.diem));
    const soNganh = new Set(data.diem_chuan.map((d) => d.nganh.slug)).size;

    const description =
      data.so_dong > 0
        ? `Điểm chuẩn ${ten} năm ${namMoiNhat}: ${soNganh} ngành, ` +
          `từ ${diemThapNhat} đến ${diemCaoNhat} điểm. ` +
          `Dữ liệu các năm trước và nguồn công bố chính thức.`
        : `Điểm chuẩn ${ten} qua các năm. Dữ liệu đang được cập nhật.`;

    return {
      title,
      description,
      alternates: { canonical: `/dai-hoc/${slug}/diem-chuan` },
      // SEO: ⭐ CHỐNG NỘI DUNG MỎNG
      // Trang chưa đủ dữ liệu thì KHÔNG cho index. Publish hàng trăm nghìn
      // trang rỗng là cách nhanh nhất khiến Google đánh giá cả site là kém
      // chất lượng — và khi đã bị đánh giá vậy thì rất khó gỡ.
      robots:
        data.so_dong >= route.minRows
          ? { index: true, follow: true }
          : { index: false, follow: true },
      openGraph: { title, description, type: "article" },
    };
  } catch {
    return { title: "Không tìm thấy trường", robots: { index: false, follow: false } };
  }
}

export default async function TrangDiemChuan({ params }: Props) {
  const { slug } = await params;

  let data;
  try {
    data = await layDiemChuanTruong(slug);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) notFound();
    throw err;
  }

  const { truong, diem_chuan, cac_nam, cap_nhat_luc, so_dong } = data;
  const ten = truong.ten_ngan || truong.ten;
  const namMoiNhat = cac_nam[0];

  const duongDan = [
    { name: "Trang chủ", path: "/" },
    { name: "Trường đại học", path: "/dai-hoc" },
    { name: truong.ten, path: `/dai-hoc/${slug}` },
    { name: "Điểm chuẩn", path: `/dai-hoc/${slug}/diem-chuan` },
  ];

  // SEO: FAQ sinh TỰ ĐỘNG từ dữ liệu thật. Câu trả lời phải trùng với nội dung
  // hiển thị trên trang — đánh dấu FAQ cho nội dung không hiện là vi phạm chính
  // sách của Google.
  const cauHoi =
    so_dong > 0
      ? [
          {
            hoi: `Điểm chuẩn ${ten} năm ${namMoiNhat} là bao nhiêu?`,
            dap:
              `Năm ${namMoiNhat}, điểm chuẩn ${ten} dao động từ ` +
              `${Math.min(...diem_chuan.filter((d) => d.nam === namMoiNhat).map((d) => d.diem))} ` +
              `đến ` +
              `${Math.max(...diem_chuan.filter((d) => d.nam === namMoiNhat).map((d) => d.diem))} ` +
              `điểm tuỳ ngành và phương thức xét tuyển.`,
          },
          {
            hoi: `${ten} có bao nhiêu ngành đào tạo?`,
            dap: `${ten} tuyển sinh ${new Set(diem_chuan.map((d) => d.nganh.slug)).size} ngành trong năm ${namMoiNhat}.`,
          },
        ]
      : [];

  return (
    <>
      {/* SEO: BreadcrumbList — Google thay URL thô bằng chuỗi phân cấp dễ đọc
          trong kết quả tìm kiếm, và hiểu được cấu trúc site 500k trang. */}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbJsonLd(duongDan)) }}
      />

      {/* SEO: Dataset — điểm chuẩn đúng nghĩa LÀ một tập dữ liệu, và Google có
          kênh riêng cho dữ liệu (Dataset Search). Không đối thủ nào đánh dấu
          bảng điểm của họ như vậy. */}
      {so_dong > 0 && (
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{
            __html: JSON.stringify(
              benchmarkDatasetJsonLd({
                tenTruong: truong.ten,
                slug,
                namBatDau: cac_nam[cac_nam.length - 1],
                namKetThuc: cac_nam[0],
                capNhatLuc: cap_nhat_luc,
                soBanGhi: so_dong,
              })
            ),
          }}
        />
      )}

      {cauHoi.length > 0 && (
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(faqJsonLd(cauHoi)) }}
        />
      )}

      <div className="container">
        <Breadcrumbs items={duongDan} />

        <header className={styles.header}>
          <div className={styles.headerMain}>
            <h1 className={styles.title}>
              Điểm chuẩn {ten}
              {namMoiNhat && <span className={styles.year}> {namMoiNhat}</span>}
            </h1>

            <div className={styles.meta}>
              <Link href={`/truong-dai-hoc-o-${truong.tinh.slug}`} className={styles.metaLink}>
                {truong.tinh.ten}
              </Link>
              <span className={styles.dot} aria-hidden="true">·</span>
              <span>{truong.cong_lap ? "Công lập" : "Tư thục"}</span>
              <span className={styles.dot} aria-hidden="true">·</span>
              <span>Mã trường {truong.ma}</span>
            </div>
          </div>

          {/* E-E-A-T: ngày cập nhật hiển thị rõ ràng. Với dữ liệu tra cứu, đây
              là tín hiệu tin cậy quan trọng — cả với người dùng lẫn Google. */}
          {so_dong > 0 && (
            <div className={styles.updated}>
              <span className="badge badge-success">Đã xác minh</span>
              <time dateTime={cap_nhat_luc} className={styles.updatedTime}>
                Cập nhật {new Date(cap_nhat_luc).toLocaleDateString("vi-VN")}
              </time>
            </div>
          )}
        </header>

        {so_dong === 0 ? (
          <div className="empty">
            <p>
              <strong>Chưa có dữ liệu điểm chuẩn cho {ten}.</strong>
            </p>
            <p className="text-sm" style={{ marginTop: "var(--space-2)" }}>
              Dữ liệu sẽ được cập nhật ngay khi trường công bố chính thức.
            </p>
          </div>
        ) : (
          <ScoreTable diemChuan={diem_chuan} cacNam={cac_nam} tenTruong={ten} />
        )}

        {/* Liên kết nội bộ theo ngữ cảnh.
            Ở quy mô 500k trang, đây là yếu tố quyết định thắng thua: đảm bảo
            mọi trang cách trang chủ tối đa 3 cú nhấp và crawl budget được phân
            bổ hợp lý. Xem tracuudiemthi_kientruc.md mục 9.5. */}
        <nav className={styles.related} aria-labelledby="lien-quan">
          <h2 id="lien-quan" className={styles.relatedTitle}>
            Xem thêm
          </h2>
          <div className={styles.relatedGrid}>
            <Link href={`/dai-hoc/${slug}`} className={`card card-link ${styles.relatedCard}`}>
              <span className={styles.relatedLabel}>Hồ sơ trường</span>
              <span className={styles.relatedDesc}>
                Giới thiệu, ngành đào tạo và thông tin tuyển sinh {ten}
              </span>
            </Link>
            <Link
              href={`/dai-hoc/${slug}/hoc-phi`}
              className={`card card-link ${styles.relatedCard}`}
            >
              <span className={styles.relatedLabel}>Học phí</span>
              <span className={styles.relatedDesc}>
                Mức học phí theo ngành và hệ đào tạo
              </span>
            </Link>
            <Link
              href={`/truong-dai-hoc-o-${truong.tinh.slug}`}
              className={`card card-link ${styles.relatedCard}`}
            >
              <span className={styles.relatedLabel}>Trường tại {truong.tinh.ten}</span>
              <span className={styles.relatedDesc}>
                Các trường đại học khác cùng khu vực
              </span>
            </Link>
          </div>
        </nav>

        {/* Các năm trước — vừa hữu ích cho người dùng, vừa tạo liên kết nội bộ
            tới nhóm route "truong-dc-nam". */}
        {cac_nam.length > 1 && (
          <nav className={styles.years} aria-label="Điểm chuẩn các năm trước">
            <span className={styles.yearsLabel}>Điểm chuẩn năm khác:</span>
            {cac_nam.slice(1).map((n) => (
              <Link key={n} href={`/dai-hoc/${slug}/diem-chuan/${n}`} className={styles.yearLink}>
                {n}
              </Link>
            ))}
          </nav>
        )}
      </div>
    </>
  );
}
