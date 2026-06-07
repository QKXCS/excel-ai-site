import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Excel 免费处理工具",
  description: "上传 Excel，用自然语言完成清洗、汇总、可视化和增强版 Excel 导出。"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
