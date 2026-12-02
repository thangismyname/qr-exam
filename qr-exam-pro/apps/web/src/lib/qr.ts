import QRCode from "qrcode";

// QR chỉ chứa URL; mở bằng camera điện thoại là vào đúng trang (cần đăng nhập)
export const candidateUrl = (token: string) => `${process.env.APP_URL}/s/${token}`;
export const sheetUrl = (token: string, page = 1) => `${process.env.APP_URL}/a/${token}/${page}`;

/** Ảnh PNG của QR, mức sửa lỗi H (che/mờ ~30% vẫn đọc được). */
export const qrPng = (url: string) => QRCode.toBuffer(url, { errorCorrectionLevel: "H", margin: 2, scale: 8 });
