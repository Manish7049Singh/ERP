"use client";

import { ApiListPage, type RecordField } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

const fields: RecordField[] = [
  { key: "student_id", label: "Student record ID", type: "number", min: 1, lookup: { url: "/students/" } },
  { key: "course_id", label: "Course record ID", type: "number", min: 1, lookup: { url: "/courses/" } },
  { key: "exam_type", label: "Assessment" },
  { key: "marks_obtained", label: "Marks out of 100", type: "number", min: 0, max: 100 },
];

export function MarksRecords() {
  return <ApiListPage title="Marks" description="Enter and maintain student assessment marks."
    columns={["student_id", "course_id", "exam_type", "marks_obtained"]}
    fetchData={(query) => apiClient.get("/marks/", query)}
    createConfig={{ label: "Enter marks", fields, onCreate: (payload) => apiClient.post("/marks/", payload) }}
    updateConfig={{ idKey: "id", fields, onUpdate: (id, payload) => apiClient.put(`/marks/${id}`, payload) }}
    deleteConfig={{ idKey: "id", onDelete: (id) => apiClient.delete(`/marks/${id}`) }} />;
}
