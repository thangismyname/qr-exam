# QR Exam — Pipeline build dự án (bản cơ bản / MVP)

> Hệ thống tổ chức thi & chấm thi xoay quanh 2 mã QR:
> - **QR thí sinh**: tĩnh, đóng bằng mộc/sticker, dùng lâu dài.
> - **QR giấy thi**: in sẵn ở trạng thái **chưa kích hoạt**, ban ra đề nạp thông tin kỳ thi/ca/phòng sau.
>
> Đề thi là tờ riêng (không QR). Thí sinh **tô mã đề** trên giấy thi, worker đọc bằng OMR.
> Không rọc/ghép phách thủ công: hệ thống sinh **mã phách ngẫu nhiên** khi ghép 2 QR và **che cả 2 QR** trên ảnh chấm.
>
> Môi trường: macOS (Apple Silicon M1). Kiến trúc: monorepo, feature-based.

> **Cập nhật khi build (12/2026)** — khác với bản kế hoạch bên dưới:
> - Next.js 16: `middleware.ts` đổi thành `src/proxy.ts`; Prisma 7: cần `prisma.config.ts` + `@prisma/adapter-pg`, client sinh vào `src/generated/prisma`.
> - **Không đọc ô tô (OMR)**: học sinh viết mã đề, giáo viên nhập điểm trắc nghiệm. Đã bỏ `vision/omr.py`.
> - QR giấy thi có số trang: `/a/<token>/<trang>` (giấy thi 4 trang như bản basic).
> - MinIO bucket do `pnpm db:seed` tạo (image `minio/mc` không còn).
> - Hướng dẫn chạy và tiến độ: `qr-exam-pro/README.md`.

---

## 0. Tổng quan

### 0.1 Kiến trúc

```
┌──────────────┐   quét QR / đăng nhập   ┌──────────────────────────┐
│  Điện thoại  │ ──────────────────────▶ │  apps/web (Next.js)      │
│  Tablet / PC │ ◀────────────────────── │  UI + API + Auth + RBAC  │
└──────────────┘                         └──────────┬───────────────┘
                                                    │ Prisma
                          ┌─────────────────────────┼──────────────────┐
                          ▼                         ▼                  ▼
                   ┌────────────┐           ┌──────────────┐    ┌────────────┐
                   │ PostgreSQL │◀─ jobs ──▶│ apps/worker  │───▶│ MinIO (S3) │
                   │ (dữ liệu + │  (poll)   │ Python: QR,  │    │ PDF, ảnh   │
                   │ hàng đợi)  │           │ OMR, OpenCV  │    │ trang/câu  │
                   └────────────┘           └──────────────┘    └────────────┘
```

| Thành phần | Công nghệ | Vai trò |
| --- | --- | --- |
| Web + API | Next.js 15 (App Router), TypeScript, Tailwind | Giao diện, API route, server actions |
| ORM | Prisma | Schema + migration PostgreSQL |
| Auth | Auth.js (NextAuth v5), credentials | Đăng nhập, session, role |
| i18n | next-intl | Key-based, file locale riêng `vi.json`, `en.json` |
| DB | PostgreSQL 16 | Dữ liệu + bảng `Job` làm hàng đợi |
| Storage | MinIO (S3-compatible) | PDF gốc, ảnh trang, ảnh đã che, ảnh câu |
| Worker | Python 3.12, PyMuPDF, OpenCV, zxing-cpp | Tách trang, đọc QR, đọc ô tô mã đề, nắn, che, cắt câu |
| Sinh QR | `qrcode` (npm) | QR mức sửa lỗi H |
| In giấy thi | `pdf-lib` (npm) | Chèn QR + số thứ tự in vào mẫu giấy thi |

### 0.2 Luồng nghiệp vụ đã chốt

```
1. Chuẩn bị     : import thí sinh → cấp QR thí sinh (tĩnh) → ra đề, khai báo mã đề + rubric
2. In giấy thi  : sinh lô token trống + số thứ tự in → in hàng loạt (CHƯA KÍCH HOẠT)
3. Kích hoạt    : ban ra đề quét tờ đầu + tờ cuối của xấp → gán kỳ thi/ca/phòng cho cả dải
4. Coi thi      : quét QR thí sinh (ảnh để đối chiếu) → phát đề + giấy thi → đóng mộc + tô mã đề
                  → ghi sự cố → quét thu bài → biên bản
5. Scan         : PDF túi bài → worker đọc 2 QR + OMR mã đề → ghép bài
                  → sinh MÃ PHÁCH NGẪU NHIÊN → che 2 QR → cắt câu → hàng đợi ngoại lệ
6. Chấm         : giáo viên chỉ thấy mã phách + ảnh đã che; chấm theo câu/bài, rubric, annotation
7. Công bố      : hệ thống tự nối phách ↔ thí sinh (ghi log) → thí sinh xem → phúc khảo (GV khác)
```

### 0.3 Ai biết gì

| Vai trò | Biết | Không biết |
| --- | --- | --- |
| Giám thị | Thí sinh nào cầm tờ nào (tại phòng) | Mã phách, ảnh scan, điểm |
| Giáo viên chấm | Mã phách + bài làm đã che QR | Thí sinh là ai, tờ thuộc phòng nào |
| Thí sinh | Bài + điểm của mình sau công bố | Phách của người khác |
| Hệ thống / Quản trị | Toàn bộ chuỗi, nối phách khi công bố (ghi log) | — |

---

## 1. Chuẩn bị môi trường

```bash
# 1.1 Homebrew packages
brew install node@20 pnpm python@3.12 git

# 1.2 Docker cho M1 (chọn 1)
brew install --cask orbstack
# hoặc: brew install --cask docker

# 1.3 Kiểm tra
node -v && pnpm -v && python3.12 --version && docker -v
```

---

## 2. Khởi tạo monorepo

```bash
mkdir qr-exam && cd qr-exam
git init
pnpm init
mkdir -p apps infra docs
```

`pnpm-workspace.yaml`:

```yaml
packages:
  - "apps/*"
```

### 2.1 Hạ tầng local (Postgres + MinIO)

`infra/docker-compose.yml`:

```yaml
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_USER: qrexam
      POSTGRES_PASSWORD: qrexam
      POSTGRES_DB: qrexam
    ports: ["5432:5432"]
    volumes: [db:/var/lib/postgresql/data]

  minio:
    image: minio/minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: minio
      MINIO_ROOT_PASSWORD: minio12345
    ports: ["9000:9000", "9001:9001"]
    volumes: [minio:/data]

volumes:
  db:
  minio:
```

```bash
docker compose -f infra/docker-compose.yml up -d
# MinIO console: http://localhost:9001  → tạo bucket "qr-exam"
```

---

## 3. App web (Next.js)

```bash
cd apps
pnpm create next-app@latest web --ts --tailwind --app --src-dir --eslint --import-alias "@/*"
cd web
pnpm add prisma @prisma/client next-auth@beta bcryptjs zod next-intl \
         qrcode pdf-lib @aws-sdk/client-s3 @aws-sdk/s3-request-presigner
pnpm add -D @types/bcryptjs @types/qrcode
npx prisma init
```

`apps/web/.env`:

```env
DATABASE_URL="postgresql://qrexam:qrexam@localhost:5432/qrexam"
AUTH_SECRET="<chạy: openssl rand -base64 32>"
APP_URL="http://localhost:3000"
S3_ENDPOINT="http://localhost:9000"
S3_BUCKET="qr-exam"
S3_ACCESS_KEY="minio"
S3_SECRET_KEY="minio12345"
```

### 3.1 Cấu trúc thư mục (feature-based)

```
apps/web/src/
├── app/
│   └── [locale]/
│       ├── (auth)/login/page.tsx
│       ├── s/[token]/page.tsx        # quét QR thí sinh
│       ├── a/[token]/page.tsx        # quét QR giấy thi (answer sheet)
│       ├── admin/...                 # kỳ thi, ca, phòng, import, công bố
│       ├── author/...                # ra đề, mã đề, rubric, kích hoạt giấy thi
│       ├── proctor/...               # giám thị: điểm danh, sự cố, thu bài
│       ├── scan/...                  # upload PDF, hàng đợi ngoại lệ
│       ├── grading/...               # chấm ẩn danh
│       └── me/...                    # thí sinh xem bài, phúc khảo
├── features/
│   ├── auth/            # session, rbac.ts, guards
│   ├── exams/           # kỳ thi, ca, phòng, mã đề, câu hỏi, rubric
│   ├── candidates/      # thí sinh, import CSV, QR thí sinh, thu hồi token
│   ├── answer-sheets/   # sinh lô token, in PDF, kích hoạt theo dải
│   ├── proctoring/      # điểm danh, sự cố, thu bài, biên bản
│   ├── scanning/        # upload PDF, tạo job, ngoại lệ
│   ├── grading/         # phiên chấm, rubric, annotation, chốt điểm
│   ├── results/         # nối phách, công bố, phúc khảo
│   └── audit/           # ghi audit log
│   (mỗi feature: components/ actions/ services/ schemas/ types.ts)
├── lib/                 # prisma.ts, s3.ts, qr.ts, tokens.ts
└── i18n/
    ├── request.ts
    └── messages/
        ├── vi.json
        └── en.json
```

### 3.2 Prisma schema cốt lõi

`apps/web/prisma/schema.prisma`:

```prisma
generator client { provider = "prisma-client-js" }
datasource db { provider = "postgresql"; url = env("DATABASE_URL") }

enum Role { ADMIN AUTHOR PROCTOR SCANNER GRADER STUDENT }

enum SheetStatus {
  INACTIVE     // in xong, chưa kích hoạt
  ACTIVATED    // đã gán kỳ thi/ca/phòng
  COLLECTED    // đã quét thu tại phòng
  SCANNED
  EXCEPTION
  VOID         // hỏng / in lỗi / bị thay
}

enum SubmissionStatus {
  INCOMPLETE READY_TO_GRADE GRADING REVIEW LOCKED MATCHED PUBLISHED APPEAL ARCHIVED
}

model User {
  id           String   @id @default(cuid())
  email        String   @unique
  passwordHash String
  name         String
  role         Role
  candidate    Candidate?
  createdAt    DateTime @default(now())
}

model Candidate {
  id          String  @id @default(cuid())
  userId      String  @unique
  user        User    @relation(fields: [userId], references: [id])
  studentNo   String  @unique          // số báo danh / MSSV
  photoKey    String?                  // ảnh chân dung (đối chiếu khi điểm danh)
  qrToken     String  @unique          // QR TĨNH
  qrRevoked   Boolean @default(false)
  enrollments Enrollment[]
  submissions Submission[]
}

model Exam {
  id        String   @id @default(cuid())
  name      String
  subject   String
  sessions  ExamSession[]
  versions  ExamVersion[]
}

model ExamSession {
  id       String   @id @default(cuid())
  examId   String
  exam     Exam     @relation(fields: [examId], references: [id])
  startsAt DateTime
  rooms    Room[]
}

model Room {
  id          String  @id @default(cuid())
  sessionId   String
  session     ExamSession @relation(fields: [sessionId], references: [id])
  name        String
  proctorIds  String[]
  enrollments Enrollment[]
  sheets      AnswerSheet[]
}

model Enrollment {
  id          String    @id @default(cuid())
  roomId      String
  room        Room      @relation(fields: [roomId], references: [id])
  candidateId String
  candidate   Candidate @relation(fields: [candidateId], references: [id])
  checkedInAt DateTime?
  absent      Boolean   @default(false)
  @@unique([roomId, candidateId])
}

model ExamVersion {     // mã đề (đề in riêng, không QR)
  id        String   @id @default(cuid())
  examId    String
  exam      Exam     @relation(fields: [examId], references: [id])
  code      String                     // "101", "102" — khớp với ô tô OMR
  fileKey   String
  pageCount Int                        // số trang giấy thi cần cho mã đề này
  questions Question[]
  graderIds String[]
  @@unique([examId, code])
}

model Question {
  id        String @id @default(cuid())
  versionId String
  version   ExamVersion @relation(fields: [versionId], references: [id])
  order     Int
  maxScore  Float
  rubric    Json                        // [{label, score}]
  page      Int                         // trang giấy thi
  region    Json                        // {x,y,w,h} tỉ lệ 0..1
}

model PrintBatch {      // 1 lô in giấy thi
  id        String   @id @default(cuid())
  fromSerial Int
  toSerial   Int
  createdBy String
  createdAt DateTime @default(now())
}

model AnswerSheet {     // 1 tờ giấy thi = 1 QR
  id           String      @id @default(cuid())
  token        String      @unique
  serial       Int         @unique      // số thứ tự in, vd #000123
  printBatchId String
  status       SheetStatus @default(INACTIVE)
  roomId       String?                  // null khi chưa kích hoạt
  room         Room?       @relation(fields: [roomId], references: [id])
  activatedBy  String?
  activatedAt  DateTime?
  candidateId  String?                  // ghép cặp sớm tại phòng (tuỳ chọn)
  collectedAt  DateTime?
  @@index([status, roomId])
}

model Submission {      // bài thi = (thí sinh, kỳ thi)
  id          String   @id @default(cuid())
  candidateId String
  candidate   Candidate @relation(fields: [candidateId], references: [id])
  examId      String
  versionId   String?                   // từ OMR mã đề
  status      SubmissionStatus @default(INCOMPLETE)
  pages       Page[]
  scores      Score[]
  anon        AnonCode?
  @@unique([candidateId, examId])
}

model AnonCode {        // BẢNG PHÁCH — chỉ server/ADMIN đọc, mọi truy cập ghi log
  id           String     @id @default(cuid())
  code         String     @unique       // ngẫu nhiên, KHÔNG hash từ token
  submissionId String     @unique
  submission   Submission @relation(fields: [submissionId], references: [id])
  createdAt    DateTime   @default(now())
}

model Page {
  id            String @id @default(cuid())
  submissionId  String
  submission    Submission @relation(fields: [submissionId], references: [id])
  sheetId       String @unique
  pageNo        Int
  rawKey        String       // ảnh gốc (chỉ ADMIN/SCANNER)
  maskedKey     String       // ảnh đã che 2 QR (cho GRADER)
  omrVersion    String?      // mã đề đọc được trên trang này
}

model Score {           // lưu theo phiên bản, không ghi đè
  id           String   @id @default(cuid())
  submissionId String
  submission   Submission @relation(fields: [submissionId], references: [id])
  questionId   String
  graderId     String
  round        Int      @default(1)   // 1, 2, thẩm định (3), phúc khảo (4)
  value        Float
  annotation   Json?
  createdAt    DateTime @default(now())
}

model ScanBatch {
  id        String   @id @default(cuid())
  roomId    String
  fileKey   String
  sha256    String
  createdAt DateTime @default(now())
}

model Job {
  id        String   @id @default(cuid())
  type      String                     // "split_pdf" | "process_page"
  payload   Json
  status    String   @default("queued") // queued|running|done|failed
  attempts  Int      @default(0)
  error     String?
  createdAt DateTime @default(now())
  @@index([status, createdAt])
}

model ScanException {
  id        String   @id @default(cuid())
  batchId   String
  pageIndex Int
  imageKey  String
  reason    String
  // NO_CANDIDATE_QR | NO_SHEET_QR | OMR_INVALID | OMR_MISMATCH
  // DUPLICATE | SHEET_NOT_COLLECTED | SHEET_VOID | WRONG_ROOM | MISSING_PAGE
  resolved  Boolean  @default(false)
}

model Incident {
  id          String   @id @default(cuid())
  roomId      String
  candidateId String?
  type        String
  note        String?
  photoKey    String?
  createdBy   String
  createdAt   DateTime @default(now())
}

model AuditLog {        // append-only
  id        BigInt   @id @default(autoincrement())
  actorId   String?
  action    String
  target    String
  meta      Json?
  ip        String?
  createdAt DateTime @default(now())
}
```

```bash
npx prisma migrate dev --name init
npx prisma generate
```

### 3.3 Token & QR

```ts
// src/lib/tokens.ts — token ngẫu nhiên 128 bit, URL-safe
import { randomBytes } from "crypto";
export const newToken = () => randomBytes(16).toString("base64url"); // 22 ký tự

// mã phách: ngẫu nhiên, dễ đọc (bỏ 0/O/1/I), KHÔNG suy ra từ token
const ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
export const newAnonCode = () => {
  const b = randomBytes(8);
  const s = Array.from(b, (x) => ALPHA[x % ALPHA.length]).join("");
  return `${s.slice(0, 4)}-${s.slice(4)}`; // vd K7Q2-M9XD
};
```

```ts
// src/lib/qr.ts — QR chỉ chứa URL, mức sửa lỗi H
import QRCode from "qrcode";
export const candidateUrl = (t: string) => `${process.env.APP_URL}/s/${t}`;
export const sheetUrl     = (t: string) => `${process.env.APP_URL}/a/${t}`;
export const qrPng = (url: string) =>
  QRCode.toBuffer(url, { errorCorrectionLevel: "H", margin: 2, scale: 8 });
```

### 3.4 Mẫu giấy thi (cố định cho mọi kỳ thi)

```
┌───────────────────────────────────────────────┐
│ ■                                           ■ │  ← 4 dấu căn góc (nắn ảnh)
│ ┌────────┐   Ô TÔ MÃ ĐỀ          ┌────────┐   │
│ │ ĐÓNG   │   [0][0][0]           │ QR     │   │
│ │ MỘC QR │   [1][1][1]           │ GIẤY   │   │
│ │ THÍ    │    ...                │ THI    │   │
│ │ SINH   │   [9][9][9]           └────────┘   │
│ └────────┘                        #000123     │  ← số thứ tự in
│ ─────────────────────────────────────────────│
│                 VÙNG LÀM BÀI                  │
│ ■                                           ■ │
└───────────────────────────────────────────────┘
```

Lưu toạ độ các vùng (tỉ lệ 0..1) trong `apps/worker/layout.json`, dùng chung cho worker.

### 3.5 Sinh lô & kích hoạt giấy thi (`features/answer-sheets`)

**In lô (chưa kích hoạt):**
1. Tạo `PrintBatch` với dải serial `[from, to]`.
2. Mỗi serial → `AnswerSheet { token: newToken(), serial, status: INACTIVE }`.
3. `pdf-lib`: mở mẫu giấy thi, chèn QR (`/a/<token>`) + `#serial` → xuất PDF in.

**Kích hoạt theo dải (ban ra đề):**
```ts
// actions/activate-range.ts (giả mã)
// input: tokenĐầu, tokenCuối, roomId
// 1. tra serial của 2 token → [lo, hi]
// 2. kiểm tra:
//    - mọi tờ trong dải đang INACTIVE (không tờ nào thuộc phòng khác)
//    - (hi - lo + 1) >= số thí sinh của phòng
//    - chưa tới giờ phát đề của ca
// 3. transaction: UPDATE AnswerSheet SET status=ACTIVATED, roomId, activatedBy, activatedAt
//                 WHERE serial BETWEEN lo AND hi
// 4. AuditLog("sheet.activate", {roomId, lo, hi})
```

### 3.6 RBAC khi mở link QR (`features/auth/rbac.ts`)

Kiểm tra ở server, theo thứ tự:

1. Chưa đăng nhập → redirect `/login?next=...`.
2. Token tồn tại, chưa thu hồi; giấy thi `INACTIVE` → chỉ hiện "Mã chưa kích hoạt" (trừ AUTHOR đang kích hoạt).
3. Theo `role`:

| Người quét | `/s/<token>` (thí sinh) | `/a/<token>` (giấy thi) |
| --- | --- | --- |
| STUDENT chính chủ | Hồ sơ, lịch sử, bài đã công bố | Bài của mình (sau công bố) |
| STUDENT khác | 403 | 403 |
| PROCTOR (đúng ca/phòng) | Ảnh, tên, SBD, điểm danh, sự cố | Phòng, ca, trạng thái; ghép cặp, thu bài, huỷ tờ |
| AUTHOR | 403 | Kích hoạt dải (trước giờ phát đề) |
| GRADER | Chỉ "Mã hợp lệ" | Chỉ "Mã hợp lệ" |
| ADMIN | Toàn bộ | Toàn bộ + nhật ký quét |

4. Ghi `AuditLog` cho mọi lượt quét.
5. **GRADER không bao giờ** nhận `rawKey`, `qrToken`, `candidateId`, `roomId` trong response — chỉ `anonCode`, `maskedKey`, câu hỏi, rubric.

### 3.7 i18n

- Mọi chuỗi UI dùng key: `t("proctor.checkin.success")`, không để fallback text cứng trong code.
- Mỗi locale một file riêng trong `src/i18n/messages/`, quản lý độc lập.

---

## 4. Worker xử lý scan (Python)

```bash
cd ../../apps
mkdir worker && cd worker
python3.12 -m venv .venv
source .venv/bin/activate
pip install pymupdf opencv-python-headless zxing-cpp numpy \
            psycopg[binary] boto3 python-dotenv
pip freeze > requirements.txt
```

```
apps/worker/
├── main.py              # vòng lặp lấy job
├── layout.json          # toạ độ vùng trên mẫu giấy thi
├── jobs/
│   ├── split_pdf.py     # PDF → ảnh trang, tạo job process_page
│   └── process_page.py  # đọc QR, OMR, nắn, ghép, phách, che, cắt câu
├── vision/
│   ├── qr.py            # decode QR + tiền xử lý ảnh mờ
│   ├── align.py         # nắn ảnh theo 4 dấu căn góc
│   ├── omr.py           # đọc ô tô mã đề
│   └── mask.py          # che 2 vùng QR
├── anon.py              # sinh mã phách ngẫu nhiên
├── db.py
└── storage.py
```

### 4.1 Lấy job an toàn (`main.py`)

```python
CLAIM_SQL = """
UPDATE "Job" SET status='running', attempts=attempts+1
WHERE id = (
  SELECT id FROM "Job"
  WHERE status='queued'
  ORDER BY "createdAt"
  FOR UPDATE SKIP LOCKED
  LIMIT 1
)
RETURNING id, type, payload;
"""
# loop: claim → dispatch theo type → set done / failed (+error), sleep 1s khi trống
```

### 4.2 Đọc QR (`vision/qr.py`)

```python
import cv2, zxingcpp

def decode_all(img):
    """Trả về [(text, position)]; thử lại với ảnh phân ngưỡng nếu thiếu mã."""
    results = zxingcpp.read_barcodes(img)
    if len(results) < 2:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        th = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY, 31, 10)
        results = zxingcpp.read_barcodes(th)
    return [(r.text, r.position) for r in results]
# Phân loại theo URL: "/a/" → giấy thi, "/s/" → thí sinh
```

### 4.3 Đọc ô tô mã đề (`vision/omr.py`)

```python
import cv2, numpy as np

def read_version(aligned, layout, fill_ratio=0.45):
    """aligned: ảnh đã nắn. Trả về ("101", None) hoặc (None, "OMR_INVALID")."""
    gray = cv2.cvtColor(aligned, cv2.COLOR_BGR2GRAY)
    _, inv = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    h, w = inv.shape
    digits = []
    for col in layout["omr"]["columns"]:          # 3 cột
        fills = []
        for cell in col["cells"]:                 # 10 ô: 0..9, toạ độ tỉ lệ
            x, y, cw, ch = (int(cell["x"]*w), int(cell["y"]*h),
                            int(cell["w"]*w), int(cell["h"]*h))
            roi = inv[y:y+ch, x:x+cw]
            fills.append(roi.mean() / 255)
        marked = [i for i, f in enumerate(fills) if f >= fill_ratio]
        if len(marked) != 1:
            return None, "OMR_INVALID"            # không tô hoặc tô 2 ô
        digits.append(str(marked[0]))
    return "".join(digits), None
```

### 4.4 Luồng `process_page`

1. Tải ảnh trang từ S3.
2. `decode_all` → `sheetToken`, `candidateToken`.
3. Không có `sheetToken` → `ScanException(NO_SHEET_QR)`, dừng.
4. Tra `AnswerSheet`:
   - `INACTIVE` / chưa `COLLECTED` → `SHEET_NOT_COLLECTED`
   - `VOID` → `SHEET_VOID`
   - `roomId` ≠ phòng của `ScanBatch` → `WRONG_ROOM`
5. Nắn ảnh theo 4 dấu căn góc (`align.py`, `cv2.getPerspectiveTransform`).
6. `candidateToken` thiếu → thử `AnswerSheet.candidateId` (ghép tại phòng); vẫn thiếu → `NO_CANDIDATE_QR`.
7. `read_version` → mã đề; lỗi → `OMR_INVALID`; không tồn tại trong kỳ thi → `OMR_INVALID`.
8. Upsert `Submission(candidateId, examId)`:
   - `versionId` rỗng → gán; khác mã đề của trang trước → `OMR_MISMATCH`.
   - Thêm `Page`; trùng `sheetId` → `DUPLICATE`.
9. `mask.py`: tô đặc 2 vùng QR → lưu `maskedKey` (bản cho giáo viên).
10. Cắt vùng `Question.region` theo mã đề → lưu ảnh câu (từ ảnh đã che).
11. Đủ `pageCount` → tạo `AnonCode(code = new_anon_code())`, `status = READY_TO_GRADE`.
12. Cập nhật `AnswerSheet.status = SCANNED`.

```python
# anon.py — KHÔNG dùng hash(candidateToken + sheetToken)
import secrets
ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
def new_anon_code():
    s = "".join(secrets.choice(ALPHA) for _ in range(8))
    return f"{s[:4]}-{s[4:]}"
```

```bash
cd apps/worker && source .venv/bin/activate && python main.py
```

---

## 5. Lộ trình build theo sprint

### Sprint 1 — Nền tảng (≈ 1 tuần)
- [ ] Monorepo, docker-compose, Prisma migrate
- [ ] Auth.js credentials + `role` trong session
- [ ] Middleware bảo vệ route + `rbac.ts`
- [ ] next-intl, `vi.json` / `en.json`
- [ ] `AuditLog` helper

### Sprint 2 — Quản trị, QR thí sinh, giấy thi (≈ 1–2 tuần)
- [ ] CRUD kỳ thi, ca, phòng
- [ ] Import thí sinh CSV → `User` + `Candidate` + `qrToken` + ảnh chân dung
- [ ] Xuất trang sticker/mộc QR thí sinh; thu hồi & cấp lại token
- [ ] Ra đề: mã đề, câu hỏi, rubric, vùng câu theo trang giấy thi
- [ ] Thiết kế mẫu giấy thi + `layout.json` (dấu căn góc, ô mộc, ô tô mã đề, QR)
- [ ] Sinh lô `AnswerSheet` INACTIVE + xuất PDF in có QR và số thứ tự
- [ ] Kích hoạt theo dải (quét tờ đầu + tờ cuối) với các kiểm tra

### Sprint 3 — Giám thị & trang quét QR (≈ 1 tuần)
- [ ] Trang `/s/[token]`, `/a/[token]` theo bảng RBAC
- [ ] Quét QR bằng camera trong web (`html5-qrcode` hoặc `@zxing/browser`)
- [ ] Điểm danh + ảnh đối chiếu; cảnh báo sai phòng/ca/điểm danh trùng/token thu hồi
- [ ] (Tuỳ chọn) ghép cặp thí sinh ↔ giấy thi tại phòng
- [ ] Sự cố (thay tờ → VOID, vi phạm, ra/vào), kèm ảnh
- [ ] Quét thu bài (→ COLLECTED), đếm thiếu bài
- [ ] Biên bản tự sinh + 2 giám thị xác nhận

### Sprint 4 — Scan & worker (≈ 2 tuần) ⭐ phần lõi
- [ ] Upload PDF túi bài → S3 + `ScanBatch` + SHA-256
- [ ] Worker `split_pdf`, `process_page` (QR, nắn, OMR, ghép, phách, che, cắt câu)
- [ ] Màn hình hàng đợi ngoại lệ cho cán bộ scan
- [ ] Test bản scan thật: mộc rõ/mờ, nghiêng 5–10°, tô mã đề thiếu/2 ô, thiếu trang, trùng trang

### Sprint 5 — Chấm ẩn danh (≈ 1–2 tuần)
- [ ] Danh sách mã đề được phân công; API chỉ trả `anonCode` + `maskedKey`
- [ ] Chấm theo câu & theo bài, ảnh câu + rubric
- [ ] Annotation (canvas: `react-konva` / `perfect-freehand`), lưu JSON lớp riêng
- [ ] Lưu tự động, chốt điểm (`LOCKED`)
- [ ] (Tuỳ chọn) chấm 2 vòng + ngưỡng lệch → `REVIEW`

### Sprint 6 — Công bố & phúc khảo (≈ 1 tuần)
- [ ] Nối phách tự động (ADMIN, ghi log) → bảng điểm nháp, phổ điểm
- [ ] Công bố → trang `/me` của thí sinh (điểm từng câu, ảnh + lời phê)
- [ ] Phúc khảo: chọn câu, giao GV khác, lưu `Score.round = 4`
- [ ] Lưu trữ kỳ thi

### Sprint 7 — Hoàn thiện
- [ ] Rate limit `/s/*`, `/a/*`
- [ ] (Mở rộng) mã hoá bảng `AnonCode`, nối phách cần 2 ADMIN xác nhận
- [ ] Seed dữ liệu demo + kịch bản demo bảo vệ
- [ ] Đo: tỉ lệ đọc QR, tỉ lệ đọc OMR, thời gian xử lý/trang, thời gian chấm/bài

---

## 6. Script chạy nhanh

`package.json` ở root:

```json
{
  "scripts": {
    "infra:up": "docker compose -f infra/docker-compose.yml up -d",
    "infra:down": "docker compose -f infra/docker-compose.yml down",
    "dev:web": "pnpm --filter web dev",
    "dev:worker": "cd apps/worker && . .venv/bin/activate && python main.py",
    "db:migrate": "pnpm --filter web exec prisma migrate dev",
    "db:studio": "pnpm --filter web exec prisma studio"
  }
}
```

```bash
pnpm infra:up
pnpm db:migrate
pnpm dev:web        # terminal 1 → http://localhost:3000
pnpm dev:worker     # terminal 2
```

> Test quét QR bằng điện thoại thật: camera trên web cần HTTPS → dùng
> `brew install cloudflared && cloudflared tunnel --url http://localhost:3000`
> rồi đặt `APP_URL` bằng URL tunnel.

---

## 7. Checklist kiểm thử quan trọng

- [ ] QR mộc mờ 20–30% vẫn đọc được (mức H)
- [ ] Trang nghiêng 5–10° vẫn nắn đúng, OMR và vùng câu cắt đúng
- [ ] Tô mã đề thiếu / tô 2 ô / mã không tồn tại → vào ngoại lệ, không ghép sai
- [ ] Giấy thi chưa kích hoạt / chưa quét thu / đã huỷ → bị từ chối khi scan
- [ ] Không kích hoạt được 1 tờ cho 2 phòng; không gán lại sau giờ phát đề
- [ ] Giáo viên chấm **không** thấy tên, token, phòng trên ảnh hay trong response API
- [ ] Giáo viên quét QR thí sinh/giấy thi chỉ thấy "Mã hợp lệ"
- [ ] Cùng thí sinh, 2 môn → 2 mã phách khác nhau
- [ ] Thí sinh A không xem được bài thí sinh B (đổi token trên URL)
- [ ] Sửa điểm sau khi chốt chỉ qua phúc khảo, có lịch sử
- [ ] Mọi lượt quét QR, kích hoạt, nối phách đều có trong `AuditLog`
