import { ArrowRight, Camera, Clock, FileText, Loader2, MapPin, Package, ShieldCheck, Sparkles } from "lucide-react";
import { formatCategoryLabel } from "../constants/categories";
import { resolveImageUrl } from "../services/api";

function ScoreBar({ label, value, weight, icon: Icon, barColor }) {
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-xs">
        <span className="inline-flex items-center gap-1.5 text-slate-300">
          <Icon className="w-3.5 h-3.5 text-slate-400" />
          {label}
          <span className="text-[10px] text-slate-500">({weight})</span>
        </span>
        <span className="font-mono font-semibold text-white">{value.toFixed(1)}%</span>
      </div>
      <div className="h-2 w-full rounded-full bg-slate-900/90 overflow-hidden border border-slate-800/80">
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${Math.min(100, Math.max(0, value))}%` }}
        />
      </div>
    </div>
  );
}

function ItemSnapshot({ label, badgeClass, item }) {
  const imageSrc = resolveImageUrl(item.image_url);

  return (
    <div className="rounded-2xl bg-slate-900/75 border border-slate-800/90 p-4 space-y-3">
      <div className="flex items-center justify-between gap-2">
        <span
          className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider border ${badgeClass}`}
        >
          {label}
        </span>
        <span className="text-[11px] font-mono text-slate-500">{item.id}</span>
      </div>

      <div className="h-44 rounded-xl overflow-hidden bg-slate-950 border border-slate-800 flex items-center justify-center">
        {imageSrc ? (
          <img src={imageSrc} alt={item.item_name} className="w-full h-full object-cover" />
        ) : (
          <div className="flex flex-col items-center text-slate-500 gap-1.5">
            <Package className="w-8 h-8" />
            <span className="text-[11px]">No photo provided</span>
          </div>
        )}
      </div>

      <div>
        <h3 className="text-sm font-bold text-white truncate">{item.item_name}</h3>
        <p className="text-[11px] text-violet-300 mt-0.5">{formatCategoryLabel(item.category)}</p>
        <p className="text-xs text-slate-400 mt-1.5 line-clamp-2">{item.description}</p>
      </div>

      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-400 pt-1 border-t border-slate-800/80">
        <span className="inline-flex items-center gap-1">
          <MapPin className="w-3 h-3 text-blue-400" />
          {item.location}
        </span>
        <span className="inline-flex items-center gap-1">
          <Clock className="w-3 h-3 text-cyan-400" />
          {item.event_date} {item.event_time}
        </span>
      </div>
    </div>
  );
}

export function MatchCard({ match, onStartWorkflow, startingMatchId }) {
  const { lost_item: lostItem, found_item: foundItem, component_scores: scores } = match;
  const isStarting = startingMatchId === match.id;

  const categoryStyles = {
    "High Potential Match": {
      badge: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
      scoreText: "text-emerald-400",
    },
    "Possible Match": {
      badge: "bg-amber-500/15 text-amber-300 border-amber-500/35",
      scoreText: "text-amber-400",
    },
    "Low Similarity": {
      badge: "bg-slate-500/15 text-slate-300 border-slate-600/40",
      scoreText: "text-slate-300",
    },
  };

  const style = categoryStyles[match.match_category] || categoryStyles["Low Similarity"];

  return (
    <article className="glass-panel rounded-3xl p-6 space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-800/80">
        <div className="flex flex-wrap items-center gap-2.5">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${style.badge}`}
          >
            <Sparkles className="w-3.5 h-3.5" />
            {match.match_category}
          </span>
          {match.distance_km !== null && match.distance_km !== undefined && (
            <span className="rounded-full bg-blue-500/10 border border-blue-500/25 px-2.5 py-0.5 text-[11px] text-blue-300">
              {match.distance_km.toFixed(2)} km apart
            </span>
          )}
          {match.hours_apart !== null && match.hours_apart !== undefined && (
            <span className="rounded-full bg-violet-500/10 border border-violet-500/25 px-2.5 py-0.5 text-[11px] text-violet-300">
              {match.hours_apart.toFixed(1)} hrs apart
            </span>
          )}
        </div>

        <div className="text-right">
          <p className="text-[10px] uppercase tracking-wider text-slate-400">Overall Match</p>
          <p className={`text-2xl font-bold font-display ${style.scoreText}`}>
            {match.overall_score.toFixed(1)}%
          </p>
        </div>
      </div>

      {/* Lost vs Found Side-by-Side */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <ItemSnapshot
          label="Lost Item"
          badgeClass="bg-rose-500/15 text-rose-300 border-rose-500/30"
          item={lostItem}
        />
        <ItemSnapshot
          label="Found Item"
          badgeClass="bg-cyan-500/15 text-cyan-300 border-cyan-500/30"
          item={foundItem}
        />
      </div>

      {/* Component Similarity Breakdown */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 rounded-2xl bg-slate-950/60 border border-slate-800/80 p-4">
        <ScoreBar
          label="Image (CLIP)"
          value={scores.image_similarity}
          weight="40%"
          icon={Camera}
          barColor="bg-gradient-to-r from-blue-500 to-cyan-400"
        />
        <ScoreBar
          label="Text (MiniLM)"
          value={scores.text_similarity}
          weight="30%"
          icon={FileText}
          barColor="bg-gradient-to-r from-violet-500 to-fuchsia-400"
        />
        <ScoreBar
          label="Location"
          value={scores.location_similarity}
          weight="20%"
          icon={MapPin}
          barColor="bg-gradient-to-r from-emerald-500 to-teal-400"
        />
        <ScoreBar
          label="Time"
          value={scores.time_similarity}
          weight="10%"
          icon={Clock}
          barColor="bg-gradient-to-r from-amber-500 to-orange-400"
        />
      </div>

      {/* Grounded AI Explanation + Multi-Agent Action */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-2xl bg-blue-500/10 border border-blue-500/25 px-4 py-3 text-xs text-slate-200 leading-relaxed">
        <div>
          <span className="font-semibold text-blue-300">AI Match Explanation: </span>
          {match.explanation}
        </div>
        {onStartWorkflow && (
          <button
            type="button"
            onClick={() => onStartWorkflow(match.id)}
            disabled={isStarting}
            className="inline-flex items-center justify-center gap-2 shrink-0 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2 text-xs font-semibold text-white hover:from-blue-500 hover:to-violet-500 disabled:opacity-60 transition cursor-pointer"
          >
            {isStarting ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <ShieldCheck className="w-3.5 h-3.5" />
            )}
            {isStarting ? "Starting Agents..." : "Start Verification & Recovery"}
            {!isStarting && <ArrowRight className="w-3.5 h-3.5" />}
          </button>
        )}
      </div>
    </article>
  );
}

