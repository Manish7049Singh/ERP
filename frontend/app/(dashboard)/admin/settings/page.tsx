"use client";

import { ApiListPage } from "@/components/shared/api-list-page";
import { apiClient } from "@/lib/api";

export default function AccountsPage() {
  return <ApiListPage title="User accounts" description="Provision sign-in accounts and assign workspace roles."
    fetchData={(query) => apiClient.get("/users/", query)} columns={["name", "email", "role"]}
    createConfig={{
      label: "Create account",
      fields: [
        { key: "name", label: "Full name" },
        { key: "email", label: "Email", type: "email" },
        { key: "role", label: "Role", options: ["student", "faculty", "accountant", "admin"].map((value) => ({ value, label: value[0].toUpperCase() + value.slice(1) })) },
        { key: "password", label: "Initial password", type: "password" },
      ],
      onCreate: (payload) => apiClient.post("/auth/register", payload),
    }} />;
}
