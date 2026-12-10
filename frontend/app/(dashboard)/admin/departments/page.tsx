"use client";

import { ApiListPage, type RecordField } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

const fields: RecordField[] = [
  { key: "name", label: "Department name" },
  { key: "code", label: "Department code" },
];

export default function RecordsPage() {
  return (
    <ApiListPage title="Departments" description="Maintain the academic department directory."
      columns={["name","code","id"]} fetchData={(query) => apiClient.get("/departments/", query)}
      createConfig={{ label: "Add department", fields, onCreate: (payload) => apiClient.post("/departments/", payload) }}
      updateConfig={{ idKey: "id", fields, onUpdate: (id, payload) => apiClient.put(`/departments/${encodeURIComponent(String(id))}`, payload) }}
      deleteConfig={{ idKey: "id", onDelete: (id) => apiClient.delete(`/departments/${encodeURIComponent(String(id))}`) }}
    />
  );
}
