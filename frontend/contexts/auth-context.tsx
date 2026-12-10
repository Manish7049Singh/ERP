"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { LoaderCircle } from "lucide-react";
import type { AuthState, LoginCredentials, UserRole } from "@/types";
import { authApi } from "@/lib/api";

interface AuthContextType extends AuthState {
  login: (credentials: LoginCredentials) => Promise<void>;
  logout: () => Promise<void>;
  checkAuth: () => Promise<void>;
}

const anonymous: AuthState = { user: null, token: null, isAuthenticated: false, isLoading: false };
const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({ ...anonymous, isLoading: true });
  const router = useRouter();

  const checkAuth = useCallback(async () => {
    if (!localStorage.getItem("accessToken")) {
      setState(anonymous);
      return;
    }
    try {
      const user = await authApi.getCurrentUser();
      const token = localStorage.getItem("accessToken");
      if (token) setState({ user, token, isAuthenticated: true, isLoading: false });
    } catch {
      setState(anonymous);
    }
  }, []);

  useEffect(() => {
    const expire = () => setState(anonymous);
    window.addEventListener("erp-session-expired", expire);
    void checkAuth();
    return () => window.removeEventListener("erp-session-expired", expire);
  }, [checkAuth]);

  const login = useCallback(async (credentials: LoginCredentials) => {
    const session = await authApi.login(credentials);
    localStorage.setItem("accessToken", session.accessToken);
    localStorage.setItem("refreshToken", session.refreshToken);
    setState({ user: session.user, token: session.accessToken, isAuthenticated: true, isLoading: false });
    router.replace(`/${session.user.role}`);
  }, [router]);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // Clear the local session even when the API is unavailable.
    } finally {
      localStorage.removeItem("accessToken");
      localStorage.removeItem("refreshToken");
      setState(anonymous);
      router.replace("/login");
    }
  }, [router]);

  return <AuthContext.Provider value={{ ...state, login, logout, checkAuth }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error("useAuth must be used within an AuthProvider");
  return auth;
}

export function AuthGuard({ children, allowedRoles, fallback }: {
  children: ReactNode;
  allowedRoles?: UserRole[];
  fallback?: ReactNode;
}) {
  const { isAuthenticated, isLoading, user } = useAuth();
  const router = useRouter();
  const allowed = !!user && (!allowedRoles || allowedRoles.includes(user.role));

  useEffect(() => {
    if (isLoading) return;
    if (!isAuthenticated) router.replace("/login");
    else if (!allowed) router.replace("/unauthorized");
  }, [isLoading, isAuthenticated, allowed, router]);

  if (isLoading || !isAuthenticated || !allowed) {
    return fallback ?? <div className="grid min-h-screen place-items-center" role="status"><LoaderCircle className="size-7 animate-spin text-primary" aria-label="Loading workspace" /></div>;
  }
  return children;
}
