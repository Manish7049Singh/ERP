"use client";

import { ApiListPage, type RecordField } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

const fields: RecordField[] = [
  { key: "faculty_id", label: "Employee ID" },
  { key: "name", label: "Full name" },
  { key: "email", label: "Email", type: "email" },
  { key: "phone", label: "Phone" },
  { key: "department", label: "Department", type: "text", lookup: { url: "/departments/", value: "name" } },
  { key: "designation", label: "Designation" },
];

export default function RecordsPage() {
  return (
    <ApiListPage title="Faculty" description="Manage staff profiles and department assignments." serverSearch
      columns={["name","faculty_id","department","designation","email","phone","id"]} fetchData={(query) => apiClient.get("/faculty/", query)}
      createConfig={{ label: "Add faculty member", fields, onCreate: (payload) => apiClient.post("/faculty/", payload) }}
      updateConfig={{ idKey: "faculty_id", fields, onUpdate: (id, payload) => apiClient.put(`/faculty/${encodeURIComponent(String(id))}`, payload) }}
      deleteConfig={{ idKey: "faculty_id", onDelete: (id) => apiClient.delete(`/faculty/${encodeURIComponent(String(id))}`) }}
    />
  );
}
