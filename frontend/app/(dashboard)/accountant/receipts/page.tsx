"use client";

import Link from "next/link";
import { ApiListPage } from "@/components/shared/api-list-page";
import { Button } from "@/components/ui/button";
import { apiClient } from "@/lib/api";

export default function ReceiptsPage() {
  return <ApiListPage title="Receipts" description="Review and print receipts for recorded payments."
    columns={["id", "student_name", "amount", "method", "reference", "created_at"]}
    fetchData={(query) => apiClient.get("/fees/payments", query)}
    actions={(row) => <Button size="sm" variant="outline" asChild><Link href={`/accountant/receipts/${row.id}`}>View receipt</Link></Button>} />;
}
