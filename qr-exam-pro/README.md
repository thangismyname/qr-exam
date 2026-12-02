# QR Exam — Pro

Bản đầy đủ: nhiều vai trò, đăng nhập, PostgreSQL, MinIO, worker Python. Kế hoạch: `../docs/QR_EXAM_ADVANCED.md`.

## Chạy lần đầu

Cần: Docker Desktop (đang chạy), Node 20+, pnpm.

```bash
cd qr-exam-pro
pnpm install                      # cài thư viện + tạo Prisma Client
cp apps/web/.env.example apps/web/.env   # rồi điền AUTH_SECRET: openssl rand -base64 32
pnpm infra:up                     # bật PostgreSQL + MinIO
pnpm db:migrate                   # tạo bảng
pnpm db:seed                      # tài khoản demo + bucket MinIO
pnpm dev:web                      # http://localhost:3000
```

Tắt hạ tầng: `pnpm infra:down` (dữ liệu vẫn giữ trong Docker volume).

## Tài khoản demo (mật khẩu `matkhau123`)

| Vai trò | Email | Vào trang |
| --- | --- | --- |
| Quản trị | admin@example.com | /vi/admin |
| Ban ra đề | rade@example.com | /vi/author |
| Giám thị | gvcoithi01@example.com … gvcoithi04 | /vi/proctor |
| Cán bộ scan | scan@example.com | /vi/scan |
| Giáo viên chấm | gvcham01@example.com … gvcham04 | /vi/grading |
| Thí sinh | 070001@hs.example.com … 070030 | /vi/me |

Giáo viên và thí sinh lấy từ `../datasets/pro/`.

## Cấu trúc

```
qr-exam-pro/
├── apps/web/                    Next.js 16 (TypeScript, Tailwind)
│   ├── prisma/                  schema.prisma, migrations/, seed.ts
│   └── src/
│       ├── proxy.ts             Kiểm tra nhanh đăng nhập/quyền + chọn ngôn ngữ (Next 16: thay middleware)
│       ├── app/[locale]/        login, forbidden, admin, author, proctor, scan, grading, me,
│       │                        s/[token] (QR thí sinh), a/[token]/[page] (QR giấy thi)
│       ├── features/auth/       auth.ts (Auth.js), rbac.ts (vai trò → khu vực), session.ts (kiểm tra chắc chắn), actions.ts
│       ├── features/audit/      log.ts — nhật ký thao tác
│       ├── components/          AppShell, SectionPage, LocaleSwitch
│       ├── lib/                 prisma, s3 (MinIO), qr, tokens (token + mã phách)
│       ├── i18n/                routing, request, navigation, messages/vi.json + en.json
│       └── generated/prisma/    Prisma Client (tự sinh, không sửa)
├── apps/worker/                 Python xử lý scan (Sprint 4)
└── infra/docker-compose.yml     PostgreSQL 16 + MinIO
```

## Phân quyền

Hai lớp: `proxy.ts` kiểm tra nhanh bằng cookie (chuyển về đăng nhập / "Không có quyền"),
rồi mỗi trang gọi `requireSection()` đọc lại database (tài khoản bị khoá hay đổi vai trò có hiệu lực ngay).
Giáo viên chấm chỉ vào được `/grading` để giữ chấm giấu tên.

## Tiến độ

- [x] Sprint 1 — Nền tảng: monorepo, Docker, Prisma, đăng nhập, phân quyền 6 vai trò, đa ngôn ngữ vi/en, nhật ký
- [ ] Sprint 2 — Kỳ thi/ca/phòng, nhập thí sinh, QR thí sinh, in + kích hoạt giấy thi
- [ ] Sprint 3 — Giám thị: quét QR điểm danh, sự cố, thu bài
- [ ] Sprint 4 — Scan + worker: tách PDF, đọc QR, gom trang, mã phách, che QR
- [ ] Sprint 5 — Chấm giấu tên (giáo viên nhập điểm trắc nghiệm + tự luận)
- [ ] Sprint 6 — Công bố, phúc khảo
