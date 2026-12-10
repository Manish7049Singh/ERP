import api from "./services/api";

type Query = Record<string, string | number | boolean | undefined>;

export const apiClient = {
  async get<T = unknown>(path: string, params?: Query): Promise<T> {
    return (await api.get<T>(path, { params })).data;
  },
  async post<T = unknown>(path: string, body?: unknown): Promise<T> {
    return (await api.post<T>(path, body)).data;
  },
  async put<T = unknown>(path: string, body?: unknown): Promise<T> {
    return (await api.put<T>(path, body)).data;
  },
  async patch<T = unknown>(path: string, body?: unknown): Promise<T> {
    return (await api.patch<T>(path, body)).data;
  },
  async delete<T = unknown>(path: string): Promise<T> {
    return (await api.delete<T>(path)).data;
  },
  async uploadFile<T = unknown>(path: string, data: FormData): Promise<T> {
    return (await api.post<T>(path, data)).data;
  },
};
