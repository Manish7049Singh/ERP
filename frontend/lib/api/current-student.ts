import { apiClient } from "./client";

export interface StudentRecord {
  id: number;
  student_id: string;
  name: string;
  email: string;
  phone: string;
  department: string;
  year: number;
}

export function getCurrentStudentRecord() {
  return apiClient.get<StudentRecord>("/students/me");
}
