"use client";

import { ApiListPage } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

export default function AttendancePage() {
  return <ApiListPage title="My attendance" description="Review attendance recorded for your courses."
    columns={["date", "course_name", "status"]} fetchData={(query) => apiClient.get("/attendance/", query)} />;
}
