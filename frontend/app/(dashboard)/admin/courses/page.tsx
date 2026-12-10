"use client";

import { ApiListPage, type RecordField } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

const fields: RecordField[] = [
  { key: "course_code", label: "Course code" },
  { key: "name", label: "Course name" },
  { key: "department", label: "Department", type: "text", lookup: { url: "/departments/", value: "name" } },
  { key: "semester", label: "Semester", type: "number", min: 1 },
  { key: "credits", label: "Credits", type: "number", min: 0 },
];

export default function RecordsPage() {
  return (
    <ApiListPage title="Courses" description="Maintain the course catalog, credit values and semesters." serverSearch
      columns={["name","course_code","department","semester","credits","id"]} fetchData={(query) => apiClient.get("/courses/", query)}
      createConfig={{ label: "Add course", fields, onCreate: (payload) => apiClient.post("/courses/", payload) }}
      updateConfig={{ idKey: "course_code", fields, onUpdate: (id, payload) => apiClient.put(`/courses/${encodeURIComponent(String(id))}`, payload) }}
      deleteConfig={{ idKey: "course_code", onDelete: (id) => apiClient.delete(`/courses/${encodeURIComponent(String(id))}`) }}
    />
  );
}
