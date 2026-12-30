---
name: test-report
description: Lập báo cáo kết quả kiểm thử kèm bằng chứng cho bất kỳ dự án nào, gồm báo cáo HTML và PDF, bảng testcase Excel có trang cho người test ký nhận, thư mục ảnh màn hình và nhật ký, kết quả test tự động đọc từ JUnit XML. Dùng cả khi cập nhật báo cáo cũ sau khi sửa lỗi hoặc chạy thêm testcase. Use when user asks to "tạo báo cáo test", "tổng hợp kết quả test", "gom ảnh và testcase làm bằng chứng", "báo cáo kiểm thử", "cập nhật kết quả test", "test report", "test evidence", "QA report", "UAT report", or wants test cases, screenshots and logs collected into one folder to hand over.
---

# Test Report

Gom những gì đã thử thành một thư mục giao được: người đọc thấy ngay đạt bao nhiêu, còn thiếu gì, và mở được bằng chứng của từng testcase.

`<skill-dir>` là thư mục chứa tệp này. Cần Python 3.9 trở lên và `openpyxl`. PDF cần Chrome, Chromium hoặc Edge. `Pillow` và `pypdfium2` chỉ cần để xem lại ảnh và trang PDF.

## Thư mục kết quả

Mặc định đặt ở `test-reports/<yyyy-mm-dd>/`. Dự án đã có quy ước riêng thì theo quy ước đó. Tránh `test-results/` vì có công cụ test tự xóa thư mục tên này.

```text
test-reports/2030-01-31/
├── report.json          # Nguồn duy nhất: testcase, lỗi, giới hạn. Chỉ sửa tệp này
├── report.html          # Ba tệp này do script tạo, không sửa tay
├── report.pdf
├── test-cases.xlsx
└── evidence/
    ├── screenshots/<yyyy-mm-dd>/<HH>h<MM>_<ten>.png
    ├── automated/       # JUnit XML
    ├── logs/            # Nhật ký chạy thử, số đo
    └── samples/         # Tệp mẫu hệ thống xuất ra
```

Đường dẫn trong `report.json` tính từ thư mục báo cáo. Các trường và ví dụ đầy đủ: [REFERENCE.md](REFERENCE.md).

## Quy tắc bắt buộc

1. **Chỉ ghi điều đã thật sự chạy.** Không đoán kết quả, không dựng ảnh hoặc nhật ký. Nhật ký chép lại hoặc thiếu đoạn thì ghi rõ ở đầu tệp.
2. **`pass` phải có bằng chứng** là ảnh, nhật ký hoặc bài tự động đạt, và khớp với `expected`. Đúng một phần thì ghi `partial`. Chưa thử thì ghi `not_run`, không bỏ khỏi danh sách.
3. **`partial`, `fail`, `not_run` phải có `note`** nói rõ vì sao.
4. **`limits` luôn phải có**: dữ liệu mẫu hay thật, hệ thống nào còn giả lập, tải và khôi phục đã thử chưa, ai là người thử. Không gọi kết quả thử nội bộ là nghiệm thu.
5. **Bằng chứng phải của phiên bản đang báo cáo.** Đặt `version.since` là ngày mã hiện tại bắt đầu chạy, báo cáo sẽ tự đếm ảnh cũ. Chức năng đã sửa thì chụp lại.
6. **Test tự động báo đủ** số đạt, không đạt, bỏ qua. Bài không đạt phải có lý do đã kiểm tra, chưa biết thì để "Chưa rõ nguyên nhân". Chạy lại vì lỗi thì giữ cả lần đầu.
7. **Không lộ thông tin**: mật khẩu, khóa, token, email cá nhân, dữ liệu khách hàng, giá. Ảnh lộ thì bỏ hoặc chụp lại, không chỉ cắt trên trang báo cáo.
8. **Viết cho người không đọc mã**: tên testcase là việc người dùng làm, kết quả là điều nhìn thấy trên màn hình.

## Tạo báo cáo mới

- [ ] **Lấy danh sách yêu cầu** từ hợp đồng, đặc tả hoặc kế hoạch test của dự án làm `groups`. Yêu cầu chưa thử vẫn phải có testcase `not_run`.
- [ ] **Gom bằng chứng đang có**: ảnh, nhật ký, JUnit XML. Thiếu thì chạy và chụp bù trước khi viết.
- [ ] **Xem toàn bộ ảnh** trước khi chép, để chọn ảnh và loại ảnh trống hoặc lộ thông tin. Nhiều ảnh thì ghép tờ, nghi ngờ thì mở ảnh gốc:
  ```bash
  python <skill-dir>/scripts/contact_sheet.py <thư-mục-tạm> <thư-mục-ảnh>
  ```
- [ ] **Chép bằng chứng.** Lệnh in ra đường dẫn để dán vào `report.json`. Giờ chụp lấy theo giờ của tệp, sai thì thêm `--taken`:
  ```bash
  python <skill-dir>/scripts/add_evidence.py <báo-cáo> screenshots anh/*.png
  python <skill-dir>/scripts/add_evidence.py <báo-cáo> automated junit.xml
  ```
- [ ] **Viết `report.json`** theo [REFERENCE.md](REFERENCE.md).
- [ ] **Dựng.** Script dừng và liệt kê chỗ sai nếu thiếu bằng chứng, thiếu tệp hoặc gõ nhầm trường:
  ```bash
  python <skill-dir>/scripts/build_report.py <báo-cáo>
  ```
- [ ] **Kiểm tra** liên kết, tổng số, thông tin lộ, rồi mở vài trang PDF ra xem bằng mắt:
  ```bash
  python <skill-dir>/scripts/check_report.py <báo-cáo> --env <tệp .env> --preview <thư-mục-tạm>
  ```
  Chỗ bị báo giống mật khẩu phải mở ra xem. Dữ liệu giả của bài test thì giữ được, nhưng nói rõ khi giao.

## Cập nhật báo cáo cũ

Chỉ đổi phần liên quan, giữ nguyên bằng chứng cũ.

1. `check_report.py <báo-cáo> --snapshot <tệp-tạm>`
2. Chạy lại đúng testcase bị ảnh hưởng, thêm ảnh hoặc nhật ký mới.
3. Sửa `report.json`: trạng thái, kết quả, bằng chứng. Lỗi vừa sửa thêm vào `defects`, giữ ảnh lúc lỗi ở `before` và ảnh sau khi sửa ở `after`.
4. Đổi `version` nếu mã đã đổi. Bài tự động chạy lại cả bộ thì thay tệp XML, chạy lại vài bài thì thêm tệp XML phía sau.
5. Dựng, kiểm tra, rồi `check_report.py <báo-cáo> --compare <tệp-tạm>` để chắc chỉ những tệp mong đợi thay đổi.

Người test đã điền vào `test-cases.xlsx` thì chép kết quả của họ ra trước, vì dựng lại sẽ ghi đè tệp này.

## Khi giao

Nói ngắn: đạt bao nhiêu trên tổng số, testcase nào chưa đạt và vì sao, điều gì chưa được chứng minh, tệp nào mở trước. Không commit hoặc gửi đi khi chưa được yêu cầu.
