import { authService } from "@/lib/api/services/auth";

export const authApi = {
  login: authService.login,
  logout: authService.logout,
  getCurrentUser: authService.me,
};
