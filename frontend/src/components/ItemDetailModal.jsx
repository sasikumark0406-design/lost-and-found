import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Calendar,
  Clock,
  Compass,
  Cpu,
  Loader2,
  MapPin,
  Package,
  Sparkles,
  Tag,
  User,
  X,
} from "lucide-react";
import { formatCategoryLabel } from "../constants/categories";
import { apiService, resolveImageUrl } from "../services/api";

export function ItemDetailModal({ item, onClose }) {
  const [freshItem, setFreshItem] = useState(item);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const [itemMatches, setItemMatches] = useState([]);
  const [matchingLoading, setMatchingLoading] = useState(false);
  const [matchingError, setMatchingError] = useState("");

  useEffect(() => {
    if (!item) return;
    setFreshItem(item);
    setError(null);
    setItemMatches([]);
    setMatchingError("");

    if (item.isDemo) return;

    let cancelled = false;
    async function loadLatest() {
      setLoading(true);
      try {
        const data = await apiService.getItemById(item.id);
        if (!cancelled) setFreshItem(data);
        if (!cancelled && data.item_type === "lost") {
          const matchRes = await apiService.getMatchResults(data.id);
          if (!cancelled) setItemMatches(matchRes.matches || []);
        }
      } catch (err) {
        if (!cancelled) setError(err.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    loadLatest();

    return () => {
      cancelled = true;
    };
  }, [item]);

  async function handleRunMatching() {
    if (!freshItem || freshItem.isDemo) return;
    setMatchingLoading(true);
    setMatchingError("");
    try {
      const res = await apiService.findMatchesForLostItem(freshItem.id);
      setItemMatches(res.matches || []);
    } catch (err) {
      setMatchingError(err.message || "Failed to run AI matching.");
    } finally {
      setMatchingLoading(false);
    }
  }

  if (!item || !freshItem) return null;

  const isLost = freshItem.item_type === "lost";
  const imageSrc = resolveImageUrl(freshItem.image_url);
  const notes = freshItem.additional_details?.notes;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4"
      onClick={onClose}
    >
      <div
        className="glass-panel rounded-3xl max-w-2xl w-full max-h-[90vh] overflow-y-auto p-6 relative"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          type="button"
          onClick={onClose}
          className="absolute top-4 right-4 p-2 rounded-xl bg-white/5 hover:bg-white/10 text-slate-300 cursor-pointer"
          aria-label="Close item details"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex flex-wrap items-center gap-2 pr-10">
          <span
            className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-wide border ${
              isLost
                ? "bg-rose-500/15 text-rose-300 border-rose-500/30"
                : "bg-cyan-500/15 text-cyan-300 border-cyan-500/30"
            }`}
          >
            {isLost ? "Lost Report" : "Found Report"}
          </span>
          <span className="text-xs font-mono text-slate-400">{freshItem.id}</span>
          {loading && (
            <span className="inline-flex items-center gap-1.5 text-xs text-blue-400">
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              Refreshing from API...
            </span>
          )}
        </div>

        <h2 className="mt-3 text-2xl font-bold font-display text-white">{freshItem.item_name}</h2>

        {error && (
          <div className="mt-3 rounded-xl bg-amber-500/10 border border-amber-500/30 px-3.5 py-2 text-xs text-amber-200">
            Showing cached item snapshot ({error})
          </div>
        )}

        <div className="mt-4 rounded-2xl overflow-hidden bg-slate-900/90 border border-slate-800 h-60 flex items-center justify-center">
          {imageSrc ? (
            <img
              src={imageSrc}
              alt={freshItem.item_name}
              className="w-full h-full object-contain bg-slate-950"
            />
          ) : (
            <div className="flex flex-col items-center text-slate-500 gap-2">
              <Package className="w-10 h-10" />
              <span className="text-xs">No image uploaded with this report</span>
            </div>
          )}
        </div>

        <div className="mt-5 space-y-4">
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Description
            </h3>
            <p className="mt-1.5 text-sm text-slate-200 leading-relaxed">{freshItem.description}</p>
            {notes && (
              <p className="mt-2 text-xs text-slate-400">
                <strong className="text-slate-300">Additional Notes:</strong> {notes}
              </p>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
            <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3 flex items-center gap-3">
              <Tag className="w-4 h-4 text-violet-400 shrink-0" />
              <div>
                <p className="text-[11px] text-slate-400">Category</p>
                <p className="font-medium text-slate-100">
                  {formatCategoryLabel(freshItem.category)}
                </p>
              </div>
            </div>

            <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3 flex items-center gap-3">
              <MapPin className="w-4 h-4 text-blue-400 shrink-0" />
              <div>
                <p className="text-[11px] text-slate-400">Location</p>
                <p className="font-medium text-slate-100">{freshItem.location}</p>
              </div>
            </div>

            <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3 flex items-center gap-3">
              <Calendar className="w-4 h-4 text-cyan-400 shrink-0" />
              <div>
                <p className="text-[11px] text-slate-400">{isLost ? "Lost Date" : "Found Date"}</p>
                <p className="font-medium text-slate-100">{freshItem.event_date}</p>
              </div>
            </div>

            <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3 flex items-center gap-3">
              <Clock className="w-4 h-4 text-emerald-400 shrink-0" />
              <div>
                <p className="text-[11px] text-slate-400">{isLost ? "Lost Time" : "Found Time"}</p>
                <p className="font-medium text-slate-100">{freshItem.event_time}</p>
              </div>
            </div>
          </div>

          {freshItem.latitude !== null &&
            freshItem.latitude !== undefined &&
            freshItem.longitude !== null &&
            freshItem.longitude !== undefined && (
              <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3 flex items-center gap-3 text-xs">
                <Compass className="w-4 h-4 text-cyan-400 shrink-0" />
                <span className="text-slate-300">
                  GPS Coordinates:{" "}
                  <span className="font-mono text-white">
                    {freshItem.latitude}, {freshItem.longitude}
                  </span>
                </span>
              </div>
            )}

          {(freshItem.reporter_name || freshItem.reporter_email) && (
            <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3 flex items-center gap-3 text-sm">
              <User className="w-4 h-4 text-blue-400 shrink-0" />
              <div>
                <p className="text-[11px] text-slate-400">Reported By</p>
                <p className="font-medium text-slate-100">
                  {freshItem.reporter_name || "Community Member"}
                  {freshItem.reporter_email ? ` (${freshItem.reporter_email})` : ""}
                </p>
              </div>
            </div>
          )}

          <div className="rounded-xl bg-violet-500/10 border border-violet-500/25 p-3.5 flex items-start gap-3">
            <Cpu className="w-4 h-4 text-violet-400 shrink-0 mt-0.5" />
            <div className="text-xs text-slate-300">
              <p className="font-semibold text-violet-200">Part 2 AI Indexing Status</p>
              <p className="mt-0.5 text-slate-400">
                Status:{" "}
                <span className="font-mono text-slate-200">
                  {freshItem.extension_metadata?.matching_status || "ai_indexed"}
                </span>{" "}
                · Text Embedding:{" "}
                <span className="font-mono text-slate-200">
                  {String(Boolean(freshItem.extension_metadata?.text_embedding_ready))}
                </span>{" "}
                · CLIP Image Embedding:{" "}
                <span className="font-mono text-slate-200">
                  {String(Boolean(freshItem.extension_metadata?.image_embedding_ready))}
                </span>
              </p>
            </div>
          </div>

          {isLost && !freshItem.isDemo && (
            <div className="rounded-2xl bg-slate-900/80 border border-slate-800 p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                  AI Match Candidates ({itemMatches.length})
                </h3>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleRunMatching}
                    disabled={matchingLoading}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-3 py-1.5 text-xs font-semibold text-white hover:from-blue-500 hover:to-violet-500 disabled:opacity-60 cursor-pointer"
                  >
                    {matchingLoading ? (
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    ) : (
                      <Sparkles className="w-3.5 h-3.5" />
                    )}
                    {matchingLoading ? "Scanning..." : "Find AI Matches"}
                  </button>
                  <Link
                    to={`/matches?lost_item_id=${encodeURIComponent(freshItem.id)}`}
                    onClick={onClose}
                    className="text-xs font-semibold text-blue-400 hover:text-blue-300"
                  >
                    Open Full View →
                  </Link>
                </div>
              </div>

              {matchingError && (
                <p className="text-xs text-rose-300">{matchingError}</p>
              )}

              {itemMatches.length === 0 ? (
                <p className="text-xs text-slate-400">
                  No matches stored yet. Click &ldquo;Find AI Matches&rdquo; to compare against
                  found items.
                </p>
              ) : (
                <div className="space-y-2">
                  {itemMatches.slice(0, 3).map((m) => (
                    <div
                      key={m.id}
                      className="rounded-xl bg-slate-950/70 border border-slate-800 p-3 text-xs space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-white">
                          {m.found_item.item_name}
                        </span>
                        <span className="font-mono font-bold text-blue-300">
                          {m.overall_score.toFixed(1)}% · {m.match_category}
                        </span>
                      </div>
                      <p className="text-slate-400">{m.explanation}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
