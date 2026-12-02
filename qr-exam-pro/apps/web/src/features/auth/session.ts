import "server-only";
import { getLocale } from "next-intl/server";
import { auth } from "@/features/auth/auth";
import { canAccess, type Section } from "@/features/auth/rbac";
import { redirect } from "@/i18n/navigation";
import { prisma } from "@/lib/prisma";

/**
 * Kiểm tra CHẮC CHẮN (đọc database) ở đầu mỗi trang cần đăng nhập.
 * Proxy chỉ kiểm tra nhanh bằng cookie; vai trò có thể đã bị đổi hoặc tài khoản bị khoá sau khi đăng nhập.
 */
export async function requireSection(section: Section) {
  const locale = await getLocale();
  const session = await auth();
  const user = session?.user?.id
    ? await prisma.user.findUnique({ where: { id: session.user.id }, select: { id: true, name: true, email: true, role: true, active: true } })
    : null;
  if (!user?.active) return redirect({ href: "/login", locale });
  if (!canAccess(user.role, section)) return redirect({ href: "/forbidden", locale });
  return user;
}
