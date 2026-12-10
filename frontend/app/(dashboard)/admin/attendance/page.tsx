"use client";

import { ApiListPage, type RecordField } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

const fields: RecordField[] = [
  { key: "student_id", label: "Student record ID", type: "number", min: 1, lookup: { url: "/students/" } },
  { key: "course_id", label: "Course record ID", type: "number", min: 1, lookup: { url: "/courses/" } },
  { key: "date", label: "Class date", type: "date" },
  { key: "status", label: "Attendance status", options: ["Present", "Absent", "Late", "Excused"].map((value) => ({ value, label: value })) },
];

export default function RecordsPage() {
  return (
    <ApiListPage title="Attendance records" description="Review attendance entries and correct individual records."
      columns={["date","student_name","course_name","status"]} fetchData={(query) => apiClient.get("/attendance/", query)}
      createConfig={{ label: "Add attendance", fields, onCreate: (payload) => apiClient.post("/attendance/", payload) }}
      updateConfig={{ idKey: "id", fields, onUpdate: (id, payload) => apiClient.put(`/attendance/${encodeURIComponent(String(id))}`, payload) }}
      deleteConfig={{ idKey: "id", onDelete: (id) => apiClient.delete(`/attendance/${encodeURIComponent(String(id))}`) }}
    />
  );
}
