"use client";

import { ApiListPage, type RecordField } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

const fields: RecordField[] = [
  { key: "day", label: "Day", options: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].map((value) => ({ value, label: value })) },
  { key: "start_time", label: "Start time", type: "time" },
  { key: "end_time", label: "End time", type: "time" },
  { key: "room", label: "Room" },
  { key: "subject_id", label: "Subject record ID", type: "number", min: 1, lookup: { url: "/subjects/" } },
  { key: "faculty_id", label: "Faculty record ID", type: "number", min: 1, lookup: { url: "/faculty/" } },
];

export default function RecordsPage() {
  return (
    <ApiListPage title="Timetable" description="Schedule classes by subject, faculty member and room."
      columns={["day","start_time","end_time","subject_name","faculty_name","room"]} fetchData={(query) => apiClient.get("/timetable/", query)}
      createConfig={{ label: "Schedule class", fields, onCreate: (payload) => apiClient.post("/timetable/", payload) }}
      updateConfig={{ idKey: "id", fields, onUpdate: (id, payload) => apiClient.put(`/timetable/${encodeURIComponent(String(id))}`, payload) }}
      deleteConfig={{ idKey: "id", onDelete: (id) => apiClient.delete(`/timetable/${encodeURIComponent(String(id))}`) }}
    />
  );
}
