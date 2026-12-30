# Reference: màu, bố cục, trang HTML và README

Chi tiết cho skill `architecture-diagrams`. Các con số là điểm khởi đầu đã dùng tốt. Chỉnh theo nội dung của từng dự án, trừ những chỗ ghi "bắt buộc".

---

## 1. Màu và ký hiệu

| Loại khối | Nền (`fill`) | Viền (`stroke`, `1.8–2px`) | Kiểu viền | Ghi chú |
|---|---|---|---|---|
| **Nền hình** | `#FFFFFF`, lưới chấm `#CBD5E1` (`opacity: 0.4`) | — | — | Rõ khi in và chiếu slide |
| **Người dùng / kênh truy cập** | `#EEF2FF` | `#818CF8` | Nét liền | Nhãn tiêu đề `#6366F1` |
| **Gateway / Proxy / Load Balancer** | `#FFFBEB` | `#F59E0B` | Nét liền | |
| **Giao diện (web, mobile, widget)** | `#EDF6FF` | `#60A5FA` | Nét liền | Nhãn tiêu đề `#2563EB` |
| **Đăng nhập và phân quyền** | `#FFF0F3` | `#FB7185` | Nét liền | |
| **Dịch vụ xử lý chính (Core)** | `#E6F7FC` | `#38BDF8` | Nét liền | Nhóm con bên trong nền `#BAE6FD` |
| **Xử lý nền (Worker / Pipeline)** | `#ECFDF5` | `#2DD4BF` | Nét liền | Nối qua hình ống Message Broker (`#3B82F6` → `#93C5FD`) nếu có |
| **Tầng dữ liệu** | `#F1F5F9` | `#94A3B8` | Nét liền | Hình trụ: xanh dương cho CSDL quan hệ, đỏ cho cache, xanh ngọc cho vector/tìm kiếm, vàng cho kho tệp |
| **Dịch vụ bên ngoài** | `#F5F3FF` hoặc `#FFF1F2` | `#8B5CF6` hoặc `#F43F5E` | **Nét đứt `7 5`** | Bắt buộc: chỉ nhóm này dùng khung nét đứt |
| **Chỉ có ở bản Trước** | `#FFF7ED` | `#EA580C` | Nét liền | Chữ `#C2410C`, chỉ dùng khi so sánh |
| **Mới ở bản Sau** | `#ECFDF5` | `#059669` | Nét liền | Chữ `#047857`, chỉ dùng khi so sánh |

Màu so sánh gần với màu của Gateway và Worker, nên không dựa vào màu một mình: mỗi điểm khác biệt phải có thêm nhãn chữ (`Mới`, `Đã bỏ`, `Đã đổi`) và có dòng tương ứng trong ô chú giải. Nhờ vậy bản in đen trắng và người khó phân biệt màu vẫn đọc được.

---

## 2. Khung hình và bố cục

**Tổng thể**
- `viewBox="0 0 1200 1340"`, khung dọc cho slide và poster.
- Chữ nhỏ nhất `13px`, tiêu đề khối `16px` đậm.

**Chi tiết, Trước/Sau**
- `viewBox="0 0 1600 1450"`. Giữ chiều rộng, tăng chiều cao khi có thêm tầng như sao lưu hoặc giám sát.
- Trước và Sau dùng cùng chiều rộng, cùng vị trí cho các khối giống nhau, để đặt cạnh nhau là thấy điểm khác.
- Chia 4 cột theo chiều đi của yêu cầu, để mũi tên chủ yếu nằm ngang:

| Cột | `x` | Đặt gì ở đây |
|---|---|---|
| 1 | `32..272` | Giao diện và kênh truy cập |
| 2 | `296..608` | Dịch vụ dùng chung đứng trước phần xử lý, thường là đăng nhập và phân quyền |
| 3 | `636..1232` | Dịch vụ xử lý chính |
| 4 | `1288..1568` | Dịch vụ bên ngoài |

- Tầng xử lý nền và tầng dữ liệu nằm phía dưới cột 2 và cột 3.
- Đặt hai khối gọi nhau nhiều nhất ngang hàng, để mũi tên giữa chúng là một đoạn thẳng ngắn.
- Khoảng cách giữa hai khung cột có thể chỉ `24–28px`, nhưng khoảng cách giữa hai khối con có mũi tên nối nhau vẫn phải đủ `45–60px`.
- Hệ thống không hợp với 4 cột (ví dụ xử lý dữ liệu theo đường ống, hoặc nhiều dịch vụ ngang hàng) thì chia lại theo luồng chính của nó.

**Ô chú giải** (bắt buộc), đặt ở góc trống:

| Ký hiệu | Tiếng Việt | English |
|---|---|---|
| Khung nét liền | Thành phần nội bộ | Internal component |
| Khung nét đứt | Dịch vụ bên ngoài | External service |
| Mũi tên nét đứt | Luồng gọi / dữ liệu | Call / data flow |
| Khung cam có nhãn, chỉ khi so sánh | Chỉ có ở bản Trước | Before only |
| Khung xanh lá có nhãn, chỉ khi so sánh | Mới ở bản Sau | New in After |

---

## 3. Chữ trong hình

- Dùng phông có sẵn trên máy, không tải phông từ mạng:
  - Chữ thường: `'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Arial, sans-serif`
  - Mã và cổng: `'Cascadia Code', Consolas, 'Courier New', monospace`
- Phông khác nhau giữa các máy làm chữ rộng hẹp khác nhau. Chừa khoảng 10% bề rộng ô, và gửi kèm `.png` để người nhận luôn có bản hiển thị đúng.
- Chữ tiếng Việt có dấu hai tầng (`ấ`, `ể`, `ộ`, `ử`): giữ `line-height >= 18px` cho chữ `12.5–13px`.
- Bản dịch thường dài hơn hoặc ngắn hơn bản gốc. Xem lại chữ tràn ở từng ngôn ngữ, không chỉ ở bản đầu tiên.
- `check_diagrams.mjs` đo giúp chữ tràn và chữ sát đáy. Để khỏi phải sửa nhiều lần, tính chiều cao khối trước khi vẽ:

  ```text
  top_offset + N * row_height + (N - 1) * gap + bottom_padding <= card_height
  bottom_padding >= 14px
  ```

---

## 4. Hiệu ứng luồng và trang HTML

**Hiệu ứng luồng** nằm trong `<style>` của chính tệp `.svg`, để mở `.svg` hay `.html` đều chạy:

```css
.flow-line {
  stroke: #1E293B;
  stroke-width: 2;
  fill: none;
  stroke-dasharray: 7 5;            /* chu kỳ = 7 + 5 = 12 */
  animation: march 1.2s linear infinite;
}
@keyframes march {
  to { stroke-dashoffset: -24; }    /* phải là bội số của chu kỳ, nếu không sẽ bị giật */
}
.paused .flow-line {
  animation-play-state: paused !important;
}
```

Đổi `stroke-dasharray` thì đổi luôn `stroke-dashoffset`. Ví dụ `8 6` có chu kỳ 14, dùng `-28`.

**Trang HTML** do `build_pages.mjs` tạo và đã theo đúng các điểm dưới đây. Khi tự viết trang riêng cũng phải giữ các điểm này. Trang phải xem được khi không có mạng:
- Không dùng CDN, phông tải từ mạng hay thư viện ngoài.
- Nhúng nguyên khối `<svg>...</svg>` vào trang.
- Thanh công cụ dính ở đầu trang gồm nút tạm dừng/chạy hiệu ứng (bật tắt class `paused` trên `document.body`) và các nút tải `SVG`, `PNG`, `GIF` bằng đường dẫn cùng thư mục, ví dụ `href="after.vi.png" download`.
- Trang trong `share/` không có nút quay về trang ngoài thư mục đó.
- Khi một trang chứa từ hai `<svg>`, mọi `id` (`marker`, `filter`, `gradient`) phải có tiền tố riêng, ví dụ `before-arrow` và `after-arrow`. Trùng `id` làm hình sau lấy nhầm đầu mũi tên của hình trước.
- Dưới sơ đồ Chi tiết nên có 2–4 thẻ mô tả **luồng nghiệp vụ chính của dự án**, dạng danh sách đánh số. Chọn luồng theo dự án, ví dụ đăng nhập, đặt hàng và thanh toán, nạp và tìm kiếm tài liệu.

---

## 5. Khung `README.md`

Viết bằng ngôn ngữ chính của dự án. Cần thêm ngôn ngữ khác thì tạo `README.<lang>.md` và đặt liên kết ở đầu cả hai tệp. Bỏ mục không áp dụng.

```markdown
# Kiến trúc hệ thống <ProductName>

<Một hai câu: hệ thống làm gì, bộ tài liệu này dành cho ai.>

## Phiên bản được vẽ

| | Nhánh | Commit | Ngày xem | Ghi chú |
|---|---|---|---|---|
| Trước | | | | |
| Sau | | | | Có phần chưa commit hay không |

## Xem sơ đồ

| Sơ đồ | Dành cho | Tiếng Việt | English |
|---|---|---|---|
| Tổng thể | Lãnh đạo, khách hàng | [PNG](overview/overview.vi.png) · [HTML](overview/overview.vi.html) | [PNG](overview/overview.en.png) · [HTML](overview/overview.en.html) |

## Các thành phần

<Cây triển khai rút gọn bằng ký tự, đọc được ngay trong terminal hoặc GitHub/GitLab.>

## Luồng nghiệp vụ chính

<2–4 luồng, mỗi luồng là một danh sách đánh số.>

## So sánh Trước và Sau

| Khía cạnh | Trước | Sau | Tệp nên xem |
|---|---|---|---|

## Lưu ý khi chuyển từ Trước sang Sau

<Dịch vụ phải nâng cấp cùng lúc, biến môi trường mới hoặc đã đổi, dữ liệu cần chuyển đổi, chỗ không tương thích.>
```

Dự án chỉ có một phiên bản thì bỏ hai mục so sánh, và bảng phiên bản còn một dòng.

---

## 6. Các script đi kèm

| Script | Làm gì | Mã thoát khác 0 khi |
|---|---|---|
| `check_diagrams.mjs` | Tìm lỗi vẽ trong `.svg`, không sửa tệp nào | Có điểm cần xem |
| `render_diagrams.mjs` | Xuất `.png` và `.gif` cạnh tệp `.svg` | Không xuất được |
| `build_pages.mjs` | Tạo hoặc cập nhật `.html` cạnh tệp `.svg`, và `index.html` | Có trang bị bỏ qua, hoặc có trang cũ khi dùng `--check` |

Truyền tất cả tệp `.svg` trong một lệnh, nhanh hơn chạy từng tệp. Không tìm thấy trình duyệt thì đặt biến môi trường `CHROME_PATH`.

**`check_diagrams.mjs`** tìm: chữ rộng hơn ô, chữ sát đáy ô, chữ ra ngoài hình, hai chữ đè hoặc dính nhau, mũi tên đi qua chữ, hai mũi tên cắt nhau, và các ngôn ngữ của một sơ đồ lệch số khối, số mũi tên hoặc số chữ.
- Nhãn đặt trên mũi tên thì vẽ một ô nền riêng cho nhãn, sau mũi tên. Có ô nền che đường kẻ thì script không báo.
- Kết quả đo theo phông của máy đang chạy. Chữ vừa khít trên máy này vẫn có thể tràn trên máy khác, nên vẫn chừa 10% như mục 3.
- Script chỉ đo hình học. Nó không biết thiếu mũi tên, sai nội dung, sai chính tả hay bố cục lệch.

**`render_diagrams.mjs`**: `--scale=3` cho ảnh lớn hơn, `--no-gif` khi chỉ cần PNG (không cần Python). Cảnh báo `could not remove the temporary folder` không ảnh hưởng tới ảnh, chỉ cần xóa tay thư mục tạm được nêu tên.

**`build_pages.mjs`**: chạy sau khi xuất ảnh, vì trang chỉ có nút tải cho tệp đã tồn tại.
- `--index=<thư mục>` tạo thêm `index.html` ở thư mục đó, mỗi sơ đồ một thẻ. Truyền đủ mọi sơ đồ khi dùng tùy chọn này, vì thẻ được viết lại theo danh sách tệp truyền vào.
- `--check` không ghi gì, chỉ báo trang nào chưa có (`NONE`) hoặc cũ hơn `.svg` (`OLD`).
- Script chỉ thay phần nằm giữa `<!-- generated:... -->` và `<!-- /generated:... -->`. Mọi phần khác trong trang, kể cả luồng nghiệp vụ viết tay, được giữ nguyên.
- Trang không có các dấu này là trang làm tay: script báo `SKIP` và không đụng tới.
- Chữ trên nút có sẵn tiếng Việt và tiếng Anh, ngôn ngữ khác dùng tiếng Anh. Thêm ngôn ngữ ở bảng `WORDS` đầu script.
