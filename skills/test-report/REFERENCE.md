# `report.json`

Tệp UTF-8. Trường lạ bị báo lỗi, để gõ nhầm không lọt qua. Trường có dấu * là bắt buộc.

## Ví dụ đầy đủ

```json
{
  "lang": "vi",
  "title": "Kết quả kiểm thử cửa hàng trực tuyến",
  "date": "2030-01-31",
  "version": {"text": "Nhánh `main`, mã `1a2b3c4`", "since": "2030-01-30"},
  "summary": "Đây là kết quả thử nội bộ trên dữ liệu mẫu, chưa thay cho biên bản nghiệm thu.",
  "highlights": [{"value": "1,8 s", "label": "thời gian mở trang giỏ hàng"}],
  "limits": [
    "**Chưa thử tải** nhiều người đặt hàng cùng lúc.",
    "**Cổng thanh toán là bản thử** của nhà cung cấp, chưa có giao dịch thật."
  ],
  "groups": [
    {"id": "01", "name": "Tài khoản"},
    {"id": "02", "name": "Đặt hàng"}
  ],
  "cases": [
    {
      "id": "TC01.1", "group": "01", "name": "Đăng nhập sai mật khẩu bị từ chối",
      "steps": "Mở trang đăng nhập, nhập đúng email và sai mật khẩu, bấm Đăng nhập",
      "expected": "Báo sai thông tin, không vào được",
      "actual": "Hiện “Email hoặc mật khẩu không đúng”, vẫn ở trang đăng nhập",
      "status": "pass", "ref": "Yêu cầu 1.2",
      "screenshots": [{"file": "evidence/screenshots/2030-01-31/09h15_login-refused.png", "caption": "Thông báo sai mật khẩu"}],
      "automated": ["tests.test_login::test_wrong_password*"]
    },
    {
      "id": "TC02.1", "group": "02", "name": "Đặt hàng khi hết hàng",
      "steps": "Đặt món còn 0 trong kho", "expected": "Không cho đặt",
      "actual": "Nút Đặt hàng bị khóa, nhưng không nói vì sao",
      "status": "partial", "note": "Còn thiếu dòng chữ giải thích",
      "files": [{"file": "evidence/logs/order.log", "caption": "Nhật ký đặt hàng"}]
    },
    {
      "id": "TC02.2", "group": "02", "name": "Hoàn tiền", "expected": "Tiền về thẻ trong ngày",
      "status": "not_run", "note": "Cổng thanh toán thử không hỗ trợ hoàn tiền"
    }
  ],
  "automated": {
    "text": "Chạy toàn bộ ngày 31/01 bằng `pytest --junitxml=junit.xml`.",
    "suites": [{"name": "Máy chủ", "junit": ["evidence/automated/junit.xml"]}],
    "failure_reasons": [{"reason": "Cần dịch vụ thư, máy chạy thử không có", "tests": ["tests.test_mail::*"]}]
  },
  "defects": [
    {"date": "2030-01-30", "summary": "Nhập sai mật khẩu thì trang trắng", "status": "fixed", "fix": "Mã `1a2b3c4`", "case": "TC01.1",
     "before": ["evidence/screenshots/2030-01-30/16h40_login-blank.png"],
     "after": ["evidence/screenshots/2030-01-31/09h15_login-refused.png"]}
  ],
  "sections": [
    {"title": "Đo tốc độ", "text": "Trung bình 20 lần mở trên cùng một máy.", "columns": ["Trang", "Trước", "Nay"], "rows": [["Giỏ hàng", "3,2 s", "1,8 s"]]}
  ],
  "environment": [
    {"name": "Máy", "text": "Windows 11, Python 3.12, PostgreSQL 16"},
    {"name": "Chạy lại", "text": "`pytest --junitxml=junit.xml`"}
  ]
}
```

## Các trường

| Trường | Ghi chú |
|---|---|
| `lang` | `vi` hoặc `en`. Ngôn ngữ khác: dịch mọi khóa của `scripts/labels.py` vào `labels` |
| `labels` | Thay từng chữ của báo cáo, ví dụ `{"group": "Chức năng"}` |
| `title`*, `date`* | Ngày viết dạng `2030-01-31`, báo cáo tự đổi theo ngôn ngữ |
| `version` | `text` là mã được thử. `since` là ngày mã đó bắt đầu chạy, dùng để đếm ảnh chụp trên bản cũ |
| `highlights` | Thêm ô số liệu ở đầu trang, ngoài các ô tự có |
| `limits`* | Mỗi dòng một điều báo cáo chưa chứng minh |
| `groups`* | Yêu cầu hoặc chức năng, theo thứ tự muốn hiện |
| `cases`* | `id`*, `group`*, `name`*, `status`* (`pass`, `partial`, `fail`, `not_run`), `steps`, `expected`, `actual`, `note`, `ref`, `screenshots`, `files`, `automated` |
| `screenshots`, `files` | `file`*, `caption`*. Giờ chụp đọc từ tên `yyyy-mm-dd/HHhMM_`, tên khác thì thêm `taken`: `"2030-01-31 09:15"` |
| `defects` | `date`*, `summary`*, `status`* (`fixed` hoặc `open`), `fix`, `case`, `before`, `after` |
| `sections` | Phần riêng của dự án như số đo, so sánh: `title`*, `text`, `columns`, `rows` |
| `environment` | `name`*, `text`* |

Trong câu chữ dùng được `` `mã` ``, `**đậm**`, `[chữ](đường-dẫn)` và xuống dòng `\n`.

## Test tự động

**Lấy JUnit XML**

| Công cụ | Lệnh |
|---|---|
| pytest | `pytest --junitxml=junit.xml` |
| Vitest | `vitest run --reporter=junit --outputFile=junit.xml` |
| Jest | `jest --reporters=jest-junit` (cần gói `jest-junit`) |
| Bun | `bun test --reporter=junit --reporter-outfile=junit.xml` |
| Playwright | `playwright test --reporter=junit` với biến `PLAYWRIGHT_JUNIT_OUTPUT_NAME=junit.xml` |
| Go | `gotestsum --junitfile junit.xml` |
| .NET | `dotnet test --logger junit` (cần gói `JunitXml.TestLogger`) |
| Maven, Gradle | Có sẵn trong `target/surefire-reports/` hoặc `build/test-results/test/` |

**Tên bài** có dạng `<tệp hoặc classname>::<tên>`, lấy đúng như trong XML. Mẫu trong `automated` và `failure_reasons` chỉ có `*` là ký tự đại diện, và mẫu không khớp bài nào bị báo lỗi.

**Nhiều tệp XML**
- Các phần chạy song song của một bộ: cho cùng một `suite`, ghi được `evidence/automated/part-*.xml`.
- Chạy lại vài bài: thêm tệp chạy lại vào **sau** trong cùng `junit`. Kết quả sau được tính, báo cáo tự ghi số bài chạy lại và số bài lần đầu không đạt.
- Bộ khác nhau (máy chủ, giao diện, nhiều trình duyệt): tách thành nhiều `suite` để bài trùng tên không đè lên nhau.

## Script dừng khi

- `pass` mà không có bằng chứng, có bài tự động không đạt, hoặc thiếu `actual` khi không có bài tự động.
- `partial`, `fail`, `not_run` thiếu `note`; lỗi `fixed` thiếu `fix`; thiếu `limits`.
- Tệp không tồn tại hoặc nằm ngoài thư mục báo cáo; trùng `id`; nhóm hoặc trạng thái lạ.

Script chỉ cảnh báo khi testcase `pass` chỉ có ảnh của bản cũ, ảnh không rõ giờ chụp, bài không đạt chưa có lý do, hoặc nhóm chưa có testcase nào.

## Gặp trục trặc

| Hiện tượng | Cách xử lý |
|---|---|
| Không tìm thấy trình duyệt | `--browser <đường dẫn>`, hoặc `--no-pdf` rồi in từ `report.html` |
| Không ghi được `test-cases.xlsx` | Tệp đang mở trong Excel. Nhờ người dùng đóng lại, không tự tắt Excel |
| Liên kết tới tệp trong PDF không bấm được | Cố ý bỏ, vì PDF sẽ giữ đường dẫn của máy đã in. Bản HTML thì bấm được |
| Ngôn ngữ viết từ phải sang trái | Chưa hỗ trợ |
