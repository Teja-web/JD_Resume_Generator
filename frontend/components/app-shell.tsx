"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bot, FileCheck2, FileText, Layers3, ScanSearch } from "lucide-react";
import { ThemeToggle } from "@/components/theme-toggle";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarRail,
  SidebarTrigger,
} from "@/components/ui/sidebar";

const links = [
  { href: "/resumes/upload", label: "Resumes", icon: FileText },
  { href: "/job-descriptions/upload", label: "Job descriptions", icon: FileCheck2 },
  { href: "/optimizer", label: "Optimizer", icon: Bot },
  { href: "/matcher", label: "Matcher", icon: ScanSearch },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <SidebarProvider>
      <Sidebar collapsible="icon">
        <SidebarHeader>
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuButton asChild size="lg" tooltip="SimplePod">
                <Link href="/resumes/upload">
                  <span className="flex aspect-square size-8 items-center justify-center rounded-md bg-sidebar-primary text-sidebar-primary-foreground">
                    <Layers3 className="size-4" />
                  </span>
                  <span className="truncate font-heading text-sm font-semibold">SimplePod</span>
                </Link>
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        </SidebarHeader>

        <SidebarContent>
          <SidebarGroup>
            <SidebarGroupContent>
              <SidebarMenu>
                {links.map((link) => {
                  const Icon = link.icon;
                  return (
                    <SidebarMenuItem key={link.href}>
                      <SidebarMenuButton asChild isActive={pathname.startsWith(link.href)} tooltip={link.label}>
                        <Link href={link.href}>
                          <Icon />
                          <span>{link.label}</span>
                        </Link>
                      </SidebarMenuButton>
                    </SidebarMenuItem>
                  );
                })}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        </SidebarContent>

        <SidebarFooter>
          <div className="flex items-center justify-between gap-2 px-2 group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:px-0">
            <span className="truncate text-xs text-muted-foreground group-data-[collapsible=icon]:hidden">Appearance</span>
            <ThemeToggle />
          </div>
        </SidebarFooter>
        <SidebarRail />
      </Sidebar>

      <SidebarInset className="min-w-0 overflow-x-clip">
        <SidebarTrigger className="fixed left-2 top-2 z-50 md:hidden" />
        {children}
      </SidebarInset>
    </SidebarProvider>
  );
}
