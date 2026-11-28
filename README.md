# LogiCuong 3.1 — Automated Job Intelligence

Giữ nguyên 109 bản ghi và chức năng phiên bản 2.0. Không cần Meta API, token Facebook, AI trả phí hay hồ sơ doanh nghiệp.

## Chạy thử trên Windows
1. Giải nén ZIP. Mở thư mục chứa index.html trong File Explorer.
2. Gõ `cmd` vào thanh địa chỉ, Enter.
3. Chạy `py -m http.server 8000` (cần Python). Mở http://localhost:8000.
4. Chọn Nhập tin, dán link và văn bản được phép sử dụng, bấm Tự điền thông tin, kiểm tra và sửa từng trường, chọn loại tin, lưu. Tin riêng chỉ nằm trong trình duyệt, không đăng công khai. Xuất JSON riêng để giữ bản sao; chưa có chức năng nhập lại JSON tin riêng.

## GitHub và cập nhật tự động
- Sao lưu repository và hồ sơ ứng tuyển trước khi cập nhật. Giải nén và thay các file tương ứng ở root repository, giữ cả `.github/workflows/update.yml` (dùng Git hoặc GitHub Desktop nếu giao diện upload không nhận thư mục ẩn).
- Trong Settings > Actions > General, kiểm tra quyền workflow ghi repository. Vào Actions > Quét tin thực tập > Run workflow. Workflow cập nhật jobs.json và status.json mỗi 30 phút, có thể trễ; nếu không có nguồn phù hợp, giữ nguyên jobs.json.
- GitHub Pages: Settings > Pages > Deploy from a branch > main / root. Netlify: kết nối repository, publish directory `.`; không cần build command. Deploy bằng kéo thả không tự nhận thay đổi GitHub.

## Bật nguồn hợp lệ
Mặc định tắt bộ quét HTML cũ (TopCV, CareerViet, Joboko) vì chưa xác nhận quyền thu thập và khả năng chạy hiện tại. Chỉ đặt `legacy_enabled: true` trong `scraper/sources.json` sau khi kiểm tra điều khoản và quyền sử dụng từng nguồn; nếu chỉ được phép một số nguồn thì chỉnh danh sách SOURCES trong scrape.py trước. Không vượt CAPTCHA, đăng nhập hoặc giới hạn truy cập.

Mở scraper/sources.json. Thêm nguồn được phép vào mảng `feeds`; ví dụ trong `examples_disabled` chỉ là mẫu cấu hình, không phải nguồn đang chạy. RSS cần URL HTTPS thực tế; Greenhouse/Lever cần board token chính xác của doanh nghiệp và quyền sử dụng dữ liệu. Các feed lọc theo tiêu đề Logistics và dấu hiệu thực tập hoặc việc làm đầu vào; không suy diễn mức lương hay hạn nộp. Nguồn ngoài Việt Nam có thể xuất hiện nếu cấu hình board ngoài Việt Nam. Kiểm tra trang trạng thái cập nhật sau mỗi lần chạy.

## Giới hạn
- Nhập Facebook bán tự động theo mẫu từ khóa, không dùng AI/OCR, không quét Group/Fanpage, không chỉ dán link để đọc nội dung.
- Chưa có nguồn API/RSS thực tế được xác nhận hoặc bật mặc định. Không có cam kết thu được tin mới trước khi cấu hình và thử nguồn.
- Không xóa tin khi nguồn lỗi hoặc biến mất; hạn đã biết vẫn được lọc theo giao diện cũ. Tin không có hạn cần kiểm tra tại nguồn.
- Google Form/Sheet tùy chọn: xem README-original.md; không công khai dữ liệu cá nhân. Hồ sơ ứng tuyển và tin riêng không đồng bộ thiết bị.
- Không đưa token Facebook lên GitHub; thu hồi token đã hiển thị trong ảnh.

## Facebook qua Google Alerts (3.1)
Trong GitHub: Settings > Secrets and variables > Actions > New repository secret. Name: GOOGLE_ALERTS_FEEDS. Value: JSON object dạng {"Logistics Intern":"https://www.google.com/alerts/feeds/123/456"} (thay bằng nguồn thật). Không commit Secret hoặc URL RSS. Actions > Quét tin thực tập > Run workflow. Nguồn Facebook chỉ nhận link bài đăng trực tiếp và tin có dấu hiệu Logistics + thực tập/đầu vào; không tự truy cập Facebook. Mỗi tin được ghi chú chưa xác minh; mức lương, địa điểm, công ty và hạn nộp không tự suy đoán. Nguồn rỗng không phải lỗi. Không bảo đảm tìm được bài mới; Google chỉ lập chỉ mục một phần Facebook.
