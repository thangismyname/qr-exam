import "server-only";
import type { Prisma } from "@/generated/prisma/client";
import { prisma } from "@/lib/prisma";

/** Ghi nhật ký (chỉ thêm, không sửa/xoá): đăng nhập, quét QR, kích hoạt giấy thi, nối phách... */
export async function audit(action: string, target: string, opts: { actorId?: string; meta?: Prisma.InputJsonValue; ip?: string } = {}) {
  await prisma.auditLog.create({ data: { action, target, actorId: opts.actorId, meta: opts.meta, ip: opts.ip } });
}
