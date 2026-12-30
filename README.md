# My Skills

Các skill dùng chung cho Claude Code và những công cụ đọc được định dạng `SKILL.md`. Không gắn với dự án nào.

| Skill | Làm gì | Cần có |
|---|---|---|
| [test-report](skills/test-report/SKILL.md) | Báo cáo kết quả kiểm thử kèm bằng chứng: HTML, PDF, bảng testcase Excel, ảnh màn hình, nhật ký và kết quả test tự động từ JUnit XML | Python 3.9+, `openpyxl`; Chrome, Chromium hoặc Edge để xuất PDF; `Pillow` và `pypdfium2` để xem lại ảnh và trang PDF |
| [architecture-diagrams](skills/architecture-diagrams/SKILL.md) | Sơ đồ kiến trúc hệ thống: tổng thể, chi tiết, so sánh Trước/Sau, xuất SVG, PNG, GIF và HTML xem offline | Node 22+, Chrome hoặc Edge; Python và `Pillow` để xuất GIF |

## Cài đặt

Tải kho về:

```bash
git clone https://github.com/ThangLuuQuoc/myskills.git
cd myskills
```

**Dùng cho mọi dự án trên máy**

```bash
mkdir -p ~/.claude/skills
cp -r skills/* ~/.claude/skills/
```

Trên Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse -Force skills\* "$HOME\.claude\skills\"
```

**Dùng cho một dự án**: chép thư mục của skill vào `.claude/skills/` trong dự án đó.

Thư viện Python:

```bash
pip install openpyxl Pillow pypdfium2
```

## Cách dùng

Gọi thẳng bằng `/test-report` hoặc `/architecture-diagrams`, hoặc nói việc cần làm:

- "Gom ảnh và testcase đã chạy thành báo cáo kết quả test"
- "Cập nhật báo cáo test sau khi sửa lỗi"
- "Vẽ sơ đồ kiến trúc tổng thể của dự án này"
- "So sánh kiến trúc trước và sau"

## Cập nhật

Chạy `git pull` rồi chép lại như lúc cài.
