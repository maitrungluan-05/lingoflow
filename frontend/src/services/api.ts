/**
 * LingoFlow — Axios API Client
 *
 * Central HTTP client with:
 * - Automatic Bearer token injection
 * - 401 → automatic token refresh
 * - Structured error normalization
 * - Request correlation ID forwarding
 *
 * Auth strategy: access token lives in memory (in AuthContext),
 * refresh token is an HttpOnly cookie sent automatically by the browser.
 */

import axios, {
  type AxiosError,
  type AxiosInstance,
  type AxiosRequestConfig,
  type InternalAxiosRequestConfig,
} from "axios";
import { config } from "@/config/env";

// ── API Error Shape (RFC 7807) ─────────────────────────────────────────────

export interface APIError {
  type: string;
  title: string;
  status: number;
  detail: string;
  instance: string;
  errors?: Array<{ field: string; message: string }>;
  request_id?: string;
}

export class LingoFlowAPIError extends Error {
  constructor(
    public readonly apiError: APIError,
    public readonly statusCode: number
  ) {
    super(apiError.detail);
    this.name = "LingoFlowAPIError";
  }

  get errorCode(): string {
    return this.apiError.type.split("/").pop() ?? "unknown";
  }

  get fieldErrors(): Record<string, string> {
    return Object.fromEntries(
      (this.apiError.errors ?? []).map((e) => [e.field, e.message])
    );
  }
}

// ── Token Management ───────────────────────────────────────────────────────
// Access token lives in memory only (not localStorage — XSS protection)
let _accessToken: string | null = null;

export function setAccessToken(token: string | null): void {
  _accessToken = token;
}

export function getAccessToken(): string | null {
  return _accessToken;
}

// ── Axios Instance ─────────────────────────────────────────────────────────

const apiClient: AxiosInstance = axios.create({
  baseURL: config.apiBaseUrl,
  withCredentials: true,    // Send HttpOnly refresh token cookie automatically
  timeout: 30_000,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

// ── Request Interceptor: inject access token ───────────────────────────────

apiClient.interceptors.request.use(
  (requestConfig: InternalAxiosRequestConfig) => {
    const token = getAccessToken();
    if (token && requestConfig.headers) {
      requestConfig.headers["Authorization"] = `Bearer ${token}`;
    }
    return requestConfig;
  },
  (error) => Promise.reject(error)
);

// ── Response Interceptor: handle 401 → refresh ────────────────────────────

let _isRefreshing = false;
let _refreshQueue: Array<(token: string | null) => void> = [];

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as AxiosRequestConfig & {
      _retried?: boolean;
    };

    // If 401 and not a refresh request itself and not already retried
    if (
      error.response?.status === 401 &&
      !originalRequest._retried &&
      !originalRequest.url?.includes("/auth/refresh")
    ) {
      originalRequest._retried = true;

      if (_isRefreshing) {
        // Queue this request until refresh completes
        return new Promise((resolve, reject) => {
          _refreshQueue.push((newToken) => {
            if (newToken && originalRequest.headers) {
              originalRequest.headers["Authorization"] = `Bearer ${newToken}`;
              resolve(apiClient(originalRequest));
            } else {
              reject(error);
            }
          });
        });
      }

      _isRefreshing = true;

      try {
        const { data } = await apiClient.post<{
          access_token: string;
          refresh_token?: string;
        }>("/auth/refresh");

        setAccessToken(data.access_token);
        _refreshQueue.forEach((cb) => cb(data.access_token));
        _refreshQueue = [];

        if (originalRequest.headers) {
          originalRequest.headers["Authorization"] = `Bearer ${data.access_token}`;
        }
        return apiClient(originalRequest);
      } catch (refreshError) {
        _refreshQueue.forEach((cb) => cb(null));
        _refreshQueue = [];
        setAccessToken(null);
        // Redirect to login — handled by AuthContext listener
        window.dispatchEvent(new Event("auth:logout"));
        return Promise.reject(refreshError);
      } finally {
        _isRefreshing = false;
      }
    }

    // Normalize error into LingoFlowAPIError
    if (error.response?.data) {
      const apiError = error.response.data as APIError;
      return Promise.reject(
        new LingoFlowAPIError(apiError, error.response.status)
      );
    }

    return Promise.reject(error);
  }
);

export default apiClient;
