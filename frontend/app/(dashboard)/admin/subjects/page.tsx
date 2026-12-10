"use client";

import { ApiListPage, type RecordField } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

const fields: RecordField[] = [
  { key: "name", label: "Subject name" },
  { key: "code", label: "Subject code" },
  { key: "department_id", label: "Department record ID", type: "number", min: 1, lookup: { url: "/departments/" } },
  { key: "semester", label: "Semester", type: "number", min: 1 },
];

export default function RecordsPage() {
  return (
    <ApiListPage title="Subjects" description="Set up subjects used when scheduling classes."
      columns={["name","code","department_id","semester","id"]} fetchData={(query) => apiClient.get("/subjects/", query)}
      createConfig={{ label: "Add subject", fields, onCreate: (payload) => apiClient.post("/subjects/", payload) }}
      updateConfig={{ idKey: "id", fields, onUpdate: (id, payload) => apiClient.put(`/subjects/${encodeURIComponent(String(id))}`, payload) }}
      deleteConfig={{ idKey: "id", onDelete: (id) => apiClient.delete(`/subjects/${encodeURIComponent(String(id))}`) }}
    />
  );
}
