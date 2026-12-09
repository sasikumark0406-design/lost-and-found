import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Bell,
  Bot,
  CheckCircle2,
  Loader2,
  PackageCheck,
  PackagePlus,
  RefreshCw,
  SearchCheck,
  Sparkles,
  User,
} from "lucide-react";
import { ApiStatusBadge } from "../components/ApiStatusBadge";
import { ItemCard } from "../components/ItemCard";
import { ItemDetailModal } from "../components/ItemDetailModal";
import { StatCard } from "../components/StatCard";
import { useAuth } from "../context/AuthContext";
import { apiService } from "../services/api";

const DEMO_SAMPLE_ITEMS = [
  {
    id: "DEMO-L-001",
    item_type: "lost",
    status: "open",
    item_name: "Black Backpack (Sample)",
    category: "bags",
    description:
      "Demonstration sample entry showing how a lost report appears before live items are submitted.",
    event_date: "2026-12-09",
    event_time: "09:45",
    location: "Innovation Hub · Table 4",
    isDemo: true,
    extension_metadata: {
      matching_status: "ai_indexed",
      embedding_ready: true,
      match_candidates_count: 0,
    },
  },
  {
    id: "DEMO-F-002",
    item_type: "found",
    status: "open",
    item_name: "Dark School Bag (Sample)",
    category: "bags",
    description:
      "Demonstration sample entry showing how a found item report appears in recent activity.",
    event_date: "2026-12-09",
    event_time: "11:20",
    location: "Main Auditorium Lobby",
    isDemo: true,
    extension_metadata: {
      matching_status: "ai_indexed",
      embedding_ready: true,
      match_candidates_count: 0,
    },
  },
];

export function DashboardPage() {
  const { user } = useAuth();
  const [healthStatus, setHealthStatus] = useState("loading");
  const [healthData, setHealthData] = useState(null);
  const [healthError, setHealthError] = useState("");

  const [items, setItems] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [stats, setStats] = useState({
    lost_count: 0,
    found_count: 0,
    potential_matches_count: 0,
    recovered_count: 0,
  });
  const [itemsLoading, setItemsLoading] = useState(true);
  const [itemsError, setItemsError] = useState("");
  const [selectedItem, setSelectedItem] = useState(null);

  const loadDashboardData = useCallback(async () => {
    setHealthStatus("loading");
    setHealthError("");
    setItemsLoading(true);
    setItemsError("");

    const [healthResult, itemsResult, notifResult] = await Promise.allSettled([
      apiService.checkHealth(),
      apiService.getItems(),
      apiService.getNotifications(),
    ]);

    if (healthResult.status === "fulfilled") {
      setHealthData(healthResult.value);
      setHealthStatus("online");
    } else {
      setHealthData(null);
      setHealthStatus("offline");
      setHealthError(healthResult.reason?.message || "Backend health check failed.");
    }

    if (itemsResult.status === "fulfilled") {
      setItems(itemsResult.value.items || []);
      setStats(
        itemsResult.value.stats || {
          lost_count: 0,
          found_count: 0,
          potential_matches_count: 0,
          recovered_count: 0,
        }
      );
    } else {
      setItemsError(itemsResult.reason?.message || "Unable to fetch items from backend.");
    }

    if (notifResult.status === "fulfilled") {
      setNotifications(notifResult.value.notifications || []);
    }

    setItemsLoading(false);
  }, []);

  useEffect(() => {
    loadDashboardData();
  }, [loadDashboardData]);

  const showingDemoFallback = !itemsLoading && !itemsError && items.length === 0;
  const recentActivity = showingDemoFallback ? DEMO_SAMPLE_ITEMS : items.slice(0, 6);

  return (
    <div className="space-y-8">
      {/* Header + API Health */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-blue-400">
            AI Command Center
          </p>
          <h1 className="mt-1 text-3xl font-bold font-display text-white">
            {user ? `Welcome, ${user.name}` : "Detective Dashboard"}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Live overview of reported items, multimodal AI matches, and backend connectivity.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <ApiStatusBadge
            status={healthStatus}
            healthData={healthData}
            error={healthError}
            onRefresh={loadDashboardData}
          />
          <button
            type="button"
            onClick={loadDashboardData}
            disabled={itemsLoading}
            className="inline-flex items-center gap-2 rounded-xl bg-white/5 border border-white/10 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-white/10 disabled:opacity-50 cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${itemsLoading ? "animate-spin" : ""}`} />
            Refresh Data
          </button>
        </div>
      </div>

      {healthStatus === "offline" && (
        <div className="rounded-2xl bg-rose-500/10 border border-rose-500/30 p-4 flex items-start gap-3 text-sm text-rose-200">
          <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold">Backend Connection Unavailable</p>
            <p className="text-xs text-rose-300/90 mt-1">{healthError}</p>
          </div>
        </div>
      )}

      {/* Statistics Grid */}
      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-5">
        <StatCard
          title="Lost Items"
          value={stats.lost_count}
          subtitle="Active lost reports"
          icon={SearchCheck}
          accent="blue"
          loading={itemsLoading}
        />
        <StatCard
          title="Found Items"
          value={stats.found_count}
          subtitle="Logged found items"
          icon={PackageCheck}
          accent="amber"
          loading={itemsLoading}
        />
        <StatCard
          title="Potential Matches"
          value={stats.potential_matches_count}
          subtitle="High & Possible AI matches"
          icon={Sparkles}
          accent="violet"
          loading={itemsLoading}
        />
        <StatCard
          title="Recovered Items"
          value={stats.recovered_count}
          subtitle="Closed & returned cases"
          icon={CheckCircle2}
          accent="emerald"
          loading={itemsLoading}
        />
      </section>

      {notifications.length > 0 && (
        <section className="glass-panel rounded-3xl p-5 space-y-3 border-violet-500/30">
          <div className="flex items-center justify-between">
            <span className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-violet-300">
              <Bell className="w-4 h-4" />
              Latest AI Match Alerts ({notifications.filter((n) => !n.is_read).length} unread)
            </span>
            <Link
              to="/matches"
              className="text-xs font-semibold text-blue-400 hover:text-blue-300"
            >
              Inspect Matches →
            </Link>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {notifications.slice(0, 2).map((n) => (
              <div
                key={n.id}
                className="rounded-2xl bg-slate-900/75 border border-slate-800 p-3.5 text-xs space-y-1"
              >
                <p className="font-semibold text-white">{n.title}</p>
                <p className="text-slate-400">{n.message}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Quick Actions + Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <aside className="lg:col-span-4 glass-panel rounded-3xl p-6 space-y-4">
          <div>
            <h2 className="text-lg font-bold font-display text-white">Quick Actions</h2>
            <p className="text-xs text-slate-400 mt-1">
              Submit reports or inspect multimodal AI match scores.
            </p>
          </div>

          <div className="space-y-3">
            <Link
              to="/report-lost"
              className="flex items-center justify-between rounded-2xl bg-gradient-to-r from-blue-600/90 to-violet-600/90 p-4 text-white hover:from-blue-500 hover:to-violet-500 transition shadow-lg shadow-blue-600/20"
            >
              <div className="flex items-center gap-3">
                <SearchCheck className="w-5 h-5" />
                <div>
                  <p className="text-sm font-semibold">Report Lost Item</p>
                  <p className="text-[11px] text-blue-100/80">Log missing item &amp; photo</p>
                </div>
              </div>
              <span className="text-xs font-semibold">→</span>
            </Link>

            <Link
              to="/report-found"
              className="flex items-center justify-between rounded-2xl bg-slate-900/80 border border-slate-700/80 p-4 text-slate-100 hover:border-cyan-500/50 hover:bg-slate-800/80 transition"
            >
              <div className="flex items-center gap-3">
                <PackagePlus className="w-5 h-5 text-cyan-400" />
                <div>
                  <p className="text-sm font-semibold">Report Found Item</p>
                  <p className="text-[11px] text-slate-400">Register discovered item</p>
                </div>
              </div>
              <span className="text-xs text-cyan-400 font-semibold">→</span>
            </Link>

            <Link
              to="/matches"
              className="flex items-center justify-between rounded-2xl bg-slate-900/80 border border-slate-700/80 p-4 text-slate-100 hover:border-violet-500/50 hover:bg-slate-800/80 transition"
            >
              <div className="flex items-center gap-3">
                <Sparkles className="w-5 h-5 text-violet-400" />
                <div>
                  <p className="text-sm font-semibold">AI Match Center</p>
                  <p className="text-[11px] text-slate-400">Compare lost &amp; found items</p>
                </div>
              </div>
              <span className="text-xs text-violet-400 font-semibold">→</span>
            </Link>

            <Link
              to="/recovery"
              className="flex items-center justify-between rounded-2xl bg-slate-900/80 border border-slate-700/80 p-4 text-slate-100 hover:border-emerald-500/50 hover:bg-slate-800/80 transition"
            >
              <div className="flex items-center gap-3">
                <Bot className="w-5 h-5 text-emerald-400" />
                <div>
                  <p className="text-sm font-semibold">Multi-Agent Recovery</p>
                  <p className="text-[11px] text-slate-400">Ownership verification &amp; pickup</p>
                </div>
              </div>
              <span className="text-xs text-emerald-400 font-semibold">→</span>
            </Link>

            <Link
              to="/profile"
              className="flex items-center justify-between rounded-2xl bg-slate-900/80 border border-slate-700/80 p-4 text-slate-100 hover:border-blue-500/50 hover:bg-slate-800/80 transition"
            >
              <div className="flex items-center gap-3">
                <User className="w-5 h-5 text-blue-400" />
                <div>
                  <p className="text-sm font-semibold">Investigator Profile</p>
                  <p className="text-[11px] text-slate-400">Browse all reported items</p>
                </div>
              </div>
              <span className="text-xs text-blue-400 font-semibold">→</span>
            </Link>
          </div>
        </aside>

        <section className="lg:col-span-8 glass-panel rounded-3xl p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold font-display text-white">Recent Activity</h2>
              <p className="text-xs text-slate-400 mt-0.5">
                {showingDemoFallback
                  ? "No live reports submitted yet — showing clearly labeled demonstration data."
                  : `Showing ${recentActivity.length} most recent live report(s) from the backend.`}
              </p>
            </div>
            <Link
              to="/profile"
              className="text-xs font-semibold text-blue-400 hover:text-blue-300"
            >
              View all items →
            </Link>
          </div>

          {itemsLoading ? (
            <div className="py-12 flex flex-col items-center justify-center text-slate-400 gap-3">
              <Loader2 className="w-7 h-7 animate-spin text-blue-400" />
              <span className="text-xs">Loading recent activity from FastAPI...</span>
            </div>
          ) : itemsError ? (
            <div className="rounded-2xl bg-rose-500/10 border border-rose-500/30 p-5 text-xs text-rose-200">
              {itemsError}
            </div>
          ) : (
            <div className="space-y-3">
              {recentActivity.map((item) => (
                <ItemCard key={item.id} item={item} onSelect={setSelectedItem} />
              ))}
            </div>
          )}
        </section>
      </div>

      <ItemDetailModal item={selectedItem} onClose={() => setSelectedItem(null)} />
    </div>
  );
}
