# Dùng thử RetailOps AI

Bạn có thể xem toàn bộ kịch bản chính mà không cần đăng nhập Google, Lark hay GitHub nếu đã tải tệp HTML hoặc video. Các số liệu chỉ dùng để minh họa hoạt động của một cửa hàng giả lập.

## Xem trong ba phút

1. Mở tệp **RetailOps-AI.html** bằng trình duyệt. Nếu dùng bản mã nguồn, làm theo [hướng dẫn cài đặt](../README.md#run-locally) để tạo tệp `frontend/dist/index.html`.
2. Hàng **BAG-BLK** được chọn sẵn. Xem lý do hệ thống đề xuất 12 túi dù còn 11 túi có thể bán. Nhấn **SOP-INV-01** để đọc quy tắc đóng lô. Chọn **Kiểm tra** để thấy hai SKU chưa đủ căn cứ.
3. Trong **Hỏi đáp**, chọn lần lượt bốn câu có sẵn. Ba câu đầu có dữ liệu. Câu về nghỉ phép nằm ngoài tài liệu. Nhấn **Xem nhật ký** để kiểm tra công cụ, đối số, thời gian và token.
4. Bấm **Mở bảng đề xuất** trong câu nguy cơ. **Xuất CSV** chỉ xuất những hàng đang hiển thị sau khi lọc. **Giám sát** thống kê hiệu năng của bốn lượt đã ghi.

Tệp HTML dùng lại phản hồi từ Gemini thật. Việc nhấn vào câu mẫu trong tệp này không phát sinh lượt gọi mới. [Video chính có chú thích tiếng Việt](demo.mp4) dài 2 phút 42 giây. [Video Lark MOCK](approval.mp4) dài 51 giây, minh họa hai quyết định khác nhau. Cả hai video không có âm thanh.

## Thử phê duyệt tại máy

Sau khi khởi động Docker theo README, vào http://127.0.0.1:8410. Dùng bộ chọn công cụ mặc định `mock` để chạy thử miễn phí. Phần này dùng PostgreSQL và Qdrant cục bộ.

1. Nhấn **Bản ghi demo** ở góc trái dưới. Nhập giá trị `MANAGER_TOKEN` do `scripts/init_env.py` tạo trong tệp `.env` của máy đang chạy dịch vụ. Không dùng khóa Gemini hoặc Lark.
2. Vào **Hỏi đáp**, nhấn lại câu **Nguy cơ hết hàng** để máy chủ chạy truy vấn mới. Chọn **Mở bảng đề xuất**, **Tạo bản nháp**, sau đó chọn **Trình duyệt** ở cuối bản nháp.
3. Đổi phiên sang mã `APPROVER_TOKEN`. Mở **Duyệt báo cáo** và kiểm tra số lượng, căn cứ, thời hạn và nhóm nhận **MOCK · Cung ứng HN01**.
4. Chọn **Từ chối** để kết thúc. Muốn thử nhánh còn lại, tạo lại một báo cáo mới từ lượt hỏi mới. Chọn **Phê duyệt** rồi **Gửi mô phỏng**. Mã bắt đầu bằng `mock_` chỉ là biên nhận cục bộ.
5. Tải lại trang để xóa mã phiên trên trình duyệt. Dừng ứng dụng bằng `docker compose down` tại thư mục dự án.

Quy trình này không gửi Lark thật và không đặt mua hàng. Dữ liệu sổ duyệt nằm trong volume SQLite của môi trường cục bộ.

## Trước khi gửi hồ sơ

Kho GitHub đang riêng tư. Người ngoài chưa thể mở liên kết repo nếu chưa được cấp quyền. Bạn có thể gửi trực tiếp tệp video hoặc HTML sau khi xem lại, hoặc chọn cách cấp quyền cho nhà tuyển dụng. Chỉ thêm đường dẫn vào CV sau khi đã thử mở bằng cửa sổ riêng tư. Tránh đưa tệp `.env`, thông tin đăng nhập, mã ứng dụng hoặc dữ liệu thực của doanh nghiệp vào hồ sơ.

Xem [bài tập phỏng vấn](interview-vi.md) và [bằng chứng kỹ thuật](evidence.md) để phân biệt phần chạy thật, phần mô phỏng và phần chưa xác minh.
