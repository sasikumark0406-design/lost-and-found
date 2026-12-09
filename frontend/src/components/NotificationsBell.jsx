import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bell, Check, Sparkles } from "lucide-react";
import { apiService } from "../services/api";

export function NotificationsBell() {
  const [open, setOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const loadNotifications = useCallback(async () => {
    try {
      const res = await apiService.getNotifications();
      setNotifications(res.notifications || []);
      setUnreadCount(res.unread_count || 0);
    } catch {
      // Fail silently in navbar when backend is offline.
    }
  }, []);

  useEffect(() => {
    loadNotifications();
    const timer = setInterval(loadNotifications, 15000);
    return () => clearInterval(timer);
  }, [loadNotifications]);

  async function handleMarkRead(id) {
    try {
      await apiService.markNotificationRead(id);
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, is_read: true } : n))
      );
      setUnreadCount((prev) => Math.max(0, prev - 1));
    } catch {
      // Ignore transient mark-read errors.
    }
  }

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => {
          setOpen((prev) => !prev);
          if (!open) loadNotifications();
        }}
        className="relative rounded-xl bg-white/5 border border-white/10 p-2 text-slate-300 hover:bg-white/10 hover:text-white transition cursor-pointer"
        aria-label="Notifications"
      >
        <Bell className="w-4 h-4" />
        {unreadCount > 0 && (
          <span className="absolute -top-1 -right-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-violet-500 px-1 text-[10px] font-bold text-white">
            {unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-2xl glass-panel p-4 shadow-2xl z-50 space-y-3">
          <div className="flex items-center justify-between border-b border-slate-800 pb-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
              Match Notifications ({unreadCount} unread)
            </span>
            <Link
              to="/matches"
              onClick={() => setOpen(false)}
              className="text-[11px] font-semibold text-blue-400 hover:text-blue-300"
            >
              Open Matches →
            </Link>
          </div>

          {notifications.length === 0 ? (
            <p className="text-xs text-slate-400 py-4 text-center">
              No match notifications yet. Potential matches (&ge; 60%) appear here automatically.
            </p>
          ) : (
            <div className="max-h-72 overflow-y-auto space-y-2 pr-1">
              {notifications.slice(0, 8).map((n) => (
                <div
                  key={n.id}
                  className={`rounded-xl p-3 border text-xs space-y-1.5 ${
                    n.is_read
                      ? "bg-slate-900/50 border-slate-800 text-slate-400"
                      : "bg-blue-500/10 border-blue-500/30 text-slate-200"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="inline-flex items-center gap-1 font-semibold text-white">
                      <Sparkles className="w-3.5 h-3.5 text-violet-400 shrink-0" />
                      {n.title}
                    </span>
                    {!n.is_read && (
                      <button
                        type="button"
                        onClick={() => handleMarkRead(n.id)}
                        className="rounded-md bg-white/10 p-1 text-emerald-300 hover:bg-white/20 cursor-pointer"
                        title="Mark as read"
                      >
                        <Check className="w-3 h-3" />
                      </button>
                    )}
                  </div>
                  <p className="leading-relaxed text-[11px]">{n.message}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

