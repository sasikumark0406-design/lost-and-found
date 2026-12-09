export function StatCard({ title, value, subtitle, icon: Icon, accent = "blue", loading = false }) {
  const accentStyles = {
    blue: {
      ring: "from-blue-500/20 to-cyan-500/10 border-blue-500/30 text-blue-400",
      glow: "bg-blue-500/15",
    },
    violet: {
      ring: "from-violet-500/20 to-fuchsia-500/10 border-violet-500/30 text-violet-400",
      glow: "bg-violet-500/15",
    },
    amber: {
      ring: "from-amber-500/20 to-orange-500/10 border-amber-500/30 text-amber-400",
      glow: "bg-amber-500/15",
    },
    emerald: {
      ring: "from-emerald-500/20 to-teal-500/10 border-emerald-500/30 text-emerald-400",
      glow: "bg-emerald-500/15",
    },
  };

  const style = accentStyles[accent] || accentStyles.blue;

  return (
    <div className="glass-card rounded-2xl p-5 relative overflow-hidden">
      <div className={`absolute -right-6 -top-6 w-24 h-24 rounded-full blur-2xl ${style.glow}`} />
      <div className="relative flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{title}</p>
          {loading ? (
            <div className="mt-3 h-8 w-16 rounded-lg bg-slate-800/80 animate-pulse" />
          ) : (
            <p className="mt-2 text-3xl font-bold font-display text-white">{value}</p>
          )}
          {subtitle && <p className="mt-1.5 text-xs text-slate-400">{subtitle}</p>}
        </div>
        <div
          className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br border ${style.ring}`}
        >
          <Icon className="w-5 h-5" />
        </div>
      </div>
    </div>
  );
}

