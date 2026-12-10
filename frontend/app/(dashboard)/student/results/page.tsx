"use client";

import { ApiListPage } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

export default function StudentResultsPage() {
  return <ApiListPage title="My results" description="Results published by the academic office."
    columns={["grade", "percentage", "total_marks", "published_at"]}
    fetchData={(query) => apiClient.get("/results/", query)} />;
}
