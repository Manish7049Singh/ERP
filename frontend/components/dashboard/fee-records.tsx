"use client";

import { useRef, useState, type FormEvent } from "react";
import { CreditCard } from "lucide-react";
import { toast } from "sonner";
import { ApiListPage, type RecordField, type RecordRow } from "@/components/shared/api-list-page";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Dialog, DialogContent, DialogDescription, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { apiClient } from "@/lib/api";
import { apiErrorMessage } from "@/lib/api/services/api";

const fields: RecordField[] = [
  { key: "student_id", label: "Student record ID", type: "number", min: 1, lookup: { url: "/students/" } },
  { key: "total_amount", label: "Amount billed", type: "number", min: 0.01, step: 0.01 },
  { key: "paid_amount", label: "Previously paid", type: "number", min: 0, step: 0.01, optional: true },
];

function RecordPayment({ row, reload }: { row: RecordRow; reload: () => void }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const balance = Number(row.balance_amount);
  const requestId = useRef<string | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      requestId.current ??= crypto.randomUUID();
      await apiClient.post(`/fees/${row.id}/payments`, { request_id: requestId.current, amount: data.get("amount"), method: data.get("method"), reference: data.get("reference") || undefined });
      setOpen(false);
      reload();
      toast.success("Payment recorded");
    } catch (error) { setError(apiErrorMessage(error)); }
    finally { setBusy(false); }
  }

  return (
    <Dialog open={open} onOpenChange={(value) => { if (!busy) { setOpen(value); if (value) { setError(""); requestId.current = null; } } }}>
      <DialogTrigger asChild><Button variant="outline" size="sm"><CreditCard /> Record payment</Button></DialogTrigger>
      <DialogContent>
        <DialogTitle>Record payment</DialogTitle>
        <DialogDescription>Fee #{String(row.id)} · Outstanding balance {balance.toLocaleString(undefined, { minimumFractionDigits: 2 })}</DialogDescription>
        <form onSubmit={submit} className="space-y-4">
          {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
          <div className="space-y-2"><Label htmlFor="payment-amount">Payment amount</Label><Input id="payment-amount" name="amount" type="number" min={0.01} max={balance} step={0.01} required /></div>
          <div className="space-y-2"><Label htmlFor="payment-method">Payment method</Label><select id="payment-method" name="method" className="h-10 w-full rounded-md border bg-background px-3 text-sm"><option value="cash">Cash</option><option value="bank_transfer">Bank transfer</option><option value="card">Card</option><option value="other">Other</option></select></div>
          <div className="space-y-2"><Label htmlFor="payment-reference">Reference (optional)</Label><Input id="payment-reference" name="reference" maxLength={120} /></div>
          <Button type="submit" className="w-full" disabled={busy}>{busy ? "Recording…" : "Record payment"}</Button>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export function FeeRecords({ student = false }: { student?: boolean }) {
  return <ApiListPage title={student ? "My fees" : "Fee accounts"} description={student ? "Review your billed amounts, payments and outstanding balances." : "Create fee records and record payments against outstanding balances."}
    columns={student ? ["id", "total_amount", "paid_amount", "balance_amount", "status"] : ["id", "student_id", "total_amount", "paid_amount", "balance_amount", "status"]}
    fetchData={(query) => apiClient.get("/fees/", query)}
    createConfig={student ? undefined : { label: "Add fee record", fields, onCreate: (payload) => apiClient.post("/fees/", payload) }}
    updateConfig={student ? undefined : { idKey: "id", fields, onUpdate: (id, payload) => apiClient.put(`/fees/${id}`, payload) }}
    actions={student ? undefined : (row, reload) => Number(row.balance_amount) > 0 && <RecordPayment row={row} reload={reload} />} />;
}
