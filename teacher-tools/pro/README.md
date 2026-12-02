# Công cụ giáo viên — bản Pro

- `tests/e2e_auth.sh`: đăng nhập từng vai trò và thử mở mọi khu vực (in ra bảng quyền).
  Cần app đang chạy ở cổng 3100: `cd ../../qr-exam-pro/apps/web && pnpm build && PORT=3100 pnpm start`
- Dữ liệu demo nạp bằng `pnpm db:seed` trong `qr-exam-pro` (đọc `datasets/pro`).
