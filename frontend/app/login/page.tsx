"use client";

import { useEffect, useState, type FormEvent } from "react";
import { ArrowRight, Eye, EyeOff, GraduationCap, LayoutGrid, LoaderCircle } from "lucide-react";
import { useAuth } from "@/contexts/auth-context";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiErrorMessage } from "@/lib/api/services/api";

export default function LoginPage() {
  const { login } = useAuth();
  const [visible, setVisible] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [ready, setReady] = useState(false);

  useEffect(() => { setReady(true); }, []);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setPending(true);
    setError("");
    try {
      await login({ email: String(form.get("email")).trim(), password: String(form.get("password")) });
    } catch (error) {
      setError(apiErrorMessage(error, "Sign-in failed. Check your credentials."));
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="grid min-h-screen bg-background lg:grid-cols-[1fr_1fr]">
      <section className="erp-hero relative flex min-h-56 flex-col justify-between overflow-hidden px-7 py-8 text-white sm:px-12 lg:m-3 lg:rounded-[1.75rem] lg:p-12">
        <div className="relative flex items-center gap-3">
          <span className="grid size-11 place-items-center rounded-xl bg-[#c0f4e7] text-[#123f38]"><GraduationCap className="size-6" /></span>
          <span className="text-lg font-semibold tracking-tight">College ERP</span>
        </div>
        <div className="relative max-w-xl pt-10 lg:pb-14">
          <h1 className="text-4xl font-semibold leading-[1.05] tracking-tight sm:text-5xl lg:text-6xl">Campus operations in one workspace.</h1>
          <p className="mt-5 max-w-sm text-sm leading-7 text-[#c2e4e0] sm:text-base">Access academic records, class schedules, results and fee accounts with your college credentials.</p>
        </div>
        <div className="relative hidden items-center gap-2 text-sm text-[#c2e4e0] lg:flex"><LayoutGrid className="size-4" /> Campus workspace</div>
      </section>
      <section className="grid place-items-center px-7 py-12">
        <div className="w-full max-w-[390px]">
          <h2 className="text-3xl font-semibold tracking-tight">Sign in</h2>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">Use the account issued by your institution.</p>
          <form className="mt-8 space-y-5" method="post" onSubmit={submit}>
            {error && <p role="alert" className="rounded-lg bg-destructive/10 px-4 py-3 text-sm text-destructive">{error}</p>}
            <div className="space-y-2">
              <Label htmlFor="email">Email address</Label>
              <Input className="h-12 bg-card" id="email" name="email" type="email" autoComplete="username" placeholder="name@college.edu" required />
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Input className="h-12 bg-card pr-12" id="password" name="password" type={visible ? "text" : "password"} autoComplete="current-password" required />
                <Button variant="ghost" size="icon" type="button" className="absolute right-1.5 top-1.5" aria-label={visible ? "Hide password" : "Show password"} onClick={() => setVisible(!visible)}>
                  {visible ? <EyeOff /> : <Eye />}
                </Button>
              </div>
            </div>
            <Button type="submit" className="h-12 w-full justify-between px-4" disabled={!ready || pending}>
              {pending ? "Signing in…" : "Sign in"}
              {pending ? <LoaderCircle className="animate-spin" /> : <ArrowRight />}
            </Button>
          </form>
          <p className="mt-7 border-t pt-5 text-sm text-muted-foreground">For account access or recovery, contact your college administrator.</p>
        </div>
      </section>
    </main>
  );
}
