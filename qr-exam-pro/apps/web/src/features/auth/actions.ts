"use server";
import { AuthError } from "next-auth";
import { redirect } from "next/navigation";
import { signIn, signOut } from "@/features/auth/auth";

export async function login(formData: FormData) {
  const locale = String(formData.get("locale") ?? "vi");
  const next = String(formData.get("next") ?? "");
  // Chỉ quay lại đường dẫn trong app (chặn chuyển hướng sang trang lạ); mặc định: trang chủ tự chuyển theo vai trò
  const redirectTo = next.startsWith(`/${locale}/`) && !next.startsWith("//") ? next : `/${locale}`;
  try {
    await signIn("credentials", { email: formData.get("email"), password: formData.get("password"), redirectTo });
  } catch (e) {
    if (e instanceof AuthError) redirect(`/${locale}/login?error=1`);
    throw e; // signIn thành công cũng "ném" lệnh chuyển trang: phải ném tiếp
  }
}

export async function logout(formData: FormData) {
  await signOut({ redirectTo: `/${String(formData.get("locale") ?? "vi")}/login` });
}
