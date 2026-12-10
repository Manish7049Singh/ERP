"use client";

import { ApiListPage } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";
import { getCurrentFacultyRecord } from "@/lib/api/current-faculty";

export default function DepartmentDirectoryPage() {
  return <ApiListPage title="Department courses" description="Records associated with your faculty department." serverSearch
    columns={["name","course_code","semester","credits"]} fetchData={async (query) => {
      const faculty = await getCurrentFacultyRecord();
      return apiClient.get("/courses/", { ...query, department: faculty.department });
    }} />;
}
