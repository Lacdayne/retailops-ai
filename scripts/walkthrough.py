"""Headless QA of our own loopback demo. Requires Python Playwright and Chromium."""

import os
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path("runtime/video").resolve()
out.mkdir(parents=True, exist_ok=True)
sections = {"demo": [], "approval": [], "agent": [], "finance": []}
stage = "demo"


def snap(seconds, title, caption, focus=""):
    n = sum(map(len, sections.values())) + 1
    page.mouse.move(0, 0)
    page.wait_for_timeout(150)
    if focus:
        page.locator(focus).first.evaluate("el=>el.style.boxShadow='0 0 0 3px #d48a32 inset'")
    page.evaluate(
        """([num,title,caption,stage])=>{
        const el=document.createElement('div')
        el.id="captions"
        el.style.cssText="position:fixed;left:0;right:0;bottom:0;z-index:99;background:#0a2724;color:white;height:148px;padding:24px 45px;border-top:4px solid #ade77a;box-shadow:0 -5px 20px #1038310a;"
        const t=document.createElement('div'); t.style.cssText="color:#c1f87c;font-size:19px;font-weight:620;margin-bottom:10px"; t.textContent=(stage==='approval'?'LARK MOCK':'RETAILOPS AI')+'    /    '+num+'    •    '+title
        const p=document.createElement('div');p.style.cssText="font-size:24px;font-weight:490;line-height:1.32";p.textContent=caption
        el.append(t,p);document.body.append(el)
      }""",
        [str(len(sections[stage]) + 1).zfill(2), title, caption, stage],
    )
    path = out / f"{n:02d}.png"
    page.screenshot(path=str(path))
    print(stage, n, title, flush=True)
    sections[stage].append((path, seconds))
    page.locator("#captions").evaluate("el=>el.remove()")
    if focus:
        page.locator(focus).first.evaluate("el=>el.style.boxShadow=''")


def click(text):
    page.get_by_role("button", name=text, exact=True).first.click()


def select(case):
    page.locator('[data-case="' + case + '"]').click()
    page.locator(".answer").wait_for()


def login(role):
    page.locator(".login").click()
    page.locator("input[type=password]").fill(os.environ[role + "_TOKEN"])
    click("Kết nối")
    page.locator(".dialog").wait_for(state="hidden")


def capture():
    global stage
    page.locator(".detail").wait_for()
    page.evaluate("document.fonts.ready")
    page.screenshot(path="docs/media/demo.png", clip={"x": 0, "y": 0, "width": 1440, "height": 910})
    assert page.locator("tbody tr").count() == 6
    assert "52 sp" in page.locator(".metrics").inner_text()
    snap(
        8,
        "Bài toán của quản lý HN01",
        "Cửa hàng cần nhập gì trong tuần tới? Dữ liệu giả lập chốt lúc 00:00 ngày 15/06/2026 theo giờ Việt Nam.",
    )
    snap(
        8,
        "Phạm vi chỉ đọc",
        "Đây là bản ghi Gemini 3.1 Flash Lite. Hệ thống đọc số bán, tồn kho và quy định. Quản lý quyết định có đặt hàng hay không.",
        ".metrics",
    )
    click("Hỏi đáp")
    select("policy")
    assert "4 sản phẩm" in page.locator(".answer").inner_text()
    snap(
        8,
        "Quy cách nhập hàng",
        "Đầu tiên, xem quy định đóng lô. Mô hình đã chọn một công cụ tìm tài liệu nội bộ.",
        ".bubble",
    )
    page.locator(".conversation .source").click()
    snap(
        9,
        "Nguồn đang có hiệu lực",
        "Mục 3 của SOP-INV-01 v1 quy định mỗi lô có 4 sản phẩm. Phiên bản trước ngày 01/06 quy định 6 sản phẩm.",
    )
    click("Đóng")
    page.locator(".conversation .link").click()
    snap(
        7,
        "Truy xuất chính sách",
        "Nhật ký tách lời gọi do mô hình đề xuất và lời gọi đã được backend kiểm tra rồi thực thi.",
    )
    click("Đóng")
    select("stock")
    snap(
        9,
        "Tra cứu BAG-BLK",
        "Trong 14 ngày trọn vẹn trước mốc chốt, HN01 đã bán 28 túi đen. Đơn hủy và đơn đúng thời điểm chốt được loại ra.",
        ".bubble",
    )
    snap(
        9,
        "Hàng có thể bán",
        "Tồn kho có 14 túi, trong đó 3 túi đã được giữ chỗ. Cửa hàng còn 11 túi có thể bán.",
        ".fact",
    )
    page.locator(".conversation .link").click()
    snap(
        9,
        "Đối chiếu hai công cụ",
        "Số bán lấy từ đơn hoàn tất. Tồn kho lấy từ ảnh chụp tại thời điểm chốt. Hai lời gọi cùng dùng HN01 và BAG-BLK.",
    )
    click("Đóng")
    select("risk")
    snap(
        10,
        "Đề xuất nhập hàng",
        "Quản lý muốn biết SKU nào có thể hết trong 7 ngày tới. Agent cần thêm chính sách nhập hàng để tính số lượng.",
        ".bubble",
    )
    page.locator(".conversation .link").click()
    snap(
        9,
        "Ba nguồn bằng chứng",
        "Gemini chọn cả ba công cụ. Backend kiểm tra cửa hàng, kỳ bán và thời điểm trước khi gọi MCP.",
    )
    click("Đóng")
    click("Mở bảng đề xuất")
    snap(
        8,
        "Xếp theo mức khẩn cấp",
        "Có 4 SKU thuộc nhóm nguy cơ. Túi trắng đã hết hàng. Tổng đề xuất nhập cho nhóm này là 52 sản phẩm.",
        ".metrics",
    )
    page.locator("tbody tr").filter(has_text="BAG-BLK").click()
    snap(
        9,
        "Từ số bán đến số ngày còn đủ",
        "Bán 28 túi trong 14 ngày, trung bình 2 túi mỗi ngày. Còn 11 túi, tức đủ 5,5 ngày. Mức này nằm trong ngưỡng cảnh báo.",
        ".steps",
    )
    snap(
        10,
        "Mục tiêu tồn kho",
        "Cần đủ hàng cho 3 ngày chờ và 7 ngày đến kỳ xem xét tiếp theo. Với 2 túi dự phòng, mục tiêu là 22 túi. Còn thiếu 11.",
        ".step:nth-child(4)",
    )
    snap(
        8,
        "Làm tròn theo lô",
        "Mỗi lô có 4 túi. Cần 3 lô để bù 11 túi còn thiếu. Đề xuất cuối cùng là 12 túi đen.",
        ".sum",
    )
    page.locator(".filters button").nth(2).click()
    assert page.locator("tbody tr").count() == 2
    snap(
        8,
        "Quyết định khi thiếu dữ liệu",
        "Mũ xám mới lên kệ, chưa đủ 14 ngày lịch sử. Hệ thống để trống lượng đề xuất để quản lý kiểm tra.",
        ".sum",
    )
    click("Hỏi đáp")
    select("unknown")
    snap(
        8,
        "Câu hỏi ngoài phạm vi",
        "Không có quy định nghỉ phép trong bộ tài liệu. Agent dừng tại đây mà không tạo trích dẫn giả.",
        ".answer",
    )
    click("Giám sát")
    snap(
        7,
        "Giám sát lượt chạy",
        "Thời gian phản hồi và tổng token được lấy từ các lượt đã ghi. Mẫu nhỏ này chỉ dùng để kiểm tra bản demo.",
    )
    page.locator(".history").nth(2).click()
    snap(
        9,
        "Kiểm tra lại kết quả",
        "Lượt đề xuất có mã truy vấn riêng và thời gian từng công cụ. Không có công cụ tạo đơn hay gửi tin trong luồng này.",
    )
    click("Đóng")
    stage = "finance"
    click("Báo cáo tuần")
    assert "37.595.000" in page.locator(".metrics").inner_text()
    assert "BAG-WHT" in page.locator(".rankItem").first.inner_text()
    page.locator(".rankItem").filter(has_text="BAG-BLK").get_by_role("button").click()
    assert "2.695.000" in page.locator(".finDetail").inner_text()
    page.screenshot(path="docs/media/finance.png", clip={"x": 0, "y": 0, "width": 1440, "height": 910})
    snap(
        9,
        "Đối chiếu doanh thu hai tuần",
        "70 đơn hoàn tất. Tiền bán sau giảm giá là 37.690.000 đồng. Trừ 95.000 đồng hoàn tiền, doanh thu thuần còn 37.595.000 đồng.",
        ".finDetail",
    )
    click("Số bán")
    assert "BAG-BLK" in page.locator(".rankItem").first.inner_text()
    snap(
        8,
        "Doanh thu và số lượng",
        "Túi trắng dẫn đầu doanh thu thuần. Túi đen và thắt lưng cùng bán 28 sản phẩm. Hai cách xếp hạng trả lời hai câu hỏi khác nhau.",
        ".basis",
    )
    page.locator(".methods summary").click()
    snap(
        8,
        "Hai truy vấn độc lập",
        "Tổng tiền từng mã khớp với tổng tiền từng tuần. Khoản hoàn được tính theo ngày hoàn, kể cả khi đơn hàng thuộc kỳ khác.",
        ".finOK",
    )
    stage = "agent"
    click("Hỏi đáp")
    select("loop1")
    snap(
        8,
        "Hội thoại có bộ nhớ",
        "Bản ghi Gemini 3.1 Flash Lite trên dữ liệu giả lập. Quản lý hỏi về túi đen tại HN01. Hai lượt đọc xác nhận còn 11 sản phẩm.",
        ".fact",
    )
    select("loop2")
    assert "11" in page.locator(".answer").inner_text()
    snap(
        8,
        "Không cần lặp lại mã hàng",
        "Câu tiếp theo chỉ nói đến ngưỡng 10. Agent nhớ HN01 và BAG-BLK, rồi truy vấn lại tồn kho hiện tại.",
        ".remember",
    )
    snap(
        8,
        "Dừng khi điều kiện không thỏa",
        "11 sản phẩm vẫn cao hơn ngưỡng 10. Agent dừng ngay sau một lần đọc, không tra cứu thêm chính sách hay đề xuất nhập.",
        ".timeline",
    )
    select("loop3")
    assert "12 sản phẩm" in page.locator(".answer").inner_text()
    page.screenshot(path="docs/media/agent.png", clip={"x": 0, "y": 0, "width": 1440, "height": 910})
    snap(
        9,
        "Cùng SKU, đổi ngưỡng lên 12",
        "Lần này 11 nhỏ hơn 12. Agent tiếp tục lấy số bán và quy định đóng lô. Mỗi bước dựa trên kết quả vừa đọc.",
        ".timeline",
    )
    click("Mở bảng đề xuất")
    snap(
        8,
        "Đối chiếu phép tính",
        "Ngưỡng 12 chỉ quyết định có xem xét nhập hay không. Lượng đề xuất 12 túi được tính độc lập từ mức thiếu 11 và quy cách 4 túi một lô.",
        ".sum",
    )
    click("Hỏi đáp")
    select("loop4")
    snap(
        8,
        "So sánh theo yêu cầu",
        "Người quản lý chuyển sang so sánh hai mã hàng. Agent lấy ba nguồn và chỉ trình bày các mã đã chọn.",
        ".bubble",
    )
    click("Mở bảng đề xuất")
    assert page.locator("tbody tr").count() == 2
    snap(
        8,
        "Thứ tự ưu tiên",
        "Cùng cần nhập 12 chiếc, nhưng túi đỏ chỉ còn đủ 3 ngày. Túi đen còn đủ 5,5 ngày. Xem xét túi đỏ trước.",
        ".table",
    )
    click("Hỏi đáp")
    select("recovery")
    assert "Thiếu dòng tồn kho" in page.locator(".timeline").inner_text()
    snap(
        9,
        "Thử lỗi có kiểm soát · MOCK",
        "Trong ca này, mã kiểm thử cố ý loại BAG-BLK khỏi kết quả đọc tồn kho. Bộ chọn công cụ được mô phỏng, dữ liệu đọc từ MCP.",
        ".alert",
    )
    snap(
        9,
        "Tự sửa kế hoạch · MOCK",
        "Agent phát hiện đúng mã thiếu, chỉ truy vấn lại mã đó và kiểm tra đủ tám SKU trước khi tính. Nếu vẫn thiếu, hệ thống dừng.",
        ".timeline",
    )
    stage = "approval"
    for approve in [False, True]:
        login("MANAGER")
        click("Hỏi đáp")
        if not approve:
            select("loop1")
            select("loop2")
            assert "Đã nhớ" in page.locator(".timeline").inner_text()
            page.reload()
            login("MANAGER")
            click("Hỏi đáp")
            select("loop3")
            assert "12 sản phẩm" in page.locator(".answer").inner_text()
            click("Xóa bộ nhớ")
            page.get_by_text("Hội thoại mới", exact=True).wait_for()
        select("risk")
        click("Mở bảng đề xuất")
        if not approve:
            snap(
                6,
                "Quản lý tạo báo cáo",
                "Bản chạy cục bộ dùng bộ chọn công cụ mô phỏng và dữ liệu SQL thật từ bộ mẫu. Quản lý tạo bản nháp từ kết quả đã kiểm tra.",
            )
        click("Tạo bản nháp")
        page.get_by_text("Trình phê duyệt", exact=True).first.wait_for()
        if not approve:
            snap(
                7,
                "Kiểm tra trước khi trình",
                "Thông tin người nhận, số lượng, thời hạn và nguồn SOP được gắn với mã băm của báo cáo.",
                ".approval",
            )
        fingerprint = page.locator(".approval .mono").first.inner_text()
        click("Trình phê duyệt")
        page.locator(".approval").first.get_by_text("Chờ duyệt", exact=True).wait_for()
        login("APPROVER")
        page.get_by_text("Phê duyệt", exact=True).first.wait_for()
        snap(
            6,
            "Người duyệt xem lại nội dung",
            "Người duyệt đăng nhập bằng vai trò khác. Mỗi báo cáo có hạn 15 phút và chỉ có thể gửi đến nhóm mô phỏng đã định sẵn.",
            ".approval",
        )
        assert page.locator(".approval .mono").first.inner_text() == fingerprint
        if not approve:
            click("Từ chối")
            page.locator(".approval").first.get_by_text("Đã từ chối", exact=True).wait_for()
            snap(
                6,
                "Từ chối",
                "Đã từ chối báo cáo đầu tiên. Quy trình kết thúc tại đây với 0 lần gửi.",
                ".approval",
            )
        else:
            click("Phê duyệt")
            page.get_by_text("Gửi mô phỏng", exact=True).first.wait_for()
            snap(
                6,
                "Phê duyệt bản mới",
                "Phê duyệt và gửi là hai thao tác riêng. Duyệt báo cáo không tạo đơn hàng.",
                ".approval",
            )
            click("Gửi mô phỏng")
            page.locator(".approval").first.get_by_text("Đã gửi mô phỏng", exact=True).wait_for()
            assert page.locator(".approval .mono").first.inner_text() == fingerprint
            assert "mock_" in page.locator(".approval").first.inner_text()
            snap(
                7,
                "Đối soát MOCK",
                "Bộ mô phỏng trả về mã tin nhắn. Không có tin nhắn nào được gửi tới Lark thật.",
                ".approval",
            )
    click("Báo cáo tuần")
    page.get_by_text("Báo cáo giới hạn quyền").wait_for()
    login("ANALYST")
    page.locator(".finOK").wait_for()
    assert "37.595.000" in page.locator(".finOK").inner_text()
    for w in (390, 768, 1180, 1440):
        page.set_viewport_size({"width": w, "height": 844})
        page.reload()
        page.locator(".detail").wait_for()
        assert page.locator("body").evaluate("el=>el.scrollWidth") == w
        page.locator(".find input").fill("WAL")
        assert page.locator("tbody tr").count() == 1
        with page.expect_download() as info:
            click("Xuất CSV")
        assert "WAL-GRN" in info.value.path().read_text()
        click("Báo cáo tuần")
        assert page.locator("body").evaluate("el=>el.scrollWidth") == w
        assert page.locator(".rankItem").count() == 5
        click("Số bán")
        page.locator(".rankItem").first.get_by_role("button").click()
        assert "95.000" in page.locator(".finDetail").inner_text()
        if w == 390:
            page.screenshot(path=str(out / "mobile.png"), full_page=True)
    print("UI checks passed")


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width": 1440, "height": 1060})
    page.set_default_timeout(20000)
    page.goto("http://127.0.0.1:" + os.getenv("API_PORT", "8410"))
    with page.expect_response("**/api/v1/session") as status:
        login("MANAGER")
    data = status.value.json()
    if data["delivery"] != "MOCK" or data["mode"] != "mock":
        raise RuntimeError("Walkthrough needs a local mock deployment")
    page.reload()
    capture()
    browser.close()

for name, frames in sections.items():
    (out / f"{name}.txt").write_text(
        "".join(f"file '{path.name}'\nduration {seconds}\n" for path, seconds in frames)
        + f"file '{frames[-1][0].name}'\n"
    )

# The full cut includes all decisions and the first three conditional agent steps.
portfolio = sections["demo"] + sections["agent"][:5] + sections["finance"] + sections["approval"]
(out / "portfolio.txt").write_text(
    "".join(f"file '{p.name}'\nduration {sec}\n" for p, sec in portfolio)
    + f"file '{portfolio[-1][0].name}'\n"
)
