"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { GraduationCap, PanelLeftClose, PanelLeftOpen, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { useSidebar } from "@/contexts/sidebar-context";
import { useAuth } from "@/contexts/auth-context";
import { getNavigationForRole } from "@/config/navigation";
import { Button } from "@/components/ui/button";

export function AppSidebar() {
  const { isOpen, isCollapsed, close, toggleCollapse } = useSidebar();
  const { user } = useAuth();
  const pathname = usePathname();
  if (!user) return null;

  const nav = getNavigationForRole(user.role);
  const groups = user.role === "admin"
    ? [
        { label: "Campus", pages: nav.main.slice(0, 4) },
        { label: "Academics", pages: nav.main.filter((page) => !["Dashboard", "Students", "Faculty", "Departments", "Fees", "Reports"].includes(page.title)) },
        { label: "Operations", pages: [...nav.main.filter((page) => ["Fees", "Reports"].includes(page.title)), ...nav.secondary] },
      ]
    : [{ label: "Workspace", pages: nav.main }, { label: "Account", pages: nav.secondary }];

  return (
    <>
      {isOpen && <button type="button" className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm lg:hidden" onClick={close} aria-label="Close navigation" />}
      <aside className={cn("fixed print:hidden inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-sidebar-border bg-sidebar text-sidebar-foreground transition-transform lg:translate-x-0", isCollapsed && "lg:w-[72px]", !isOpen && "-translate-x-full")}>
        <div className="flex h-[65px] shrink-0 items-center gap-2 border-b border-sidebar-border px-4">
          <Link href={`/${user.role}`} className="flex min-w-0 flex-1 items-center gap-3" onClick={close}>
            <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-[#baeee1] text-[#123e39]"><GraduationCap className="size-5" /></span>
            <span className={cn("truncate text-base font-semibold tracking-tight text-white", isCollapsed && "lg:hidden")}>College ERP</span>
          </Link>
          <Button size="icon" variant="ghost" className="size-8 text-sidebar-foreground hover:bg-sidebar-accent hover:text-white lg:hidden" aria-label="Close navigation" onClick={close}><X /></Button>
        </div>
        <nav aria-label="Workspace navigation" className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
          {groups.map(({ label, pages }) => (
            <div className="space-y-1" key={label}>
              <p className={cn("px-3 pb-1 text-[10px] font-semibold tracking-[0.16em] text-[#9fbdbb] uppercase", isCollapsed && "lg:sr-only")}>{label}</p>
              {pages.map(({ href, title, icon: Icon }) => {
                const active = pathname === href || (href !== `/${user.role}` && pathname.startsWith(href + "/"));
                return (
                  <Link key={href} href={href} onClick={close} aria-label={title} aria-current={active ? "page" : undefined} title={isCollapsed ? title : undefined}
                    className={cn("flex min-h-9 items-center gap-3 rounded-lg px-3 py-2 text-[13px] font-medium transition-colors hover:bg-sidebar-accent hover:text-white", active && "bg-[#baeadd] text-[#103b34] hover:bg-[#cbf6eb] hover:text-[#103b34]", isCollapsed && "lg:justify-center lg:px-0")}>
                    <Icon className="size-4 shrink-0" /><span className={cn("truncate", isCollapsed && "lg:hidden")}>{title}</span>
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>
        <button type="button" onClick={toggleCollapse} className="m-3 hidden shrink-0 items-center justify-center gap-3 rounded-lg border border-sidebar-border px-3 py-2 text-xs hover:bg-sidebar-accent lg:flex" aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}>
          {isCollapsed ? <PanelLeftOpen className="size-4" /> : <><PanelLeftClose className="size-4" /> Collapse sidebar</>}
        </button>
      </aside>
    </>
  );
}
