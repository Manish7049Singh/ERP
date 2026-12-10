"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTheme } from "next-themes";
import { Bell, ChevronDown, ChevronRight, LogOut, Menu, Moon, Search, Sun, UserRound } from "lucide-react";
import { useSidebar } from "@/contexts/sidebar-context";
import { useAuth } from "@/contexts/auth-context";
import { getNavigationForRole } from "@/config/navigation";
import { apiClient } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";

export function AppHeader() {
  const { toggle } = useSidebar();
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const { resolvedTheme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [unread, setUnread] = useState(0);

  useEffect(() => {
    setMounted(true);
    const onKey = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setOpen((value) => !value);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    if (!user) return;
    let active = true;
    const loadCount = () => {
      void apiClient.get<{ count: number }>("/notifications/unread-count")
        .then(({ count }) => { if (active) setUnread(count); })
        .catch(() => { if (active) setUnread(0); });
    };
    loadCount();
    window.addEventListener("erp-notifications-changed", loadCount);
    return () => {
      active = false;
      window.removeEventListener("erp-notifications-changed", loadCount);
    };
  }, [user, pathname]);

  if (!user) return null;
  const nav = getNavigationForRole(user.role);
  const pages = [...nav.main, ...nav.secondary];
  const current = pages.filter((page) => pathname === page.href || pathname.startsWith(page.href + "/")).at(-1);
  const matches = pages.filter((page) => page.title.toLowerCase().includes(search.trim().toLowerCase()));
  const initials = user.name.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join("").toUpperCase();

  return (
    <header className="sticky print:hidden top-0 z-30 flex h-[65px] items-center gap-3 border-b bg-card/95 px-4 backdrop-blur lg:px-8">
      <Button variant="ghost" size="icon" className="lg:hidden" onClick={toggle} aria-label="Open navigation"><Menu /></Button>
      <nav aria-label="Breadcrumb" className="flex min-w-0 items-center gap-2 text-sm">
        <Link href={`/${user.role}`} className="hidden text-muted-foreground hover:text-foreground sm:inline">Workspace</Link>
        <ChevronRight className="hidden size-3.5 text-muted-foreground sm:block" />
        <span className="truncate font-medium">{current?.title ?? "Workspace"}</span>
      </nav>

      <div className="ml-auto flex shrink-0 items-center gap-1 sm:gap-2">
        <Button variant="outline" onClick={() => setOpen(true)} className="h-9 px-2.5 text-muted-foreground sm:px-3" aria-label="Find a page">
          <Search className="size-4" /><span className="hidden sm:inline">Find a page</span>
          <kbd className="ml-3 hidden rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] xl:inline">Ctrl K</kbd>
        </Button>
        {mounted && (
          <Button size="icon" variant="ghost" aria-label="Toggle color theme" onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}>
            {resolvedTheme === "dark" ? <Sun /> : <Moon />}
          </Button>
        )}
        <Button size="icon" variant="ghost" asChild className="relative">
          <Link href={`/${user.role}/notifications`} aria-label={unread ? `Announcements, ${unread} unread` : "Announcements"}>
            <Bell />
            {unread > 0 && <span className="absolute right-1.5 top-1.5 size-2 rounded-full bg-primary ring-2 ring-card" />}
          </Link>
        </Button>
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" className="ml-0.5 h-10 gap-2 px-1.5 sm:px-2" aria-label="Account menu">
              <span className="grid size-8 place-items-center rounded-lg bg-primary/12 text-xs font-semibold text-primary">{initials || "U"}</span>
              <span className="hidden max-w-32 truncate md:inline">{user.name}</span>
              <ChevronDown className="hidden size-3.5 text-muted-foreground md:block" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-60">
            <DropdownMenuLabel><p className="truncate">{user.name}</p><p className="truncate text-xs font-normal text-muted-foreground">{user.email}</p></DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem asChild><Link href={`/${user.role}/profile`}><UserRound /> My account</Link></DropdownMenuItem>
            <DropdownMenuItem variant="destructive" onSelect={() => void logout()}><LogOut /> Sign out</DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
      <Dialog open={open} onOpenChange={(value) => { setOpen(value); if (!value) setSearch(""); }}>
        <DialogContent>
          <DialogTitle>Find a page</DialogTitle>
          <DialogDescription className="sr-only">Search pages available to your role.</DialogDescription>
          <Input type="search" placeholder="Search workspace pages" aria-label="Search workspace pages" value={search} onChange={(event) => setSearch(event.target.value)} />
          <div className="max-h-72 overflow-auto">
            {matches.map(({ href, title, icon: Icon }) => (
              <Link className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm hover:bg-muted focus-visible:bg-muted" key={href} href={href} onClick={() => setOpen(false)}><Icon className="size-4 text-primary" />{title}</Link>
            ))}
            {!matches.length && <p className="px-3 py-4 text-sm text-muted-foreground">No matching pages.</p>}
          </div>
        </DialogContent>
      </Dialog>
    </header>
  );
}
