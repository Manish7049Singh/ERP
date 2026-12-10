"use client";

import { ApiListPage, type RecordField } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

const fields: RecordField[] = [
  { key: "student_id", label: "Roll number" },
  { key: "name", label: "Full name" },
  { key: "email", label: "Email", type: "email" },
  { key: "phone", label: "Phone" },
  { key: "department", label: "Department", type: "text", lookup: { url: "/departments/", value: "name" } },
  { key: "year", label: "Year", type: "number", min: 1 },
];

export default function RecordsPage({ initialCreate = false }: { initialCreate?: boolean }) {
  return (
    <ApiListPage title="Students" description="Manage student profiles and find records by name, email or roll number." serverSearch initialCreate={initialCreate}
      columns={["name","student_id","department","year","email","phone","id"]} fetchData={(query) => apiClient.get("/students/", query)}
      createConfig={{ label: "Add student", fields, onCreate: (payload) => apiClient.post("/students/", payload) }}
      updateConfig={{ idKey: "id", fields, onUpdate: (id, payload) => apiClient.put(`/students/${encodeURIComponent(String(id))}`, payload) }}
      deleteConfig={{ idKey: "id", onDelete: (id) => apiClient.delete(`/students/${encodeURIComponent(String(id))}`) }}
    />
  );
}
