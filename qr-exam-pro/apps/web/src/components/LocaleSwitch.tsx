"use client";
import { useLocale, useTranslations } from "next-intl";
import { Link, usePathname } from "@/i18n/navigation";

/** Đổi Việt ↔ Anh, giữ nguyên trang đang xem. */
export default function LocaleSwitch() {
  const t = useTranslations("nav");
  const pathname = usePathname();
  const other = useLocale() === "vi" ? "en" : "vi";
  return (
    <Link href={pathname} locale={other} className="text-sm text-blue-700 underline">
      {t("language")}
    </Link>
  );
}
