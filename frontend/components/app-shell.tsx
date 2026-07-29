"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowUpRight, Bot, FileCheck2, FileText, Home, Layers3, ScanSearch } from "lucide-react";
import { cn } from "@/lib/utils";
import { ThemeToggle } from "@/components/theme-toggle";

const links = [
  { href: "/", label: "Overview", icon: Home },
  { href: "/resumes/upload", label: "Resumes", icon: FileText },
  { href: "/job-descriptions/upload", label: "Job descriptions", icon: FileCheck2 },
  { href: "/optimizer", label: "Optimizer", icon: Bot },
  { href: "/matcher", label: "Matcher", icon: ScanSearch },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  return <div className="min-h-screen overflow-x-hidden"><header className="sticky top-0 z-40 border-b border-border/60 bg-background/80 backdrop-blur-xl"><div className="mx-auto flex min-h-16 max-w-7xl items-center justify-between gap-4 px-5 lg:px-8"><Link href="/" className="group flex items-center gap-2.5"><span className="brand-mark"><Layers3 className="h-4 w-4" /></span><span className="text-sm font-bold tracking-tight">SimplePod</span></Link><nav className="hidden items-center gap-1 md:flex">{links.map((link) => { const active = link.href === "/" ? pathname === "/" : pathname.startsWith(link.href); const Icon = link.icon; return <Link key={link.href} href={link.href} className={cn("nav-link", active && "nav-link-active")}><Icon className="h-3.5 w-3.5" />{link.label}</Link>; })}</nav><div className="flex items-center gap-1"><Link href="/optimizer" className="hidden items-center gap-1 rounded-lg px-3 py-2 text-xs font-semibold text-muted-foreground transition-colors hover:bg-accent hover:text-foreground sm:flex">Open workspace<ArrowUpRight className="h-3.5 w-3.5" /></Link><ThemeToggle /></div></div><div className="scrollbar-none flex gap-1 overflow-x-auto border-t border-border/50 px-5 py-2 md:hidden">{links.map((link) => { const active = link.href === "/" ? pathname === "/" : pathname.startsWith(link.href); return <Link key={link.href} href={link.href} className={cn("nav-link shrink-0", active && "nav-link-active")}>{link.label}</Link>; })}</div></header><main>{children}</main></div>;
}
