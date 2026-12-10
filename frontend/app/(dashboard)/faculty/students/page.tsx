"use client";

import { ApiListPage } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";
import { getCurrentFacultyRecord } from "@/lib/api/current-faculty";

export default function DepartmentDirectoryPage() {
  return <ApiListPage title="Department students" description="Records associated with your faculty department." serverSearch
    columns={["name","student_id","email","year"]} fetchData={async (query) => {
      const faculty = await getCurrentFacultyRecord();
      return apiClient.get("/students/", { ...query, department: faculty.department });
    }} />;
}
