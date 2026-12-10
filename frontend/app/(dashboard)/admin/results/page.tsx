"use client";

import { useState } from "react";
import { toast } from "sonner";
import { ApiListPage } from "@/components/shared/api-list-page";
import { ConfirmDialog } from "@/components/shared/confirm-dialog";
import { Button } from "@/components/ui/button";
import { apiClient } from "@/lib/api";
import { apiErrorMessage } from "@/lib/api/services/api";

function PublishResult({ student, reload }: { student: number; reload: () => void }) {
  const [open, setOpen] = useState(false);
  const [pending, setPending] = useState(false);
  async function publish() {
    setPending(true);
    try {
      await apiClient.post(`/results/publish/${student}`);
      toast.success("Result published");
      reload();
    } catch (error) { toast.error(apiErrorMessage(error)); }
    finally { setPending(false); setOpen(false); }
  }
  return <><Button size="sm" variant="outline" onClick={() => setOpen(true)}>Publish</Button>
    <ConfirmDialog open={open} onOpenChange={(value) => { if (!pending) setOpen(value); }} title="Publish this result?" description="The student can see the result after publication. Publishing locks result generation." confirmText="Publish" onConfirm={() => void publish()} isLoading={pending} />
  </>;
}

export default function ResultsPage() {
  return <ApiListPage title="Results" description="Calculate results from marks and publish the reviewed records."
    columns={["student_id", "total_marks", "percentage", "grade", "is_published", "published_at"]}
    fetchData={(query) => apiClient.get("/results/", query)}
    createConfig={{
      label: "Generate result",
      fields: [{ key: "student_id", label: "Student record ID", type: "number", min: 1, lookup: { url: "/students/" } }],
      onCreate: (payload) => apiClient.post(`/results/generate/${payload.student_id}`),
    }}
    actions={(row, reload) => !row.is_published && <PublishResult student={Number(row.student_id)} reload={reload} />} />;
}
