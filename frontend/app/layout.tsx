import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SimplePod Resume Optimizer",
  description: "Optimize a resume against a job description.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
