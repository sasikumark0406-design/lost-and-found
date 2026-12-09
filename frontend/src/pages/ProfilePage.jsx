import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  Calendar,
  Loader2,
  Mail,
  RefreshCw,
  Search,
  Shield,
  User,
} from "lucide-react";
import { ItemCard } from "../components/ItemCard";
import { ItemDetailModal } from "../components/ItemDetailModal";
import { useAuth } from "../context/AuthContext";
import { apiService } from "../services/api";

export function ProfilePage() {
  const { user, isAuthenticated, loginDemoUser } = useAuth();
  const [items, setItems] = useState([]);
  const [filterType, setFilterType] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedItem, setSelectedItem] = useState(null);

  const fetchReportedItems = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const filters = {};
      if (filterType !== "all") filters.item_type = filterType;
      if (searchQuery.trim()) filters.search = searchQuery.trim();
      const data = await apiService.getItems(filters);
      setItems(data.items || []);
    } catch (err) {
      setError(err.message || "Unable to load reported items.");
    } finally {
      setLoading(false);
    }
  }, [filterType, searchQuery]);

  useEffect(() => {
    fetchReportedItems();
  }, [fetchReportedItems]);

  return (
    <div className="space-y-8">
      {/* User Card */}
      <section className="glass-panel rounded-3xl p-6 sm:p-8">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-center gap-4">
            <div className="h-16 w-16 rounded-2xl bg-gradient-to-br from-blue-600 to-violet-600 flex items-center justify-center text-white shadow-lg shadow-blue-600/25 shrink-0">
              <User className="w-8 h-8" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-2xl font-bold font-display text-white">
                  {isAuthenticated ? user.name : "Guest Investigator"}
                </h1>
                <span className="inline-flex items-center gap-1 rounded-full bg-blue-500/15 border border-blue-500/30 px-2.5 py-0.5 text-[11px] font-medium text-blue-300">
                  <Shield className="w-3 h-3" />
                  {isAuthenticated ? user.role : "Guest Session"}
                </span>
              </div>

              <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-slate-400">
                <span className="inline-flex items-center gap-1.5">
                  <Mail className="w-3.5 h-3.5 text-blue-400" />
                  {isAuthenticated ? user.email : "Not signed in (local Part 1 session)"}
                </span>
                {isAuthenticated && (
                  <span className="inline-flex items-center gap-1.5">
                    <Calendar className="w-3.5 h-3.5 text-violet-400" />
                    Member since {user.joinedAt}
                  </span>
                )}
              </div>
            </div>
          </div>

          {!isAuthenticated && (
            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={loginDemoUser}
                className="rounded-xl bg-white/5 border border-white/10 px-4 py-2 text-xs font-semibold text-slate-200 hover:bg-white/10 transition cursor-pointer"
              >
                Use Demo Account
              </button>
              <Link
                to="/login"
                className="rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2 text-xs font-semibold text-white hover:from-blue-500 hover:to-violet-500 transition"
              >
                Sign In
              </Link>
            </div>
          )}
        </div>
      </section>

      {/* Reported Items */}
      <section className="glass-panel rounded-3xl p-6 sm:p-8 space-y-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold font-display text-white">Reported Items Registry</h2>
            <p className="text-xs text-slate-400 mt-1">
              Live items fetched from <span className="font-mono text-slate-300">GET /api/items</span>.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="inline-flex rounded-xl bg-slate-900/90 border border-slate-800 p-1">
              {[
                { key: "all", label: "All" },
                { key: "lost", label: "Lost" },
                { key: "found", label: "Found" },
              ].map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => setFilterType(tab.key)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium transition cursor-pointer ${
                    filterType === tab.key
                      ? "bg-blue-600 text-white"
                      : "text-slate-400 hover:text-white"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <div className="relative">
              <Search className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search items or location..."
                className="rounded-xl bg-slate-950/80 border border-slate-700/80 pl-9 pr-3.5 py-2 text-xs text-white placeholder:text-slate-500 focus:border-blue-500 focus:outline-none"
              />
            </div>

            <button
              type="button"
              onClick={fetchReportedItems}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-xl bg-white/5 border border-white/10 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-white/10 cursor-pointer"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        </div>

        {loading ? (
          <div className="py-12 flex flex-col items-center justify-center text-slate-400 gap-3">
            <Loader2 className="w-7 h-7 animate-spin text-blue-400" />
            <span className="text-xs">Fetching reported items...</span>
          </div>
        ) : error ? (
          <div className="rounded-2xl bg-rose-500/10 border border-rose-500/30 p-4 flex items-center gap-3 text-xs text-rose-200">
            <AlertCircle className="w-5 h-5 text-rose-400 shrink-0" />
            <span>{error}</span>
          </div>
        ) : items.length === 0 ? (
          <div className="rounded-2xl bg-slate-900/60 border border-slate-800 p-10 text-center space-y-4">
            <p className="text-sm font-medium text-slate-200">
              No reported items match your current filter.
            </p>
            <p className="text-xs text-slate-400">
              Submit a lost or found item report to see it listed here immediately.
            </p>
            <div className="flex flex-wrap justify-center gap-3 pt-1">
              <Link
                to="/report-lost"
                className="rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2 text-xs font-semibold text-white"
              >
                Report Lost Item
              </Link>
              <Link
                to="/report-found"
                className="rounded-xl bg-white/5 border border-white/10 px-4 py-2 text-xs font-semibold text-slate-200"
              >
                Report Found Item
              </Link>
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            {items.map((item) => (
              <ItemCard key={item.id} item={item} onSelect={setSelectedItem} />
            ))}
          </div>
        )}
      </section>

      <ItemDetailModal item={selectedItem} onClose={() => setSelectedItem(null)} />
    </div>
  );
}

