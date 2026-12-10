"use client";

import { useState } from "react";
import { toast } from "sonner";
import { ApiListPage } from "@/components/shared/api-list-page";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { apiClient } from "@/lib/api";
import { apiErrorMessage } from "@/lib/api/services/api";

const notifyChanged = () => window.dispatchEvent(new Event("erp-notifications-changed"));

export function Announcements({ canSend = false }: { canSend?: boolean }) {
  const [sent, setSent] = useState(false);
  return (
    <div>
      {canSend && <div className="mb-5 flex w-fit gap-1 rounded-lg border bg-card p-1" role="group" aria-label="Announcement view">
        <Button size="sm" variant={sent ? "ghost" : "secondary"} aria-pressed={!sent} onClick={() => setSent(false)}>Inbox</Button>
        <Button size="sm" variant={sent ? "secondary" : "ghost"} aria-pressed={sent} onClick={() => setSent(true)}>Sent</Button>
      </div>}
      <ApiListPage key={String(sent)} title="Announcements" description={sent ? "Review messages published to campus roles." : "Updates sent to your campus role."}
        columns={sent ? ["title", "message", "audience", "created_at"] : ["title", "message", "created_at", "is_read"]}
        fetchData={(query) => apiClient.get(sent ? "/notifications/sent" : "/notifications/", query)}
        createConfig={canSend ? {
          label: "Send announcement",
          fields: [
            { key: "title", label: "Title" },
            { key: "audience", label: "Audience", options: [
              { value: "all", label: "Everyone" }, { value: "student", label: "Students" }, { value: "faculty", label: "Faculty" },
              { value: "accountant", label: "Accountants" }, { value: "admin", label: "Administrators" },
            ] },
            { key: "message", label: "Message", type: "textarea" },
          ],
          onCreate: async (payload) => { await apiClient.post("/notifications/send", payload); notifyChanged(); },
        } : undefined}
        actions={(row, reload) => (
          <Dialog>
            <DialogTrigger asChild><Button variant="outline" size="sm">Open</Button></DialogTrigger>
            <DialogContent>
              <DialogTitle>{String(row.title)}</DialogTitle>
              <DialogDescription className="max-h-[55vh] overflow-auto whitespace-pre-wrap break-words text-foreground">{String(row.message)}</DialogDescription>
              {!sent && !row.is_read && <Button onClick={async () => {
                try {
                  await apiClient.put(`/notifications/${row.id}/read`);
                  reload();
                  notifyChanged();
                } catch (error) { toast.error(apiErrorMessage(error)); }
              }}>Mark as read</Button>}
            </DialogContent>
          </Dialog>
        )}
      />
    </div>
  );
}
