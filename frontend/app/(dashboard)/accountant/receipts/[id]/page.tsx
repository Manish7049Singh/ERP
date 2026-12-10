"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { GraduationCap, Printer } from "lucide-react";
import { PageHeader } from "@/components/layout";
import { Button } from "@/components/ui/button";
import { apiClient } from "@/lib/api";
import { apiErrorMessage } from "@/lib/api/services/api";

interface Receipt {
  id: number;
  fee_id: number;
  student_name: string;
  amount: number | string;
  method: string;
  reference: string | null;
  created_at: string;
}

export default function ReceiptPage() {
  const { id } = useParams<{ id: string }>();
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    void apiClient.get<Receipt>(`/fees/payments/${encodeURIComponent(id)}`)
      .then((receipt) => { if (active) setReceipt(receipt); })
      .catch((error) => { if (active) setError(apiErrorMessage(error)); });
    return () => { active = false; };
  }, [id]);

  return <>
    <div className="print:hidden"><PageHeader title="Payment receipt" description="Review the recorded payment before printing."><Button onClick={() => window.print()} disabled={!receipt}><Printer /> Print receipt</Button></PageHeader></div>
    {error && <p role="alert" className="text-destructive">{error}</p>}
    {!receipt && !error && <p role="status" className="text-muted-foreground">Loading receipt…</p>}
    {receipt && <section className="max-w-2xl rounded-xl border bg-card p-8 shadow-xs print:max-w-none print:border-0 print:bg-white print:text-black print:shadow-none">
      <h1 className="flex items-center gap-3 text-2xl font-semibold"><GraduationCap className="text-primary" /> College ERP</h1>
      <p className="mt-3 text-lg">Payment receipt #{receipt.id}</p>
      <dl className="mt-6 grid gap-5 border-t pt-6 sm:grid-cols-2">
        {[
          ["Student", receipt.student_name], ["Fee record", `#${receipt.fee_id}`],
          ["Amount received", Number(receipt.amount).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })],
          ["Payment method", receipt.method.replaceAll("_", " ")], ["Reference", receipt.reference || "—"],
          ["Date recorded", new Date(receipt.created_at.endsWith("Z") || /[+-]\d\d:\d\d$/.test(receipt.created_at) ? receipt.created_at : receipt.created_at + "Z").toLocaleString()],
        ].map(([label, value]) => <div key={label}><dt className="text-sm text-muted-foreground">{label}</dt><dd className="mt-1 font-medium">{value}</dd></div>)}
      </dl>
    </section>}
  </>;
}
