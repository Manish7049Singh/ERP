import { apiClient } from "./client";

export interface FacultyRecord {
  id: number;
  faculty_id: string;
  name: string;
  email: string;
  phone: string;
  department: string;
  designation: string;
}

export function getCurrentFacultyRecord() {
  return apiClient.get<FacultyRecord>("/faculty/me");
}
