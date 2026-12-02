import { randomBytes, randomInt } from "crypto";

/** Token ngẫu nhiên 128 bit, an toàn cho URL (22 ký tự). Dùng cho QR thí sinh và QR giấy thi. */
export const newToken = () => randomBytes(16).toString("base64url");

// Mã phách: ngẫu nhiên, dễ đọc (bỏ 0/O/1/I), KHÔNG suy ra từ token
const ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
export const newAnonCode = () => {
  const s = Array.from({ length: 8 }, () => ALPHA[randomInt(ALPHA.length)]).join("");
  return `${s.slice(0, 4)}-${s.slice(4)}`; // vd K7Q2-M9XD
};
