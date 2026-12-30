---
name: architecture-diagrams
description: Vẽ sơ đồ kiến trúc hệ thống và soạn tài liệu đi kèm cho bất kỳ dự án nào, gồm sơ đồ tổng thể, sơ đồ chi tiết kỹ thuật và so sánh Trước/Sau, bằng một hoặc nhiều ngôn ngữ. Xuất SVG có hiệu ứng luồng, PNG 2x, GIF và trang HTML xem offline, kèm README.md làm trang mở đầu. Use when user asks to "vẽ sơ đồ kiến trúc", "so sánh kiến trúc", "tạo tài liệu kiến trúc", "sơ đồ tổng thể hệ thống", "architecture diagram", "system overview diagram", "before/after architecture", or wants an infographic-style architecture package (SVG/PNG/GIF/HTML).
---

# Architecture Diagrams

Tạo bộ sơ đồ kiến trúc kiểu infographic (như ByteByteGo): ranh giới hệ thống rõ, mũi tên không cắt chéo, đủ 4 định dạng và đã được xem lại bằng mắt trước khi giao.

## Thuật ngữ

Mỗi khái niệm chỉ dùng một tên, trong cả tài liệu lẫn tên tệp.

| Thuật ngữ | Tên trong tệp | Nghĩa |
|---|---|---|
| **Tổng thể** (Overview) | `overview` | Các khối lớn của hệ thống, cho lãnh đạo, khách hàng, slide |
| **Chi tiết** (Detail) | `detail` | Dịch vụ, cổng, giao thức, kho dữ liệu, cho đội kỹ thuật |
| **Trước / Sau** (Before / After) | `before`, `after` | Hai sơ đồ Chi tiết của cùng hệ thống, có đánh dấu điểm khác |
| **Bản gửi ngoài** (Share copy) | `share/` | Bản đứng độc lập, đã bỏ thông tin nội bộ |
| **Thành phần nội bộ** | — | Mã và dữ liệu của dự án, kể cả khi đặt trên hạ tầng thuê (máy chủ, cơ sở dữ liệu, kho tệp), và phần mềm nguồn mở tự cài |
| **Dịch vụ bên ngoài** | — | Phần do bên khác vận hành, dự án chỉ gọi tới. Nền tảng chạy hộ mã của dự án (ví dụ dịch vụ chạy tác vụ nền) là khung nét đứt, bên trong là khung nét liền chứa mã của dự án |

## Cấu trúc thư mục

Mặc định đặt ở `docs/architecture/`. Chỉ tạo phần được yêu cầu.

```text
docs/architecture/
├── README.md                          # Trang mở đầu, GitHub/GitLab tự hiển thị
├── index.html                         # Trang chọn sơ đồ, chỉ tạo khi có từ 2 sơ đồ
├── overview/
│   └── overview.<lang>.{svg,png,gif,html}
├── detail/                            # Khi chỉ vẽ một hệ thống
│   └── detail.<lang>.{svg,png,gif,html}
├── comparison/                        # Thay cho detail/ khi so sánh
│   ├── before.<lang>.{svg,png,gif,html}
│   └── after.<lang>.{svg,png,gif,html}
└── share/                             # Chỉ tạo khi cần gửi ra ngoài
    └── <project-slug>-architecture.<lang>.{svg,png,gif,html}
```

- **Tên tệp và thư mục**: tiếng Anh, chữ thường, không dấu, nối bằng `-`, không đánh số thứ tự.
- **`<lang>`**: mã ngôn ngữ (`vi`, `en`, `ja`...). Luôn ghi, kể cả khi chỉ có một ngôn ngữ, để thêm ngôn ngữ sau không phải đổi tên tệp cũ.
- **`<project-slug>`**: tên dự án viết thường, ví dụ `order-hub`.
- **Dự án đã có quy ước riêng** về nơi đặt tài liệu hoặc tên tệp thì theo quy ước đó. Không đổi tên bộ sơ đồ có sẵn chỉ để khớp skill này, vì sẽ làm hỏng liên kết cũ.

## Quy tắc bắt buộc

1. **Ký hiệu khớp với ô chú giải**
   - Mọi sơ đồ đều có ô chú giải, kể cả Tổng thể.
   - Khung nét liền là thành phần nội bộ. Khung nét đứt chỉ dành cho dịch vụ bên ngoài, không dùng để trang trí.
   - Mũi tên luồng cũng là nét đứt (để chạy hiệu ứng), nên chú giải phải có dòng riêng cho mũi tên.
2. **Nội dung đúng người xem**
   - Tổng thể: không ghi cổng, tên nhánh Git, đường dẫn API.
   - Chi tiết: ghi cổng và giao thức. Tên nhánh, commit đặt trong `README.md`, chỉ đưa lên hình khi cần phân biệt Trước/Sau.
   - Bản gửi ngoài: bỏ cổng, tên nhánh, màu so sánh và mọi liên kết ra ngoài thư mục `share/`. Bản nào gửi ngoài là do người nhận, không phải do ngôn ngữ: bản tiếng Việt cũng có thể cần.
   - Mọi sơ đồ: không ghi mật khẩu, khóa, tài khoản, địa chỉ IP hoặc tên máy chủ thật. Tên khách hàng chỉ ghi khi người yêu cầu đồng ý.
3. **Đủ kết nối, không kéo dây cắt ngang hình**
   - Đối chiếu từng khối với kho dữ liệu nó dùng. Ví dụ dịch vụ có nhận tệp tải lên thì phải có mũi tên tới nơi lưu tệp.
   - Khối gọi tới kho dữ liệu hoặc dịch vụ ở góc đối diện: gắn biểu tượng nhỏ hoặc ghi một dòng ngay trong khối thay cho đường kéo dài, và liệt kê các lời gọi không vẽ này trong `README.md`.
4. **Mũi tên vuông góc, gọn**
   - Chừa `45–60px` giữa hai khối có mũi tên nối nhau.
   - Các đường chữ L cùng tới một đích đi lồng nhau, lệch cả `x` lẫn `y`, không cắt qua đầu mũi tên khác.
   - Mũi tên đi xuống khung có nhãn ở đỉnh thì dừng trước nhãn hoặc đi lệch ra ngoài nhãn.
5. **Đúng với mã nguồn và cách gọi của dự án**
   - Xem mã nguồn thật, kể cả phần chưa commit, trước khi ghi "thiếu" hoặc "chưa có".
   - Viết tên sản phẩm đúng như giao diện hoặc tài liệu chính thức của dự án. Định danh kỹ thuật (tên dịch vụ, kho dữ liệu, nhánh) giữ nguyên như trong mã.
   - Lấy từ ngữ từ giao diện hoặc tệp ngôn ngữ của dự án. Chưa có thì chốt một danh sách từ với người yêu cầu và dùng thống nhất ở mọi sơ đồ.
   - Không viết tắt khi người ngoài dự án không hiểu.
6. **Giữ bản sửa tay**
   - Tệp trên đĩa là bản gốc. Không chạy lại script sinh cũ đè lên tệp đã được người hoặc agent khác sửa.
   - `.svg` là gốc, `.html` nhúng bản sao của nó. Sửa `.svg` thì xuất lại ảnh và chạy lại `build_pages.mjs`. Nếu hai bên đã lệch nhau, so nội dung trước rồi mới chọn, đừng mặc định bên nào đúng.
   - Trang HTML làm tay thì script bỏ qua (`SKIP`). Tự cập nhật phần `<svg>` trong trang đó, không xóa trang để script tạo lại khi chưa hỏi.

## Quy trình

1. **Chốt phạm vi**: người xem, loại sơ đồ (Tổng thể, Chi tiết, Trước/Sau), ngôn ngữ, có cần bản gửi ngoài không, tên sản phẩm. Tự tìm trong dự án trước, chỉ hỏi phần không suy ra được.
2. **Thu thập**: đọc mã nguồn, tệp triển khai (Docker Compose, Helm, Terraform...), cấu trúc dữ liệu và cấu hình dịch vụ ngoài. Ghi lại nhánh, commit và ngày xem.
3. **Dựng SVG** theo màu, lưới và mẫu trong [REFERENCE.md](REFERENCE.md). Mỗi tệp có `<title>` (tên sơ đồ) và `<desc>` (một hai câu tóm tắt), mỗi mũi tên có class `flow-line`: các script dựa vào những phần này.
4. **Kiểm bằng máy**, sửa đến khi không còn dòng nào phải xem, hoặc mỗi dòng còn lại đều có chủ ý:

   ```text
   node "<skill-dir>/scripts/check_diagrams.mjs" overview.vi.svg overview.en.svg
   ```

5. **Xuất PNG và GIF** cho mọi tệp `.svg`:

   ```text
   node "<skill-dir>/scripts/render_diagrams.mjs" overview.vi.svg overview.en.svg
   ```

6. **Tạo trang HTML** sau khi đã có ảnh. Thêm `--index` khi có từ 2 sơ đồ:

   ```text
   node "<skill-dir>/scripts/build_pages.mjs" overview/overview.vi.svg detail/detail.vi.svg --index=.
   ```

   Sau đó viết các luồng nghiệp vụ chính vào phần cuối trang Chi tiết. Lần chạy sau script giữ nguyên phần này.
7. **Xem lại bằng mắt**: mở từng tệp `.png` bằng công cụ xem ảnh, phóng to từng vùng, tìm chữ chạm nhau, bố cục lệch, thiếu mũi tên, lỗi chính tả. Bước 4 không thay được bước này. Sửa `.svg` rồi làm lại từ bước 4.
8. **Viết `README.md`** theo khung ở [REFERENCE.md, mục 5](REFERENCE.md#5-khung-readmemd).

Cần có Node 22 trở lên, Chrome hoặc Edge, và Python (gọi được bằng lệnh `python`) có Pillow. Tùy chọn và cách đọc kết quả nằm ở [REFERENCE.md, mục 6](REFERENCE.md#6-các-script-đi-kèm).

## Kiểm trước khi giao

- [ ] Mọi sơ đồ có ô chú giải, khung nét đứt chỉ ở dịch vụ bên ngoài
- [ ] Tổng thể không có cổng, nhánh, đường dẫn API
- [ ] Không có khóa, tài khoản, địa chỉ máy chủ thật ở bất kỳ sơ đồ nào
- [ ] Bản gửi ngoài mở được khi chép riêng thư mục `share/` sang chỗ khác
- [ ] `check_diagrams.mjs` không báo gì, hoặc mỗi dòng còn lại đều có chủ ý (chữ tràn, mũi tên cắt nhau, các ngôn ngữ lệch số khối)
- [ ] Đã mở từng `.png` và xem bằng mắt
- [ ] Đủ 4 định dạng cho từng sơ đồ, và `build_pages.mjs ... --check` không báo `OLD` hay `NONE`
- [ ] Mọi liên kết trong `README.md` và `index.html` đều mở được
