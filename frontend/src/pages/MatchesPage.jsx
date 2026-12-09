import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  AlertCircle,
  Cpu,
  Loader2,
  PackagePlus,
  RefreshCw,
  SearchCheck,
  Sparkles,
} from "lucide-react";
import { MatchCard } from "../components/MatchCard";
import { apiService } from "../services/api";

const CATEGORY_FILTERS = [
  { key: "all", label: "All Matches" },
  { key: "High Potential Match", label: "High Potential Match" },
  { key: "Possible Match", label: "Possible Match" },
  { key: "Low Similarity", label: "Low Similarity" },
];

export function MatchesPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialLostId = searchParams.get("lost_item_id") || "";

  const [lostItems, setLostItems] = useState([]);
  const [selectedLostId, setSelectedLostId] = useState(initialLostId);
  const [categoryFilter, setCategoryFilter] = useState("all");

  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [scanning, setScanning] = useState(false);
  const [startingMatchId, setStartingMatchId] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const loadMatchesAndItems = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const activeCategory = categoryFilter === "all" ? undefined : categoryFilter;
      const [itemsRes, matchesRes] = await Promise.all([
        apiService.getItems({ item_type: "lost" }),
        selectedLostId
          ? apiService.getMatchResults(selectedLostId, activeCategory)
          : apiService.getAllMatches(activeCategory),
      ]);
      setLostItems(itemsRes.items || []);
      setMatches(matchesRes.matches || []);
    } catch (err) {
      setError(err.message || "Unable to load AI matches from the backend.");
    } finally {
      setLoading(false);
    }
  }, [selectedLostId, categoryFilter]);

  useEffect(() => {
    loadMatchesAndItems();
  }, [loadMatchesAndItems]);

  function handleSelectLostItem(value) {
    setSelectedLostId(value);
    if (value) {
      setSearchParams({ lost_item_id: value });
    } else {
      setSearchParams({});
    }
  }

  async function handleRunMatchScan() {
    const targetId = selectedLostId || lostItems[0]?.id;
    if (!targetId) {
      setError("Report at least one lost item before running AI matching.");
      return;
    }

    setScanning(true);
    setError("");
    try {
      if (!selectedLostId) {
        handleSelectLostItem(targetId);
      }
      await apiService.findMatchesForLostItem(targetId);
      await loadMatchesAndItems();
    } catch (err) {
      setError(err.message || "Failed to execute AI match scan.");
    } finally {
      setScanning(false);
    }
  }

  async function handleStartWorkflow(matchId) {
    setStartingMatchId(matchId);
    setError("");
    try {
      const session = await apiService.startVerificationWorkflow(matchId);
      navigate(`/recovery/${encodeURIComponent(session.id)}`);
    } catch (err) {
      setError(err.message || "Failed to initiate multi-agent verification workflow.");
    } finally {
      setStartingMatchId("");
    }
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-violet-500/10 border border-violet-500/30 px-3 py-1 text-xs font-semibold text-violet-300">
            <Cpu className="w-3.5 h-3.5" />
            Part 2 Multimodal AI Engine · CLIP + MiniLM
          </span>
          <h1 className="mt-2 text-3xl font-bold font-display text-white">
            AI-Generated Matches
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Weighted scoring across Image (40%), Semantic Text (30%), Location (20%), and Time
            (10%). Candidate rankings assist review without auto-confirming ownership.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={handleRunMatchScan}
            disabled={scanning || lostItems.length === 0}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2.5 text-xs font-semibold text-white shadow-lg shadow-blue-600/25 hover:from-blue-500 hover:to-violet-500 disabled:opacity-50 transition cursor-pointer"
          >
            {scanning ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4" />
            )}
            {scanning ? "Running AI Inference..." : "Run AI Match Scan"}
          </button>

          <button
            type="button"
            onClick={loadMatchesAndItems}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-xl bg-white/5 border border-white/10 px-3.5 py-2.5 text-xs font-medium text-slate-200 hover:bg-white/10 cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* Controls & Filters */}
      <div className="glass-panel rounded-2xl p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-2">
          {CATEGORY_FILTERS.map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setCategoryFilter(tab.key)}
              className={`rounded-xl px-3.5 py-2 text-xs font-medium transition cursor-pointer ${
                categoryFilter === tab.key
                  ? "bg-blue-600 text-white shadow-sm"
                  : "bg-slate-900/80 text-slate-300 border border-slate-800 hover:text-white"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <label className="text-xs text-slate-400 shrink-0">Filter by Lost Item:</label>
          <select
            value={selectedLostId}
            onChange={(e) => handleSelectLostItem(e.target.value)}
            className="rounded-xl bg-slate-950/90 border border-slate-700/80 px-3 py-2 text-xs text-white focus:border-blue-500 focus:outline-none min-w-[210px]"
          >
            <option value="">All Lost Items ({lostItems.length})</option>
            {lostItems.map((item) => (
              <option key={item.id} value={item.id}>
                {item.item_name} ({item.id})
              </option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl bg-rose-500/10 border border-rose-500/30 p-4 flex items-center gap-3 text-xs text-rose-200">
          <AlertCircle className="w-5 h-5 text-rose-400 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="glass-panel rounded-3xl p-14 flex flex-col items-center justify-center text-slate-400 gap-3">
          <Loader2 className="w-8 h-8 animate-spin text-blue-400" />
          <span className="text-xs">Loading multimodal AI match results...</span>
        </div>
      ) : matches.length === 0 ? (
        <div className="glass-panel rounded-3xl p-8 sm:p-14 text-center space-y-5">
          <div className="mx-auto w-14 h-14 rounded-2xl bg-gradient-to-br from-blue-500/20 to-violet-500/20 border border-violet-500/30 flex items-center justify-center text-violet-300">
            <Sparkles className="w-7 h-7" />
          </div>
          <h2 className="text-xl font-bold font-display text-white">
            No Matching Pairs Found for Current Selection
          </h2>
          <p className="text-sm text-slate-400 max-w-lg mx-auto">
            Report at least one lost item and one found item, then click{" "}
            <strong className="text-slate-200">Run AI Match Scan</strong> to compare CLIP image
            embeddings, SentenceTransformer text embeddings, distance, and time proximity.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3 pt-1">
            <Link
              to="/report-lost"
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-5 py-2.5 text-sm font-semibold text-white"
            >
              <SearchCheck className="w-4 h-4" />
              Report Lost Item
            </Link>
            <Link
              to="/report-found"
              className="inline-flex items-center gap-2 rounded-xl bg-white/5 border border-white/10 px-5 py-2.5 text-sm font-semibold text-slate-200"
            >
              <PackagePlus className="w-4 h-4" />
              Report Found Item
            </Link>
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          {matches.map((match) => (
            <MatchCard
              key={match.id}
              match={match}
              onStartWorkflow={handleStartWorkflow}
              startingMatchId={startingMatchId}
            />
          ))}
        </div>
      )}
    </div>
  );
}
