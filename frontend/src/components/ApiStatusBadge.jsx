import { Activity, AlertTriangle, Loader2, RefreshCw } from "lucide-react";

export function ApiStatusBadge({ status, healthData, error, onRefresh }) {
  const isChecking = status === "loading";
  const isOnline = status === "online";

  return (
    <div
      className={`inline-flex flex-wrap items-center gap-2.5 rounded-xl px-3.5 py-2 text-xs font-medium border transition-colors ${
        isChecking
          ? "bg-slate-900/70 border-slate-700/70 text-slate-300"
          : isOnline
          ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
          : "bg-rose-500/10 border-rose-500/30 text-rose-300"
      }`}
    >
      {isChecking ? (
        <Loader2 className="w-3.5 h-3.5 animate-spin text-blue-400" />
      ) : isOnline ? (
        <span className="relative flex h-2.5 w-2.5">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
          <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-400" />
        </span>
      ) : (
        <AlertTriangle className="w-3.5 h-3.5 text-rose-400" />
      )}

      <span className="flex items-center gap-1.5">
        <Activity className="w-3.5 h-3.5 opacity-80" />
        {isChecking && "Checking API connection..."}
        {isOnline && (
          <>
            API Connected
            {healthData?.storage_mode ? ` · ${healthData.storage_mode}` : ""}
          </>
        )}
        {!isChecking && !isOnline && (
          <span title={error || "Backend offline"}>API Disconnected</span>
        )}
      </span>

      {onRefresh && (
        <button
          type="button"
          onClick={onRefresh}
          disabled={isChecking}
          className="ml-1 inline-flex items-center gap-1 rounded-lg bg-white/5 px-2 py-1 text-[11px] text-slate-200 hover:bg-white/10 disabled:opacity-50 cursor-pointer"
          title="Re-check backend health"
        >
          <RefreshCw className={`w-3 h-3 ${isChecking ? "animate-spin" : ""}`} />
          Retry
        </button>
      )}
    </div>
  );
}

