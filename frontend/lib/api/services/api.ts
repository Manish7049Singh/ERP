import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import { API_URL, API_ENDPOINTS, REQUEST_TIMEOUT } from "@/config/api";

type RetryConfig = InternalAxiosRequestConfig & { retried?: boolean };
type Tokens = { accessToken: string; refreshToken: string };

const api = axios.create({ baseURL: API_URL, timeout: REQUEST_TIMEOUT });
let renewal: Promise<Tokens> | null = null;

export function apiErrorMessage(error: unknown, fallback = "The request could not be completed."): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data;
    if (typeof data?.detail === "string") return data.detail;
    const details = data?.details ?? data?.detail;
    if (Array.isArray(details) && typeof details[0]?.msg === "string") {
      const field = details[0].loc?.at(-1);
      return field && field !== "body" ? `${String(field).replaceAll("_", " ")}: ${details[0].msg}` : details[0].msg;
    }
    return typeof data?.message === "string" ? data.message : error.response ? fallback : "Could not reach the ERP API.";
  }
  return error instanceof Error ? error.message : fallback;
}

api.interceptors.request.use((config) => {
  const token = typeof window !== "undefined" ? localStorage.getItem("accessToken") : null;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(undefined, async (error: AxiosError) => {
  const request = error.config as RetryConfig | undefined;
  if (typeof window === "undefined" || error.response?.status !== 401 || !request || request.retried
      || request.url === API_ENDPOINTS.AUTH.LOGIN || request.url === API_ENDPOINTS.AUTH.REFRESH) throw error;

  const refreshToken = localStorage.getItem("refreshToken");
  if (!refreshToken) throw error;
  request.retried = true;
  const activeToken = localStorage.getItem("accessToken");
  if (activeToken && request.headers.Authorization !== `Bearer ${activeToken}`) return api(request);

  renewal ??= axios.post<Tokens>(`${API_URL}${API_ENDPOINTS.AUTH.REFRESH}`, { refreshToken }, { timeout: REQUEST_TIMEOUT })
    .then(({ data }) => {
      if (localStorage.getItem("refreshToken") !== refreshToken) throw new Error("Session changed");
      localStorage.setItem("accessToken", data.accessToken);
      localStorage.setItem("refreshToken", data.refreshToken);
      return data;
    })
    .catch((error) => {
      if (localStorage.getItem("refreshToken") === refreshToken) {
        localStorage.removeItem("accessToken");
        localStorage.removeItem("refreshToken");
        window.dispatchEvent(new Event("erp-session-expired"));
      }
      throw error;
    })
    .finally(() => { renewal = null; });
  await renewal;
  return api(request);
});

export default api;
