/**
 * LingoFlow — Conversation Layout
 * Minimal full-screen shell for the conversation UI.
 */

import { Outlet, useNavigate } from "react-router-dom";
import { ArrowLeft } from "lucide-react";

export function ConversationLayout() {
  const navigate = useNavigate();

  return (
    <div className="flex h-screen flex-col bg-surface-900">
      {/* Minimal header */}
      <header className="flex items-center gap-4 border-b border-white/10 px-6 py-4">
        <button
          onClick={() => navigate("/scenarios")}
          id="conversation-back-btn"
          className="btn-ghost px-3 py-2"
          aria-label="Back to scenarios"
        >
          <ArrowLeft className="h-4 w-4" />
          <span className="text-sm">Back</span>
        </button>
        <div className="flex-1 text-center">
          <span className="text-sm font-medium text-gradient">LingoFlow</span>
        </div>
        <div className="w-20" /> {/* Spacer for centering */}
      </header>

      <main className="flex-1 overflow-hidden">
        <Outlet />
      </main>
    </div>
  );
}
