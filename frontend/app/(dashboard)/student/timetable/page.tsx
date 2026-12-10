"use client";

import { ApiListPage } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

export default function TimetablePage() {
  return <ApiListPage title="My timetable" description="Class sessions for your department." columns={["day", "start_time", "end_time", "subject_name", "faculty_name", "room"]} fetchData={(query) => apiClient.get("/timetable/", query)} />;
}
