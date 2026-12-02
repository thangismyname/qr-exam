import { getTranslations } from "next-intl/server";
import { Link } from "@/i18n/navigation";

export default async function ForbiddenPage() {
  const t = await getTranslations("forbidden");
  return (
    <main className="mx-auto mt-24 max-w-md px-4 text-center">
      <h1 className="mb-2 text-2xl font-semibold">{t("title")}</h1>
      <p className="mb-6 text-gray-600">{t("body")}</p>
      <Link href="/" className="text-blue-700 underline">{t("back")}</Link>
    </main>
  );
}
