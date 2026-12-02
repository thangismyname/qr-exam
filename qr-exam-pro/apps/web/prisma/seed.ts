/**
 * Dữ liệu demo: mỗi vai trò một tài khoản + giáo viên và thí sinh lấy từ datasets/pro.
 * Chạy lại nhiều lần được (upsert). Lệnh: pnpm db:seed (ở thư mục qr-exam-pro).
 */
import "dotenv/config";
import { readFileSync } from "fs";
import { join } from "path";
import bcrypt from "bcryptjs";
import { PrismaPg } from "@prisma/adapter-pg";
import { PrismaClient } from "../src/generated/prisma/client";
import type { Role } from "../src/generated/prisma/enums";
import { ensureBucket } from "../src/lib/s3";
import { newToken } from "../src/lib/tokens";

const DEMO_PASSWORD = "matkhau123"; // chỉ dùng cho dữ liệu demo trên máy
const DATASET = join(process.cwd(), "../../../datasets/pro");

const prisma = new PrismaClient({ adapter: new PrismaPg({ connectionString: process.env.DATABASE_URL }) });

// shortcut: tách CSV bằng dấu phẩy, không hỗ trợ ô có dấu phẩy/ngoặc kép; đổi sang thư viện CSV khi nhập file thật (Sprint 2)
function readCsv(name: string) {
  const [header, ...lines] = readFileSync(join(DATASET, name), "utf8").replace(/^﻿/, "").trim().split(/\r?\n/);
  const keys = header.split(",");
  return lines.map((l) => Object.fromEntries(l.split(",").map((v, i) => [keys[i], v.trim()])));
}

async function upsertUser(email: string, name: string, role: Role, passwordHash: string) {
  return prisma.user.upsert({
    where: { email },
    update: { name, role },
    create: { email, name, role, passwordHash },
  });
}

async function main() {
  const hash = await bcrypt.hash(DEMO_PASSWORD, 10);

  await upsertUser("admin@example.com", "Quản trị viên", "ADMIN", hash);
  await upsertUser("rade@example.com", "Ban ra đề", "AUTHOR", hash);
  await upsertUser("scan@example.com", "Cán bộ scan", "SCANNER", hash);
  for (const t of readCsv("giao_vien_cham.csv")) await upsertUser(t.email, t.name, "GRADER", hash);
  for (const t of readCsv("giao_vien_coi_thi.csv")) await upsertUser(t.email, t.name, "PROCTOR", hash);

  const students = readCsv("thi_sinh.csv");
  for (const s of students) {
    const user = await upsertUser(`${s.student_no}@hs.example.com`, s.name, "STUDENT", hash);
    await prisma.candidate.upsert({
      where: { studentNo: s.student_no },
      update: { className: s.class },
      create: { userId: user.id, studentNo: s.student_no, className: s.class, qrToken: newToken() },
    });
  }

  await ensureBucket();
  console.log(`Đã tạo: 3 tài khoản quản lý, giáo viên, ${students.length} thí sinh. Mật khẩu demo: ${DEMO_PASSWORD}`);
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(() => prisma.$disconnect());
