/**
 * LingoFlow — Environment Configuration
 *
 * All environment variables are accessed through this module.
 * Never use import.meta.env directly in components.
 * This provides a typed, centralized config with validation.
 */

function requireEnv(key: string): string {
  const value = import.meta.env[key];
  if (!value) {
    throw new Error(
      `Missing required environment variable: ${key}. ` +
      `Check your .env.local file.`
    );
  }
  return value;
}

const defaultApiBaseUrl = "http://localhost:8000/api/v1";

export const config = {
  apiBaseUrl: import.meta.env.PROD
    ? requireEnv("VITE_API_BASE_URL")
    : import.meta.env["VITE_API_BASE_URL"] ?? defaultApiBaseUrl,
  environment: import.meta.env.MODE as "development" | "staging" | "production",
  isDevelopment: import.meta.env.DEV,
  isProduction: import.meta.env.PROD,
} as const;

export type Config = typeof config;
