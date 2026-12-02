import { auth } from "@/features/auth/auth";
import { HOME } from "@/features/auth/rbac";
import { redirect } from "@/i18n/navigation";

/** Trang chủ: chưa đăng nhập → trang đăng nhập; đã đăng nhập → khu vực của vai trò. */
export default async function Home({ params }: PageProps<"/[locale]">) {
  const { locale } = await params;
  const session = await auth();
  redirect({ href: session?.user ? `/${HOME[session.user.role]}` : "/login", locale });
}
