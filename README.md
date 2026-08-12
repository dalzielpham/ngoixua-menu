# Menu Cơm Niêu Ngói Xưa — bản web tĩnh

Thực đơn dạng site tĩnh, deploy trên Vercel. Không dùng PDF.js, không flipbook —
chỉ là ảnh WebP responsive tải lười.

Địa chỉ: LK 01-02, Lô 07 Hồng Tiến, Long Biên, Hà Nội
Hotline: 0913 597 236 · Messenger: m.me/363600883502992

## Cấu trúc

```
index.html         ← sinh tự động bởi build.py, KHÔNG sửa tay
build.py           ← ảnh gốc (hoặc PDF) → WebP + sinh index.html
sections.json      ← bản đồ "số trang → tên chương"
source/            ← ảnh gốc CNNX-*.png
pages/w800/*.webp  ← bản cho điện thoại
pages/w1400/*.webp ← bản cho desktop / màn retina
vercel.json        ← cache header
```

## Các trang đã bị loại

Khai báo trong `SKIP_NAMES` ở đầu build.py:

- `CNNX.png` — trùng với CNNX-01 nhưng chỉ nửa độ phân giải
- `CNNX-02.png` — mặt trong bìa, để trống
- `CNNX-23.png` — trang trắng trước bìa sau

Muốn bỏ thêm trang nào, thêm tên file vào `SKIP_NAMES` rồi chạy lại build.

## Cập nhật menu

1. Thay ảnh trong `source/`.
2. Nếu thứ tự chương đổi, sửa `sections.json` (số trang tính SAU khi đã loại).
3. Chạy:

```bash
pip install Pillow
python3 build.py
git add -A && git commit -m "update menu" && git push
```

Vercel tự deploy sau khi push.

## Deploy lần đầu

Vào github.com → New repository → tên `ngoixua-menu` → Public → Create.
Bấm "uploading an existing file", kéo thả toàn bộ nội dung thư mục này
(không kéo cả thư mục), rồi Commit changes.

Sang vercel.com → Add New → Project → Import repo.
Framework Preset: **Other**. Build Command và Output Directory để trống.

## Ghi chú kỹ thuật

- Ảnh gốc PNG có hàng pixel cuối bán trong suốt (lỗi export). `CROP_BOTTOM_PX = 1`
  cắt bỏ hàng này, tránh viền trắng mờ ở đáy mỗi trang.
- Ảnh trong `pages/` cache 1 năm `immutable`. Khi đổi menu lớn, đổi tên thư mục
  thành `pages-v2/` để chắc chắn khách không thấy bản cũ.
