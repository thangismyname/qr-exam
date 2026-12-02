import { getLocale, getTranslations } from "next-intl/server";
import LocaleSwitch from "@/components/LocaleSwitch";
import type { Role } from "@/generated/prisma/enums";
import { logout } from "@/features/auth/actions";

/** Khung chung cho trang đã đăng nhập: tên app, người dùng, vai trò, đổi ngôn ngữ, đăng xuất. */
export default async function AppShell({ user, children }: { user: { name: string; role: Role }; children: React.ReactNode }) {
  const t = await getTranslations();
  const locale = await getLocale();
  return (
    <>
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-3">
          <span className="font-semibold">{t("app.title")}</span>
          <div className="flex items-center gap-4 text-sm">
            <span>
              {user.name} · <span className="text-gray-600">{t(`roles.${user.role}`)}</span>
            </span>
            <LocaleSwitch />
            <form action={logout}>
              <input type="hidden" name="locale" value={locale} />
              <button className="rounded-md border border-gray-300 px-3 py-1 hover:bg-gray-100">{t("nav.logout")}</button>
            </form>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-8">{children}</main>
    </>
  );
}
