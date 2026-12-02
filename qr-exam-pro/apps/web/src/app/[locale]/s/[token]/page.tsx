import { getTranslations } from "next-intl/server";
import AppShell from "@/components/AppShell";
import { requireSection } from "@/features/auth/session";

/** Mở khi quét QR thí sinh. Mỗi vai trò sẽ thấy nội dung khác nhau (Sprint 3). */
export default async function CandidateQrPage() {
  const user = await requireSection("s");
  const t = await getTranslations();
  return <AppShell user={user}><p>{t("common.comingSoon", { sprint: "Sprint 3" })}</p></AppShell>;
}
