import type { Role } from "@/generated/prisma/enums";

const ALL: Role[] = ["ADMIN", "AUTHOR", "PROCTOR", "SCANNER", "GRADER", "STUDENT"];

/** Khu vực (đoạn đầu URL sau ngôn ngữ) → vai trò được vào. Giáo viên chấm KHÔNG có quyền ở nơi khác để giữ giấu tên. */
export const SECTION_ROLES = {
  admin: ["ADMIN"],
  author: ["AUTHOR", "ADMIN"],
  proctor: ["PROCTOR", "ADMIN"],
  scan: ["SCANNER", "ADMIN"],
  grading: ["GRADER"],
  me: ["STUDENT"],
  s: ALL, // mở link QR thí sinh: mỗi vai trò thấy khác nhau (Sprint 3)
  a: ALL, // mở link QR giấy thi
} satisfies Record<string, Role[]>;

export type Section = keyof typeof SECTION_ROLES;

export const HOME: Record<Role, Section> = {
  ADMIN: "admin",
  AUTHOR: "author",
  PROCTOR: "proctor",
  SCANNER: "scan",
  GRADER: "grading",
  STUDENT: "me",
};

export const isSection = (s: string | undefined): s is Section => !!s && s in SECTION_ROLES;

export const canAccess = (role: Role | undefined, section: Section) =>
  !!role && (SECTION_ROLES[section] as Role[]).includes(role);
