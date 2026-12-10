"use client";

import { ApiListPage } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

export default function StudentsPage() {
  return <ApiListPage title="Student directory" description="Find student records for billing and payment reconciliation." serverSearch
    columns={["name", "id", "student_id", "department", "email"]}
    fetchData={(query) => apiClient.get("/students/", query)} />;
}
