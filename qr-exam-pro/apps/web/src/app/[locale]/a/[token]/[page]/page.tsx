import { getTranslations } from "next-intl/server";
import AppShell from "@/components/AppShell";
import { requireSection } from "@/features/auth/session";

/** Mở khi quét QR giấy thi (token + số trang). Mỗi vai trò sẽ thấy nội dung khác nhau (Sprint 3). */
export default async function SheetQrPage() {
  const user = await requireSection("a");
  const t = await getTranslations();
  return <AppShell user={user}><p>{t("common.comingSoon", { sprint: "Sprint 3" })}</p></AppShell>;
}
