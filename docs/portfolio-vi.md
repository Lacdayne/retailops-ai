# RetailOps AI · Hướng dẫn phỏng vấn và chuẩn bị hồ sơ

## Chọn bằng chứng theo người xem

| Người xem | Nên mở | Điều cần làm rõ |
| --- | --- | --- |
| Nhà tuyển dụng | [Video 4 phút 30 giây](portfolio.mp4) | Dữ liệu giả lập, người duyệt quyết định gửi, hệ thống không đặt hàng |
| Quản lý cửa hàng | [Bảng nhập hàng](demo.png) và [báo cáo tuần](finance.png) | 52 sản phẩm cần nhập, hai mã chưa đủ căn cứ, thay đổi doanh thu giữa hai tuần |
| Kỹ sư AI | [Bốn lượt Gemini](../evaluations/loop-gemini.json) và [kịch bản sửa lỗi](../evaluations/recovery.json) | Phân biệt lời gọi thật với tình huống chủ động mô phỏng mất dữ liệu |
| Kỹ sư dữ liệu | [Truy vấn theo tuần](../db/weekly.sql) và [kiểm tra 14 tuần](../evaluations/finance-scale.json) | Tách khoản hoàn theo ngày hoàn và đối chiếu bằng phép tính độc lập |
| Người kiểm tra BigQuery | [Kết quả 8 mã](../evaluations/bigquery.json) và [GoogleSQL](../db/bigquery.sql) | 72 dòng đầu vào, 70 dòng trong kỳ, 106 sản phẩm. Phân biệt số 0 và thiếu lịch sử. |
| Người phụ trách tích hợp | [Biên nhận Lark đã ẩn mã](../evaluations/lark-sandbox.json) | Một tin có xác nhận từ Lark và người nhận. Video duyệt dùng MOCK |

## Đoạn mô tả có thể chọn cho CV tiếng Anh

**RetailOps AI · Inventory Replenishment Agent** · [Demo](https://lacdayne.github.io/retailops-ai/) · [GitHub](https://github.com/Lacdayne/retailops-ai)
Personal project with Codex-assisted development · Python, FastAPI, PostgreSQL, LangGraph, MCP, Qdrant, React, Docker

- Developed a retail assistant that checks 14 days of sales, inventory and dated policy evidence to suggest pack-rounded replenishment quantities on synthetic data.
- Evaluated 107 labelled scenarios using deterministic planning and direct checks. Recorded a separate four-turn Gemini conversation with conditional reads and scoped memory.
- Reconciled 2,940 synthetic orders across three stores with independent Python and PostgreSQL calculations. Verified one approval-gated Lark delivery in a private test group.
- Matched all eight SKU totals between PostgreSQL and an uncached, parameterized BigQuery query over synthetic data, preserving the distinction between zero sales and incomplete history.

Chỉ giữ các dòng phản ánh phần bạn có thể trực tiếp giải thích. Codex hỗ trợ tạo dữ liệu, viết mã, kiểm thử, đóng gói và dựng video. Người dùng lựa chọn phạm vi, cấp quyền và xác nhận đã nhận báo cáo thử.

## Tình huống để kể khi phỏng vấn

Khi nhận câu hỏi về ngày 31/5/2026, phiên bản đầu chỉ nhận ngày có hai chữ số ở phần tháng. Agent tự dùng ngày chốt 15/06 và trả lời lô 4 sản phẩm. Quy định tại thời điểm được hỏi là lô 6. Bản sửa chuẩn hóa ngày trước khi gọi công cụ, hỏi lại nếu thiếu năm hoặc có hai mốc và dừng nếu ngày không có thật. Có thể mở ca D01 trong [kết quả trước](../evaluations/dialogs-before.json) và [sau sửa](../evaluations/dialogs.json) để chỉ ra thay đổi về đối số, nguồn và câu trả lời. Đây là số đo trên bộ câu hỏi đã gắn nhãn.

Tự viết lại phép tính của BAG-BLK và truy vấn SQL bằng cách che lời giải. Kế tiếp, dự đoán kết quả nếu tồn khả dụng bằng ngưỡng và nếu dữ liệu ngày cuối bị thiếu. Dùng [kế hoạch ôn tập 45 phút](interview-vi.md) để tự đánh giá.

## Trước khi nộp

- [Demo](https://lacdayne.github.io/retailops-ai/) và [GitHub](https://github.com/Lacdayne/retailops-ai) đều mở được khi chưa đăng nhập. Video có phụ đề tiếng Việt. Bản web chỉ phát lại kết quả đã lưu.
- Bấm lại cả hai liên kết ngay trong bản PDF cuối cùng bằng cửa sổ chưa đăng nhập. Không gửi biên nhận riêng, khóa, tệp môi trường hay cơ sở dữ liệu.
- Kiểm tra tên trường, ngành, năm học, lịch thực tập và tin tuyển dụng đang còn hiệu lực. Các thông tin cá nhân này chưa được cung cấp. Chưa gửi hồ sơ hoặc liên hệ nhà tuyển dụng.
