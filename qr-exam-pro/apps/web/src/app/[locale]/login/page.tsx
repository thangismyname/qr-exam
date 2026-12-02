import { getTranslations } from "next-intl/server";
import LocaleSwitch from "@/components/LocaleSwitch";
import { login } from "@/features/auth/actions";

export default async function LoginPage({ params, searchParams }: PageProps<"/[locale]/login">) {
  const { locale } = await params;
  const { error, next } = await searchParams;
  const t = await getTranslations();
  const input = "w-full rounded-md border border-gray-300 px-3 py-2 focus:outline-2 focus:outline-blue-600";
  return (
    <main className="mx-auto mt-24 max-w-sm px-4">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-semibold">{t("app.title")}</h1>
        <LocaleSwitch />
      </div>
      <p className="mb-6 text-sm text-gray-600">{t("app.tagline")}</p>
      <form action={login} className="space-y-4 rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-medium">{t("login.title")}</h2>
        <input type="hidden" name="locale" value={locale} />
        <input type="hidden" name="next" value={typeof next === "string" ? next : ""} />
        <label className="block space-y-1">
          <span className="text-sm">{t("login.email")}</span>
          <input name="email" type="email" required autoComplete="username" className={input} />
        </label>
        <label className="block space-y-1">
          <span className="text-sm">{t("login.password")}</span>
          <input name="password" type="password" required autoComplete="current-password" className={input} />
        </label>
        {error && <p role="alert" className="text-sm text-red-700">{t("login.error")}</p>}
        <button className="w-full rounded-md bg-blue-700 px-3 py-2 font-medium text-white hover:bg-blue-800">
          {t("login.submit")}
        </button>
      </form>
    </main>
  );
}
