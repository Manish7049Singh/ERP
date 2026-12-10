"use client";

import type { ReactNode } from "react";
import { cn } from "@/lib/utils";
import { useSidebar } from "@/contexts/sidebar-context";
import { AppSidebar } from "./app-sidebar";
import { AppHeader } from "./app-header";

export function DashboardLayout({ children }: { children: ReactNode }) {
  const { isCollapsed } = useSidebar();
  return (
    <div className="min-h-screen bg-background">
      <a href="#workspace-content" className="sr-only z-[60] rounded bg-card p-3 focus:not-sr-only focus:absolute">Skip to content</a>
      <AppSidebar />
      <div className={cn("flex min-h-screen min-w-0 flex-col transition-[padding] print:pl-0", isCollapsed ? "lg:pl-[72px]" : "lg:pl-64")}>
        <AppHeader />
        <main id="workspace-content" className="min-w-0 flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <div className="mx-auto w-full max-w-[1440px]">{children}</div>
        </main>
      </div>
    </div>
  );
}
