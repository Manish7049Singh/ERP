"use client";

import { ApiListPage } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

export default function StudentCoursesPage() {
  return <ApiListPage title="My courses" description="Courses you are enrolled in." columns={["course_name", "course_id"]} fetchData={(query) => apiClient.get("/enrollments/", query)} />;
}
