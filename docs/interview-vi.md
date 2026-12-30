# Chuẩn bị trao đổi kỹ thuật trong 45 phút

## Giới thiệu trong khoảng một phút

RetailOps AI hỗ trợ quản lý cửa hàng quyết định mặt hàng nào cần bổ sung trong tuần tới. Dữ liệu trong demo là giả lập. Khi quản lý hỏi về nguy cơ hết hàng, Gemini đề xuất ba lời gọi công cụ. Backend kiểm tra quyền và mốc thời gian, rồi lấy số bán, tồn kho và quy định qua MCP. Python tính lượng cần nhập theo từng SKU. Chẳng hạn, HN01 bán 28 túi đen trong 14 ngày, còn 11 túi khả dụng nên chỉ đủ 5,5 ngày. Chính sách đặt mục tiêu 22 túi và yêu cầu nhập theo lô 4 chiếc. Vì vậy đề xuất là 12 túi. Một lỗi trong thử nghiệm là hệ thống từng trả dữ liệu 14 ngày khi người dùng chỉ hỏi 7 ngày. Sau khi bổ sung kiểm tra khoảng thời gian, hai ca sai kỳ đã dừng trước bước truy vấn.

Xem thêm [bản 0.3.0 và các ý cho CV](portfolio-vi.md).

## Giải thích bản 0.2.0

Mở [nhật ký bốn lượt](../evaluations/loop-gemini.json). Mỗi vòng, Gemini chọn một thao tác đọc trong phạm vi cho phép. Backend kiểm tra, gọi MCP, quan sát và quyết định dừng hay lập kế hoạch tiếp. Số 12 trong điều kiện tồn kho khác với số 12 trong lượng nhập. Điều kiện quyết định có phân tích sâu hơn hay không, còn phép tính dùng số bán, tồn khả dụng và lô 4 chiếc.

Bộ nhớ lưu thông tin cần thiết cho câu tiếp theo, không lưu nguyên cuộc trò chuyện trong SQLite. Khi thử cố ý bỏ một dòng tồn, agent chỉ đọc lại SKU thiếu. Đây là ca kiểm thử với bộ lập kế hoạch mô phỏng. Trong [kiểm thử Lark](../evaluations/lark-sandbox.json), bot gửi một báo cáo HN01 vào nhóm riêng. Lark trả về mã tin và người nhận đã xác nhận. Quyết định gửi do con người phê duyệt. Video minh họa quy trình dùng chế độ mô phỏng.

## Luyện theo từng phần

| Thời gian | Việc cần tự giải thích | Bằng chứng nên mở |
| --- | --- | --- |
| 0–5 phút | Vai trò quản lý, giả định bán đều, quyền quyết định của con người | [Bài toán](requirements.md) |
| 5–12 phút | Tự tính 28/14, 14 − 3, 11/2, 22 − 11 và làm tròn thành 3 lô. Thử lại với 15 sản phẩm bán và 5 khả dụng | [Hàm Python](../backend/app/rules.py) |
| 12–20 phút | Cửa sổ nửa mở, tránh nhân bản dòng đơn, SKU bán bằng 0, chống đọc cửa hàng khác | [SQL bán hàng](../db/sales.sql) và [quyền](../db/001_schema.sql) |
| 20–28 phút | REST nhận yêu cầu, Gemini đề xuất gọi hàm, MCP trao đổi schema và dữ liệu, LangGraph điều phối. Phân biệt đề xuất với thực thi | [Nhật ký MCP](../evaluations/mcp.json) và [Gemini](../evaluations/demo-gemini.json) |
| 28–35 phút | Lọc quyền và ngày, vì sao top 1 sai nhưng vẫn có thể trích đúng tài liệu, khi nào nên chọn BM25 | [Đánh giá RAG](../evaluations/retrieval.json) |
| 35–41 phút | Đọc hai lỗi D04 và D05, phân biệt 47 ca hồi quy với 3 lượt gọi Gemini, giải thích giới hạn mẫu | [Trước sửa](../evaluations/baseline.json) và [sau sửa](../evaluations/benchmark.json) |
| 41–45 phút | Giải thích xác nhận gửi, hết hạn, lỗi mạng và phát lại. Mô tả phần bạn đã trực tiếp làm và phần Codex hỗ trợ | [Kiểm thử phê duyệt](../tests/test_approval.py) |

## Câu hỏi dễ nhầm

- **Tại sao cảnh báo 7 ngày nhưng tính mục tiêu 10 ngày?** Mốc cảnh báo xác định SKU cần chú ý. Mục tiêu phải đủ qua 3 ngày giao và 7 ngày tới lần xem xét tiếp theo, cộng 2 sản phẩm dự phòng.
- **Vì sao không trừ hàng hoàn khỏi số bán?** Mô hình đơn giản dùng đơn vị đã bán để ước lượng nhu cầu. Tồn kho đã phản ánh hàng nhập trả. Báo cáo tài chính ghi giảm vào ngày hoàn tiền.
- **Tại sao mất kết nối lại là trạng thái chưa rõ?** Nơi nhận có thể đã xử lý trước khi mất phản hồi. Quy trình lưu trạng thái trước lúc gọi, dùng mã duy nhất và dừng gửi lại khi chưa đối soát.
- **Vì sao BigQuery xử lý 106 sản phẩm mà ghi 0 byte tính phí?** [Câu lệnh](../db/bigquery.sql) đọc dữ liệu giả lập từ tham số JSON. Google không phải quét bảng lưu trữ. Trong 72 dòng bán hàng, 70 dòng thuộc kỳ 14 ngày. [Biên nhận](../evaluations/bigquery.json) cho biết truy vấn không dùng kết quả lưu sẵn. Nếu chuyển sang bảng lớn, cần ước tính lại dung lượng trước khi chạy.
- **Tại sao so từng mã khi tổng đã khớp?** Hai mã có thể lệch ngược chiều và triệt tiêu nhau. Ngoài ra, CAP-BLU và SCARF-PNK bán 0 sản phẩm trong kỳ đầy đủ, còn HAT-GRY mới lên kệ nên chưa đủ lịch sử. Truy vấn dùng `LEFT JOIN` để giữ các mã và kiểm tra ngày lên kệ trước khi điền số 0. [Kiểm thử](../tests/test_bigquery.py) đối chiếu cả ba trường hợp.
- **Thay đổi nào chưa đủ bằng chứng để khẳng định tốt hơn?** BM25 và hybrid cùng đứng đầu đúng 11/12 truy vấn. Chưa đủ căn cứ nói hybrid vượt BM25. Câu tiếng Anh hỏi quy cách lô vẫn đứng thứ hai.

## Dòng mô tả dự án cho CV tiếng Anh

**RetailOps AI — Inventory Replenishment Agent** · Python, PostgreSQL, FastAPI, LangGraph, MCP, Qdrant, React, Docker

- A retail assistant that combines completed sales, available stock and dated policy citations to identify seven-day stockout risks and estimate pack-rounded replenishment quantities on synthetic data.
- A four-turn Gemini demonstration with scoped memory, conditional tool calls and a separately tested missing-row recovery path. The regression suite covers 107 labelled scenarios using deterministic planning and direct checks.
- Verified a single approval-gated Lark sandbox delivery using a synthetic six-SKU report, with a provider acknowledgment and recipient confirmation.

Chỉ thêm vai trò và động từ chỉ phần việc cá nhân sau khi bạn tự xem lại mã và kiểm chứng. Codex hỗ trợ viết mã, tạo dữ liệu giả lập, chạy kiểm thử và dựng video. Hãy tự chạy lại ít nhất một truy vấn và một ca lỗi. Chỉ mô tả Lark trong phạm vi một lần gửi thử. Với BigQuery, hãy giải thích lý do truy vấn có 0 byte tính phí. Dữ liệu đầu vào là tham số JSON gồm 72 dòng giả lập và 8 mã hàng. Hệ thống chưa triển khai sản xuất. Kiểm tra ngày học, lịch thực tập, yêu cầu trong tin tuyển dụng và quyền truy cập đường dẫn trước khi gửi CV.
