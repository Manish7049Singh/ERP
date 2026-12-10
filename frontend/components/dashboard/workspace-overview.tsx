"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowDownRight, ArrowRight, Bell, BookOpen, CalendarDays, CircleCheck, ClipboardList, CreditCard, GraduationCap, Layers3, Receipt, Users, Wallet, type LucideIcon } from "lucide-react";
import { useAuth } from "@/contexts/auth-context";
import { getNavigationForRole } from "@/config/navigation";
import { apiClient } from "@/lib/api";
import { apiErrorMessage } from "@/lib/api/services/api";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { UserRole } from "@/types";

type Metric = { key: string; label: string; icon: LucideIcon; kind?: "percent" | "amount" };
const metrics: Record<UserRole, Metric[]> = {
  admin: [
    { key: "total_students", label: "Students", icon: GraduationCap },
    { key: "total_faculty", label: "Faculty members", icon: Users },
    { key: "total_courses", label: "Active courses", icon: BookOpen },
    { key: "total_enrollments", label: "Enrollments", icon: Layers3 },
  ],
  faculty: [
    { key: "classes", label: "Scheduled classes", icon: CalendarDays },
    { key: "students", label: "Department students", icon: Users },
    { key: "courses", label: "Department courses", icon: BookOpen },
  ],
  student: [
    { key: "courses", label: "Enrolled courses", icon: BookOpen },
    { key: "attendance", label: "Attendance", icon: ClipboardList, kind: "percent" },
    { key: "published_results", label: "Published results", icon: CircleCheck },
    { key: "fee_balance", label: "Fee balance", icon: Wallet, kind: "amount" },
  ],
  accountant: [
    { key: "totalFees", label: "Total billed", icon: Receipt, kind: "amount" },
    { key: "collected", label: "Payments received", icon: CircleCheck, kind: "amount" },
    { key: "pending", label: "Outstanding balance", icon: Wallet, kind: "amount" },
    { key: "open_records", label: "Open fee records", icon: CreditCard },
  ],
};
const shortcuts: Record<UserRole, string[]> = {
  admin: ["students", "enrollments", "attendance", "reports"],
  faculty: ["attendance", "marks", "timetable", "students"],
  student: ["courses", "results", "fees", "timetable"],
  accountant: ["fees", "receipts", "students", "reports"],
};

type DashboardData = Record<string, number> | { profile_linked: false };
type Notice = { id: number; title: string; message: string; is_read: boolean };
const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });
const date = new Intl.DateTimeFormat(undefined, { weekday: "long", month: "long", day: "numeric" });

export function WorkspaceOverview({ role }: { role: UserRole }) {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [notices, setNotices] = useState<Notice[] | null>(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    void apiClient.get<DashboardData>(`/dashboard/${role}`)
      .then((data) => { if (active) setData(data); })
      .catch((err) => { if (active) setError(apiErrorMessage(err)); })
      .finally(() => { if (active) setLoading(false); });
    void apiClient.get<{ data: Notice[] }>("/notifications/", { limit: 3 })
      .then((data) => { if (active) setNotices(data.data); })
      .catch(() => {});
    return () => { active = false; };
  }, [role, retry]);

  const needsProfile = data !== null && "profile_linked" in data;
  const values = data && !("profile_linked" in data) ? data : null;
  const collection = values?.totalFees ? 100 * values.collected / values.totalFees : 0;
  const attendance = values?.attendance_percentage ?? 0;
  const publication = values?.total_results ? 100 * values.published_results / values.total_results : 0;
  const routes = getNavigationForRole(role).main;
  return (
    <div className="space-y-6">
      <section className="erp-hero relative overflow-hidden rounded-[1.25rem] px-6 py-8 text-white sm:px-9 sm:py-10">
        <div className="relative">
          <p className="flex items-center gap-2 text-sm text-[#c2e4e0]"><CalendarDays className="size-4" /> {date.format(new Date())}</p>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-[2.6rem]">Welcome{user?.name ? `, ${user.name.split(" ")[0]}` : ""}.</h1>
          <p className="mt-2 max-w-lg text-sm leading-6 text-[#c2e4e0]">
            {role === "admin" && "Review enrollment, attendance and academic operations across campus."}
            {role === "faculty" && "Manage your teaching schedule, class attendance and marks."}
            {role === "student" && "Track your courses, class attendance, results and fee balance."}
            {role === "accountant" && "Review outstanding fees, record payments and view receipts."}
          </p>
        </div>
        <ArrowDownRight aria-hidden="true" className="absolute right-12 top-1/2 hidden size-24 -translate-y-1/2 text-white/12 lg:block" strokeWidth={0.65} />
      </section>

      {error && <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-destructive/25 bg-destructive/5 p-4 text-sm text-destructive"><span>{error}</span><Button variant="outline" size="sm" onClick={() => setRetry((value) => value + 1)}>Retry</Button></div>}
      {needsProfile && (
        <section role="status" className="rounded-xl border bg-card px-5 py-4">
          <h2 className="font-semibold">Your profile needs to be linked</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Ask your college administrator to add your {role} profile using {user?.email ?? "your sign-in email"}. Your dashboard will show your records once the profile is linked.
          </p>
        </section>
      )}
      {!needsProfile && <section aria-label="Overview metrics" className={`grid grid-cols-2 gap-3 sm:gap-4 ${metrics[role].length === 3 ? "xl:grid-cols-3" : "xl:grid-cols-4"}`}>
        {metrics[role].map(({ key, label, icon: Icon, kind }, index) => (
          <div key={key} className="rounded-xl border bg-card p-4 shadow-xs sm:p-5">
            <div className={`mb-4 grid size-10 place-items-center rounded-lg ${["bg-primary/10 text-primary", "bg-sky-500/10 text-sky-700 dark:text-sky-300", "bg-violet-500/10 text-violet-700 dark:text-violet-300", "bg-amber-500/12 text-amber-800 dark:text-amber-300"][index]}`}><Icon className="size-5" /></div>
            <p className="text-xs font-medium text-muted-foreground sm:text-sm">{label}</p>
            {loading ? <Skeleton className="mt-2 h-8 w-20" /> : <p className="mt-1 text-2xl font-semibold tracking-tight tabular-nums sm:text-3xl">{values?.[key] === undefined ? "—" : `${number.format(values[key])}${kind === "percent" ? "%" : ""}`}</p>}
          </div>
        ))}
      </section>}

      <div className="grid gap-4 lg:grid-cols-[1.3fr_1fr]">
        <section className="rounded-xl border bg-card p-5 shadow-xs sm:p-6">
          <h2 className="text-lg font-semibold tracking-tight">Quick access</h2>
          <div className="mt-4 grid gap-2 sm:grid-cols-2">
            {shortcuts[role].map((key) => {
              const page = routes.find((item) => item.href === `/${role}/${key}`);
              if (!page) return null;
              const Icon = page.icon;
              return <Link href={page.href} key={page.href} className="group flex items-center gap-3 rounded-lg border px-3 py-3 text-sm hover:border-primary/40 hover:bg-muted"><Icon className="size-4 text-primary" /><span className="flex-1 font-medium">{page.title}</span><ArrowRight className="size-3.5 text-muted-foreground group-hover:text-primary" /></Link>;
            })}
          </div>
          {values && (role === "admin" || role === "accountant") && (
            <div className="mt-6 space-y-4 border-t pt-5">
              {role === "admin" ? <><Progress label="Attendance rate" value={attendance} /><Progress label="Results published" value={publication} /></> : <Progress label="Share of billed fees collected" value={collection} />}
            </div>
          )}
        </section>

        <section className="rounded-xl border bg-card p-5 shadow-xs sm:p-6">
          <div className="flex items-center justify-between gap-2"><h2 className="text-lg font-semibold tracking-tight">Announcements</h2><Link href={`/${role}/notifications`} className="text-sm font-medium text-primary hover:underline">Open inbox</Link></div>
          <div className="mt-3 divide-y">
            {notices?.map((notice) => <article key={notice.id} className="flex gap-3 py-3"><Bell className={`mt-0.5 size-4 shrink-0 ${notice.is_read ? "text-muted-foreground" : "text-primary"}`} /><div className="min-w-0"><p className="truncate text-sm font-medium">{notice.title}</p><p className="line-clamp-2 text-sm text-muted-foreground">{notice.message}</p></div></article>)}
            {notices?.length === 0 && <p className="py-4 text-sm text-muted-foreground">No announcements yet.</p>}
            {notices === null && <p className="py-4 text-sm text-muted-foreground">Open the inbox to view your announcements.</p>}
          </div>
        </section>
      </div>
    </div>
  );
}

function Progress({ label, value }: { label: string; value: number }) {
  const percent = Math.max(0, Math.min(100, value));
  return <div><div className="mb-2 flex items-center justify-between gap-2 text-sm"><span>{label}</span><span className="font-medium tabular-nums">{number.format(percent)}%</span></div><div role="progressbar" aria-label={label} aria-valuenow={Math.round(percent)} className="h-2 overflow-hidden rounded-full bg-muted"><div className="h-full rounded-full bg-primary" style={{ width: `${percent}%` }} /></div></div>;
}
