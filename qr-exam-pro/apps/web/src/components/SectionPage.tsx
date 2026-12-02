import { getTranslations } from "next-intl/server";
import AppShell from "@/components/AppShell";
import { requireSection } from "@/features/auth/session";

type MainSection = "admin" | "author" | "proctor" | "scan" | "grading" | "me";

/** Trang tạm cho từng khu vực: đã kiểm tra quyền, nội dung làm ở sprint sau. */
export default async function SectionPage({ section, sprint }: { section: MainSection; sprint: string }) {
  const user = await requireSection(section);
  const t = await getTranslations();
  return (
    <AppShell user={user}>
      <h1 className="mb-2 text-2xl font-semibold">{t(`sections.${section}.title`)}</h1>
      <p className="mb-4 text-gray-700">{t(`sections.${section}.body`)}</p>
      <p className="text-sm text-gray-500">{t("common.comingSoon", { sprint })}</p>
    </AppShell>
  );
}
