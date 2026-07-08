/**
 * LingoFlow — Auth Context
 *
 * Provides authentication state and actions to the entire application.
 *
 * Security design:
 * - Access token stored in memory only (this context) — never localStorage
 * - Refresh token is an HttpOnly cookie — browser sends it automatically
 * - On app boot: attempt silent refresh to restore session
 * - On 'auth:logout' event: clear state and redirect
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useNavigate } from "react-router-dom";

import apiClient, { setAccessToken } from "@/services/api";
import type { AuthState, LoginRequest, RegisterRequest, User } from "@/types/auth.types";

// ── Context Shape ──────────────────────────────────────────────────────────

interface AuthContextValue extends AuthState {
  login: (credentials: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<{ requiresVerification: boolean }>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

// ── Provider ───────────────────────────────────────────────────────────────

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const navigate = useNavigate();
  const bootstrapAttempted = useRef(false);

  // ── Bootstrap: silent token refresh on app load ─────────────────────────
  useEffect(() => {
    if (bootstrapAttempted.current) return;
    bootstrapAttempted.current = true;

    const bootstrap = async () => {
      try {
        // Attempt to refresh using HttpOnly cookie (browser sends it automatically)
        const { data } = await apiClient.post<{
          access_token: string;
          user: User;
        }>("/auth/refresh");
        setAccessToken(data.access_token);
        setUser(data.user);
      } catch {
        // No valid session — user needs to log in
        setAccessToken(null);
        setUser(null);
      } finally {
        setIsLoading(false);
      }
    };

    void bootstrap();
  }, []);

  // ── Listen for forced logout events (from API interceptor) ──────────────
  useEffect(() => {
    const handleLogout = () => {
      setUser(null);
      setAccessToken(null);
      navigate("/login", { replace: true });
    };

    window.addEventListener("auth:logout", handleLogout);
    return () => window.removeEventListener("auth:logout", handleLogout);
  }, [navigate]);

  // ── Auth Actions ─────────────────────────────────────────────────────────

  const login = useCallback(async (credentials: LoginRequest) => {
    const { data } = await apiClient.post<{
      access_token: string;
      user: User;
    }>("/auth/login", credentials);
    setAccessToken(data.access_token);
    setUser(data.user);
  }, []);

  const register = useCallback(async (formData: RegisterRequest) => {
    await apiClient.post("/auth/register", {
      email: formData.email,
      password: formData.password,
      display_name: formData.displayName,
      native_language: formData.nativeLanguage,
      target_language: formData.targetLanguage,
      proficiency_level: formData.proficiencyLevel,
      timezone: formData.timezone,
    });
    return { requiresVerification: true };
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiClient.post("/auth/logout");
    } finally {
      setAccessToken(null);
      setUser(null);
      navigate("/login", { replace: true });
    }
  }, [navigate]);

  const refreshUser = useCallback(async () => {
    const { data } = await apiClient.get<User>("/users/me");
    setUser(data);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: user !== null,
        isLoading,
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// ── Hook ───────────────────────────────────────────────────────────────────

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within <AuthProvider>");
  }
  return ctx;
}
