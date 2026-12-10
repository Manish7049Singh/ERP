"use client";

import { ApiListPage } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

export default function EnrollmentsPage() {
  return <ApiListPage title="Enrollments" description="Assign students to courses and manage their enrollment records."
    columns={["student_name", "course_name", "student_id", "course_id"]}
    fetchData={(query) => apiClient.get("/enrollments/", query)}
    createConfig={{
      label: "Enroll student",
      fields: [
        { key: "student_id", label: "Student record ID", type: "number", min: 1, lookup: { url: "/students/" } },
        { key: "course_id", label: "Course record ID", type: "number", min: 1, lookup: { url: "/courses/" } },
      ],
      onCreate: (payload) => apiClient.post("/enrollments/enroll", payload),
    }}
    deleteConfig={{ idKey: "id", onDelete: (id) => apiClient.delete(`/enrollments/${id}`) }} />;
}
