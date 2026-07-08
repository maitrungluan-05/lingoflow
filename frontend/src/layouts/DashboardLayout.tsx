/**
 * LingoFlow — Dashboard Layout
 * Main app shell with sidebar navigation for authenticated users.
 */

import { Outlet, NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  MessageSquare,
  BookOpen,
  TrendingUp,
  Settings,
  LogOut,
  Flame,
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";

const navItems = [
  { to: "/dashboard",  icon: LayoutDashboard, label: "Dashboard" },
  { to: "/scenarios",  icon: MessageSquare,   label: "Practice"  },
  { to: "/vocabulary", icon: BookOpen,        label: "Vocabulary" },
  { to: "/progress",   icon: TrendingUp,      label: "Progress"  },
  { to: "/settings",   icon: Settings,        label: "Settings"  },
];

export function DashboardLayout() {
  const { user, logout } = useAuth();

  return (
    <div className="flex h-screen overflow-hidden bg-surface-900">
      {/* Sidebar */}
      <aside className="flex w-64 flex-col border-r border-white/10 bg-surface-800">
        {/* Logo */}
        <div className="flex items-center gap-3 px-6 py-5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-primary-500 to-purple-600 shadow-glow-primary">
            <span className="text-lg font-bold">L</span>
          </div>
          <span className="text-lg font-semibold text-gradient">LingoFlow</span>
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1 px-3 py-4">
          {navItems.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-4 py-2.5 text-sm font-medium transition-all duration-150 ${
                  isActive
                    ? "bg-primary-500/20 text-primary-400"
                    : "text-white/60 hover:bg-white/8 hover:text-white"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* User Section */}
        <div className="border-t border-white/10 p-4">
          <div className="flex items-center gap-3 rounded-xl px-3 py-2.5">
            <div className="h-8 w-8 rounded-full bg-primary-500/30 flex items-center justify-center text-sm font-semibold text-primary-400">
              {user?.displayName?.[0]?.toUpperCase() ?? "U"}
            </div>
            <div className="flex-1 min-w-0">
              <p className="truncate text-sm font-medium text-white">
                {user?.displayName}
              </p>
              <p className="truncate text-xs text-white/50">
                {user?.subscription?.tier ?? "Free"}
              </p>
            </div>
            <button
              onClick={logout}
              id="sidebar-logout-btn"
              className="rounded-lg p-1.5 text-white/40 hover:bg-white/10 hover:text-white transition-colors"
              aria-label="Log out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  );
}
