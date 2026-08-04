import type { Metadata } from "next";
import "./globals.css";
import { AppShell } from "@/components/app-shell";
import { Providers } from "@/app/providers";
import { Inter, Public_Sans } from "next/font/google";
import { cn } from "@/lib/utils";

const publicSansHeading = Public_Sans({subsets:['latin'],variable:'--font-heading'});

const inter = Inter({subsets:['latin'],variable:'--font-sans'});

export const metadata: Metadata = {
  title: "SimplePod — Resume intelligence, without the busywork",
  description: "AI-powered resume optimization and candidate matching for modern recruiting teams.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en" data-scroll-behavior="smooth" suppressHydrationWarning className={cn("font-sans", inter.variable, publicSansHeading.variable)}><body><Providers><AppShell>{children}</AppShell></Providers></body></html>;
}
