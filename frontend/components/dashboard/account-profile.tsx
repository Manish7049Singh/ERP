"use client";

import { useState, type FormEvent } from "react";
import { KeyRound, UserRound } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout";
import { useAuth } from "@/contexts/auth-context";
import { apiClient } from "@/lib/api";
import { apiErrorMessage } from "@/lib/api/services/api";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";

export function AccountProfile() {
  const { user } = useAuth();
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function changePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    setError("");
    if (values.get("new_password") !== values.get("confirm_password")) {
      setError("The new passwords do not match.");
      return;
    }
    setSaving(true);
    try {
      await apiClient.post("/users/me/change-password", { current_password: values.get("current_password"), new_password: values.get("new_password") });
      form.reset();
      toast.success("Password updated");
    } catch (error) {
      setError(apiErrorMessage(error));
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <PageHeader title="My account" description="View your account details and update your password." />
      <div className="grid gap-5 lg:grid-cols-[1fr_1.3fr]">
        <section className="h-fit rounded-xl border bg-card p-6 shadow-xs">
          <span className="grid size-12 place-items-center rounded-xl bg-primary/10 text-primary"><UserRound /></span>
          <h2 className="mt-3 text-xl font-semibold">{user?.name}</h2>
          <dl className="mt-4 space-y-3 text-sm">
            <div><dt className="text-muted-foreground">Email</dt><dd className="break-all">{user?.email}</dd></div>
            <div><dt className="text-muted-foreground">Role</dt><dd className="capitalize">{user?.role}</dd></div>
          </dl>
        </section>
        <section className="rounded-xl border bg-card p-6 shadow-xs">
          <h2 className="flex items-center gap-2 text-lg font-semibold"><KeyRound className="size-4 text-primary" /> Change password</h2>
          <form className="mt-5 max-w-md space-y-4" onSubmit={changePassword}>
            {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
            {[["current_password", "Current password"], ["new_password", "New password"], ["confirm_password", "Confirm new password"]].map(([key, label], index) => (
              <div className="space-y-2" key={key}><Label htmlFor={key}>{label}</Label><Input id={key} name={key} type="password" required minLength={index ? 8 : 1} autoComplete={index ? "new-password" : "current-password"} /></div>
            ))}
            <Button disabled={saving}>{saving ? "Saving…" : "Save password"}</Button>
          </form>
        </section>
      </div>
    </>
  );
}
