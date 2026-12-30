# Dùng thử RetailOps AI

[Mở demo trên trình duyệt](https://lacdayne.github.io/retailops-ai/) hoặc [xem video 4 phút 30 giây](https://lacdayne.github.io/retailops-ai/portfolio.mp4). Bạn không cần đăng nhập Google, Lark hay GitHub. Các số liệu chỉ dùng để minh họa hoạt động của một cửa hàng giả lập.

## Bản 0.3.0

[Video tổng hợp 4 phút 30 giây](portfolio.mp4) có phụ đề tiếng Việt. Mở **Báo cáo tuần** để so sánh hai tuần và bấm **Số bán** để xếp hạng theo số lượng. Chọn BAG-BLK để xem phép tính 2.790.000 − 95.000 = 2.695.000 đồng. Nút **Thuần** đưa bảng về thứ tự doanh thu thuần. [Ảnh minh họa](finance.png)

Bản HTML dùng dữ liệu giả lập đã lưu. Trên API, quản lý và phân tích xem được số liệu tuần. Vai trò hỗ trợ chỉ tra cứu chính sách. Khi thử “Quy định theo lô ngày 31/5/2026?”, kết quả đúng là 6 sản phẩm. Từ 1/6/2026, số lượng là 4. Xem [kết quả kiểm tra](release-v3.md) và [gợi ý đưa lên CV](portfolio-vi.md).

## Hội thoại có bộ nhớ

[Video 1 phút 24 giây](agent.mp4) minh họa bộ nhớ, lập kế hoạch, thay đổi quyết định và tự sửa lỗi. Trong **Hỏi đáp**, chọn lần lượt bốn câu đầu. Hệ thống nhớ HN01 và BAG-BLK. Với 11 sản phẩm khả dụng, ngưỡng 10 khiến agent dừng sau một lượt đọc. Đổi ngưỡng lên 12, agent lấy thêm số bán và SOP rồi mới đề xuất. Câu cuối so sánh hai màu túi.

Nút **Tự sửa lỗi · MOCK** mở bản ghi thử nghiệm cố ý bỏ một dòng tồn kho. Agent tự tra lại đúng mã thiếu. Bản HTML ngoại tuyến chỉ phát lại kết quả đã kiểm chứng. Muốn tự nhập câu hỏi, kết nối API cục bộ. Bộ nhớ máy chủ chỉ lưu ngữ cảnh nghiệp vụ đã kiểm tra trong tối đa 7 ngày kể từ lần dùng thành công. Chọn **Xóa bộ nhớ** để bắt đầu lại.

## Bảng nhập hàng

1. Mở [bảng nhập hàng](https://lacdayne.github.io/retailops-ai/) hoặc mở tệp HTML đã tải bằng trình duyệt. Nếu dùng bản mã nguồn, làm theo [hướng dẫn cài đặt](../README.md#run-locally) để tạo tệp `frontend/dist/index.html`.
2. Hàng **BAG-BLK** được chọn sẵn. Xem lý do hệ thống đề xuất 12 túi dù còn 11 túi có thể bán. Nhấn **SOP-INV-01** để đọc quy tắc đóng lô. Chọn **Kiểm tra** để thấy hai SKU chưa đủ căn cứ.
3. Trong **Hỏi đáp**, xem thêm bốn câu ở phần **Tra cứu độc lập**. Ba câu đầu có dữ liệu. Câu về nghỉ phép nằm ngoài tài liệu. Nhấn **Xem nhật ký** để kiểm tra công cụ, đối số, thời gian và token.
4. Bấm **Mở bảng đề xuất** trong câu nguy cơ. **Xuất CSV** chỉ xuất những hàng đang hiển thị sau khi lọc. **Giám sát** thống kê hiệu năng của tám lượt Gemini đã ghi.

Tệp HTML dùng lại phản hồi từ Gemini thật. Việc nhấn vào câu mẫu trong tệp này không phát sinh lượt gọi mới. [Video chính có chú thích tiếng Việt](demo.mp4) dài 2 phút 42 giây. [Video Lark MOCK](approval.mp4) dài 51 giây, minh họa hai quyết định khác nhau. Các video không có âm thanh.

## Thử phê duyệt tại máy

Sau khi khởi động Docker theo README, vào http://127.0.0.1:8410. Dùng bộ chọn công cụ mặc định `mock` để chạy thử miễn phí. Phần này dùng PostgreSQL và Qdrant cục bộ.

1. Nhấn **Bản ghi demo** ở góc trái dưới. Nhập giá trị `MANAGER_TOKEN` do `scripts/init_env.py` tạo trong tệp `.env` của máy đang chạy dịch vụ. Không dùng khóa Gemini hoặc Lark.
2. Vào **Hỏi đáp**, nhấn lại câu **Nguy cơ hết hàng** để máy chủ chạy truy vấn mới. Chọn **Mở bảng đề xuất**, **Tạo bản nháp**, sau đó chọn **Trình phê duyệt** ở cuối bản nháp.
3. Đổi phiên sang mã `APPROVER_TOKEN`. Mở **Duyệt báo cáo** và kiểm tra số lượng, căn cứ, thời hạn và nhóm nhận **MOCK · Cung ứng HN01**.
4. Chọn **Từ chối** để kết thúc. Muốn thử nhánh còn lại, tạo lại một báo cáo mới từ lượt hỏi mới. Chọn **Phê duyệt** rồi **Gửi mô phỏng**. Mã bắt đầu bằng `mock_` chỉ là biên nhận cục bộ.
5. Tải lại trang để xóa mã phiên trên trình duyệt. Dừng ứng dụng bằng `docker compose down` tại thư mục dự án.

Trong [lần gửi thử qua API Lark](../evaluations/lark-sandbox.json), bot đã gửi đúng một báo cáo giả lập HN01 vào nhóm riêng có một người và một bot. Lark đã trả về mã tin nhắn. Người nhận đã xác nhận nhận được báo cáo. Ứng dụng không truy vấn trạng thái đã đọc.

Chế độ mặc định không gửi Lark thật và không đặt mua hàng. Bot và quyền gửi dưới tên ứng dụng đã được bật trong công ty thử nghiệm. [Chế độ Lark thật](agent-v2.md#lark-integration) cần cấu hình riêng nhóm được phép nhận, phê duyệt báo cáo và xác nhận nội dung trước khi gửi. Dữ liệu sổ duyệt nằm trong volume SQLite của môi trường cục bộ.

## Trước khi gửi hồ sơ

[Kho mã GitHub](https://github.com/Lacdayne/retailops-ai) và [website demo](https://lacdayne.github.io/retailops-ai/) đã công khai. Bản web dùng dữ liệu mẫu và phát lại các lượt đã ghi. Nút Video mở phần giới thiệu, mục Duyệt báo cáo minh họa quy trình bằng video mô phỏng. Website không có ô nhập mã phiên và không gửi tin Lark. Muốn chạy agent với câu hỏi mới, hãy dùng bản cục bộ theo README. Kiểm tra lại liên kết trong PDF trước khi gửi.

Xem [bài tập phỏng vấn](interview-vi.md) và [bằng chứng kỹ thuật](evidence.md) để phân biệt phần chạy thật, phần mô phỏng và phần chưa xác minh.
