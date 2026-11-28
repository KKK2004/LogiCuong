# LogiCuong — Thực tập, việc làm & thạc sĩ Logistics

Trang web tự cập nhật 3 nhóm tin ngành logistics và các ngành liên quan (kho vận, xuất nhập khẩu, chứng từ, hải quan, forwarding, mua hàng, chuỗi cung ứng, vận tải):

- **Thực tập**
- **Việc làm không cần kinh nghiệm** (cho sinh viên mới ra trường)
- **Thạc sĩ** trong và ngoài nước, kèm học bổng

- Ai có link cũng vào xem được, không cần đăng nhập.
- Tin được cập nhật theo 2 đường:
  1. **Tự quét mỗi 5 phút** thực tập và việc làm không cần kinh nghiệm từ CareerViet, Joboko (TopCV đang chặn) qua GitHub Actions. Chương trình thạc sĩ được thêm tay hoặc qua form.
  2. **Mọi người gửi tin qua Google Form.** Tin hiện trên trang sau khoảng 5 phút.
- Trang đang mở sẽ tự tải lại dữ liệu mỗi 5 phút.
- Hoàn toàn miễn phí: chạy bằng GitHub Pages, GitHub Actions và Google Sheets.

## Các file

| File | Dùng để |
|---|---|
| `index.html` | Trang web |
| `config.js` | Nơi dán link Google Sheet và Google Form (bước 3) |
| `data/jobs.json` | Danh sách tin (bộ quét tự ghi vào đây) |
| `scraper/scrape.py` | Bộ quét tin |
| `.github/workflows/update.yml` | Lịch chạy bộ quét mỗi 30 phút |

---

## Bước 1 — Đưa lên GitHub (khoảng 10 phút)

1. Tạo tài khoản miễn phí tại https://github.com (nếu chưa có).
2. Bấm **+** (góc trên phải), chọn **New repository**:
   - Repository name: `thuc-tap-logistics`
   - Chọn **Public**
   - Bấm **Create repository**.
3. Trong repository mới, bấm **uploading an existing file** (hoặc **Add file → Upload files**).
4. Giải nén file zip. Mở thư mục `thuc-tap-logistics` rồi **kéo toàn bộ nội dung bên trong** vào trang upload. Phải có cả thư mục `.github`, vì đây là thư mục ẩn:
   - Trên **Mac**, nhấn `Cmd + Shift + .` trong Finder để hiện thư mục ẩn.
   - Trên **Windows**, thư mục này hiện sẵn.
5. Bấm **Commit changes**.

## Bước 2 — Bật trang web và bộ quét tự động

1. Vào **Settings → Pages**:
   - Source: **Deploy from a branch**
   - Branch: **main**, thư mục **/ (root)**
   - Bấm **Save**.

   Khoảng 1–2 phút sau, trang có link dạng `https://<tên-tài-khoản>.github.io/thuc-tap-logistics/`. Đây là link để gửi cho mọi người.
2. Vào **Settings → Actions → General**. Kéo xuống mục **Workflow permissions**, chọn **Read and write permissions**, rồi bấm **Save**.
3. Vào tab **Actions**:
   - Nếu GitHub hỏi, bấm bật workflow.
   - Chọn **Quét tin thực tập**, bấm **Run workflow** để chạy thử ngay.

   Xong lần chạy thử, từ đó bộ quét tự chạy mỗi 30 phút.

## Bước 3 — Cho mọi người gửi tin (Google Form + Google Sheet)

1. Vào https://forms.google.com và tạo form mới, ví dụ tên "Gửi tin thực tập logistics". Tạo các câu hỏi với **tiêu đề đúng như sau**:

   | Tiêu đề câu hỏi | Kiểu câu hỏi |
   |---|---|
   | Loại tin | Trắc nghiệm: Thực tập / Việc làm không cần kinh nghiệm / Thạc sĩ |
   | Vị trí | Trả lời ngắn (bắt buộc; với thạc sĩ ghi tên chương trình) |
   | Công ty | Trả lời ngắn (với thạc sĩ ghi tên trường) |
   | Khu vực | Trả lời ngắn |
   | Lương/trợ cấp | Trả lời ngắn |
   | Hạn nộp | Ngày |
   | Link tin | Trả lời ngắn |
   | Ghi chú | Đoạn |

2. Vào tab **Câu trả lời**, bấm **Liên kết với Trang tính** để tạo Google Sheet.
3. Trong Google Sheet:
   - Vào **Tệp → Cài đặt**, chọn Ngôn ngữ/khu vực là **Việt Nam** để ngày tháng hiểu đúng.
   - Vào **Tệp → Chia sẻ → Xuất bản lên web**:
     - Chọn trang tính **Câu trả lời biểu mẫu 1** và định dạng **Giá trị được phân tách bằng dấu phẩy (.csv)**.
     - Bấm **Xuất bản**, rồi sao chép link.
4. Trong Google Form, bấm **Gửi**, chọn biểu tượng 🔗 rồi sao chép link form.
5. Trên GitHub, mở file `config.js` và bấm biểu tượng ✏️ để sửa:
   - Dán link CSV vào `SHEET_CSV_URL: ""`.
   - Dán link form vào `FORM_URL: ""`.
   - Bấm **Commit changes**.

Từ giờ ai gửi form thì tin sẽ hiện trên trang sau khoảng 5 phút. Muốn **gỡ tin rác**, bạn chỉ cần xoá dòng đó trong Google Sheet.

---

## Câu hỏi thường gặp

**Bộ quét lấy tin như thế nào?**
Bộ quét đọc các trang danh sách thực tập công khai của TopCV, CareerViet và Joboko. Nó chỉ lấy tin có chữ "thực tập/intern/TTS" và từ khoá ngành logistics. Tin mới có nhãn **Mới** trên trang. Bộ quét cũng tự gỡ tin:
- hết hạn quá 7 ngày;
- không còn xuất hiện trên nguồn sau 21 ngày;
- không có hạn nộp và đã đăng quá 45 ngày.

Các mốc này chỉnh được ở đầu file `scraper/scrape.py`.

**Sao không tự quét LinkedIn và Facebook?**
Hai trang này yêu cầu đăng nhập và không cho thu thập tự động. Tin từ LinkedIn hay nhóm Facebook, mọi người gửi qua Google Form.

**Một nguồn báo LỖI trong tab Actions?**
Có thể trang đó đổi giao diện hoặc tạm chặn truy cập. Các nguồn khác vẫn chạy bình thường. Xem chi tiết trong lần chạy gần nhất ở tab **Actions**.

**Thêm nguồn khác?**
Thêm một dòng vào danh sách `SOURCES` trong `scraper/scrape.py`, gồm: tên, link trang danh sách, và mẫu link của tin chi tiết.

**Lưu ý khi dùng**
Hãy tôn trọng điều khoản của từng trang nguồn và giữ tần suất quét vừa phải (mặc định 30 phút). Luôn mở tin gốc để kiểm tra trước khi ứng tuyển.
