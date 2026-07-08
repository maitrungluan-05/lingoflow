/**
 * LingoFlow — Application Root
 *
 * Assembles all providers in the correct order.
 * Provider order matters: inner providers can access outer provider context.
 *
 * Order:
 * 1. Router (needed by AuthProvider for navigation)
 * 2. QueryClient (global data fetching)
 * 3. AuthProvider (session management)
 */

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ReactQueryDevtools } from "@tanstack/react-query-devtools";

import { AuthProvider } from "@/contexts/AuthContext";
import { AppRouter } from "@/routes";
import "@/index.css";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5,     // 5 minutes — most data is relatively stable
      gcTime: 1000 * 60 * 10,       // 10 minutes garbage collection
      retry: (failureCount, error) => {
        // Don't retry auth errors or 404s
        if (error instanceof Error && "statusCode" in error) {
          const status = (error as { statusCode: number }).statusCode;
          if (status === 401 || status === 403 || status === 404) return false;
        }
        return failureCount < 2;
      },
      refetchOnWindowFocus: false,   // Too aggressive for a learning app
    },
    mutations: {
      retry: false,
    },
  },
});

const container = document.getElementById("root");
if (!container) throw new Error("Root element not found");

createRoot(container).render(
  <StrictMode>
    <BrowserRouter>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <AppRouter />
        </AuthProvider>
        {import.meta.env.DEV && <ReactQueryDevtools initialIsOpen={false} />}
      </QueryClientProvider>
    </BrowserRouter>
  </StrictMode>
);
