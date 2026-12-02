import createIntlMiddleware from "next-intl/middleware";
import { NextResponse } from "next/server";
import { auth } from "@/features/auth/auth";
import { canAccess, isSection } from "@/features/auth/rbac";
import { routing } from "@/i18n/routing";

const intl = createIntlMiddleware(routing);

/**
 * Kiểm tra NHANH bằng cookie phiên đăng nhập (không đọc database), rồi giao cho next-intl xử lý ngôn ngữ.
 * Kiểm tra chắc chắn nằm ở requireSection() trong từng trang.
 */
export const proxy = auth((req) => {
  const [, locale, section] = req.nextUrl.pathname.split("/");
  if ((routing.locales as readonly string[]).includes(locale) && isSection(section)) {
    const role = req.auth?.user?.role;
    if (!role) {
      const url = new URL(`/${locale}/login`, req.url);
      url.searchParams.set("next", req.nextUrl.pathname);
      return NextResponse.redirect(url);
    }
    if (!canAccess(role, section)) return NextResponse.redirect(new URL(`/${locale}/forbidden`, req.url));
  }
  return intl(req);
});

export const config = {
  // Bỏ qua API, file tĩnh và file có đuôi (ảnh, favicon...)
  matcher: ["/((?!api|_next|_vercel|.*\\..*).*)"],
};
