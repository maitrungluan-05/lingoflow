/**
 * LingoFlow — Application Router
 *
 * Defines all routes with:
 * - Lazy loading for every page (code splitting)
 * - Authentication guards (ProtectedRoute, AdminRoute)
 * - Error boundaries per route group
 */

import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import { useAuth } from "@/contexts/AuthContext";
import { PublicLayout } from "@/layouts/PublicLayout";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { ConversationLayout } from "@/layouts/ConversationLayout";

// ── Lazy Loaded Pages ──────────────────────────────────────────────────────
// Every route is a separate bundle chunk

// Public
const LandingPage        = lazy(() => import("@/pages/public/LandingPage"));
const LoginPage          = lazy(() => import("@/pages/public/LoginPage"));
const RegisterPage       = lazy(() => import("@/pages/public/RegisterPage"));
const VerifyEmailPage    = lazy(() => import("@/pages/public/VerifyEmailPage"));
const ForgotPasswordPage = lazy(() => import("@/pages/public/ForgotPasswordPage"));
const ResetPasswordPage  = lazy(() => import("@/pages/public/ResetPasswordPage"));

// App (authenticated)
const DashboardPage      = lazy(() => import("@/pages/app/DashboardPage"));
const OnboardingPage     = lazy(() => import("@/pages/app/OnboardingPage"));
const ScenariosPage      = lazy(() => import("@/pages/app/ScenariosPage"));
const ConversationPage   = lazy(() => import("@/pages/app/ConversationPage"));
const SummaryPage        = lazy(() => import("@/pages/app/SessionSummaryPage"));
const VocabularyPage     = lazy(() => import("@/pages/app/VocabularyPage"));
const ProgressPage       = lazy(() => import("@/pages/app/ProgressPage"));
const SettingsPage       = lazy(() => import("@/pages/app/SettingsPage"));

// Admin
const AdminDashboardPage = lazy(() => import("@/pages/admin/AdminDashboardPage"));
const AdminUsersPage     = lazy(() => import("@/pages/admin/AdminUsersPage"));
const AdminSessionsPage  = lazy(() => import("@/pages/admin/AdminSessionsPage"));
const AdminPromptsPage   = lazy(() => import("@/pages/admin/AdminPromptsPage"));
const AdminSystemPage    = lazy(() => import("@/pages/admin/AdminSystemPage"));

// Errors
const NotFoundPage       = lazy(() => import("@/pages/errors/NotFoundPage"));

// ── Loading Fallback ────────────────────────────────────────────────────────

function PageLoader() {
  return (
    <div className="flex h-screen items-center justify-center bg-surface-900">
      <div className="flex flex-col items-center gap-4">
        <div className="h-10 w-10 rounded-full border-2 border-primary-500 border-t-transparent animate-spin" />
        <p className="text-sm text-white/50">Loading...</p>
      </div>
    </div>
  );
}

// ── Route Guards ────────────────────────────────────────────────────────────

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return <PageLoader />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const { user, isLoading } = useAuth();
  if (isLoading) return <PageLoader />;
  if (!user) return <Navigate to="/login" replace />;
  if (!user.isAdmin) return <Navigate to="/dashboard" replace />;
  return <>{children}</>;
}

function PublicOnlyRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return <PageLoader />;
  if (isAuthenticated) return <Navigate to="/dashboard" replace />;
  return <>{children}</>;
}

// ── Router ──────────────────────────────────────────────────────────────────

export function AppRouter() {
  return (
    <Suspense fallback={<PageLoader />}>
      <Routes>
        {/* Public Routes */}
        <Route element={<PublicLayout />}>
          <Route index element={<LandingPage />} />
          <Route
            path="login"
            element={<PublicOnlyRoute><LoginPage /></PublicOnlyRoute>}
          />
          <Route
            path="register"
            element={<PublicOnlyRoute><RegisterPage /></PublicOnlyRoute>}
          />
          <Route path="verify-email" element={<VerifyEmailPage />} />
          <Route path="forgot-password" element={<ForgotPasswordPage />} />
          <Route path="reset-password" element={<ResetPasswordPage />} />
        </Route>

        {/* Authenticated App Routes */}
        <Route
          element={
            <ProtectedRoute>
              <DashboardLayout />
            </ProtectedRoute>
          }
        >
          <Route path="dashboard" element={<DashboardPage />} />
          <Route path="onboarding" element={<OnboardingPage />} />
          <Route path="scenarios" element={<ScenariosPage />} />
          <Route path="vocabulary" element={<VocabularyPage />} />
          <Route path="progress" element={<ProgressPage />} />
          <Route path="settings" element={<SettingsPage />} />
        </Route>

        {/* Conversation (minimal layout) */}
        <Route
          element={
            <ProtectedRoute>
              <ConversationLayout />
            </ProtectedRoute>
          }
        >
          <Route path="conversation/:sessionId" element={<ConversationPage />} />
          <Route path="conversation/:sessionId/summary" element={<SummaryPage />} />
        </Route>

        {/* Admin Routes */}
        <Route path="admin" element={<AdminRoute><DashboardLayout /></AdminRoute>}>
          <Route index element={<AdminDashboardPage />} />
          <Route path="users" element={<AdminUsersPage />} />
          <Route path="sessions" element={<AdminSessionsPage />} />
          <Route path="prompts" element={<AdminPromptsPage />} />
          <Route path="system" element={<AdminSystemPage />} />
        </Route>

        {/* Fallbacks */}
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Suspense>
  );
}
