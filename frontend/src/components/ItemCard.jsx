import { Calendar, Clock, MapPin, Package, Tag } from "lucide-react";
import { formatCategoryLabel, formatDateTimeDisplay } from "../constants/categories";
import { resolveImageUrl } from "../services/api";

export function ItemCard({ item, onSelect }) {
  const isLost = item.item_type === "lost";
  const imageSrc = resolveImageUrl(item.image_url);

  return (
    <article
      onClick={() => onSelect?.(item)}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onSelect?.(item);
        }
      }}
      className="glass-card rounded-2xl p-4 flex flex-col sm:flex-row gap-4 cursor-pointer text-left focus:outline-none focus:ring-2 focus:ring-blue-500/60"
    >
      <div className="w-full sm:w-28 h-40 sm:h-28 shrink-0 rounded-xl overflow-hidden bg-slate-900/90 border border-slate-800 flex items-center justify-center">
        {imageSrc ? (
          <img
            src={imageSrc}
            alt={item.item_name}
            className="w-full h-full object-cover"
            loading="lazy"
          />
        ) : (
          <div className="flex flex-col items-center justify-center text-slate-500 gap-1">
            <Package className="w-7 h-7" />
            <span className="text-[10px] uppercase tracking-wider">No Photo</span>
          </div>
        )}
      </div>

      <div className="flex-1 min-w-0 flex flex-col justify-between gap-2">
        <div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 flex-wrap">
              <span
                className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide border ${
                  isLost
                    ? "bg-rose-500/15 text-rose-300 border-rose-500/30"
                    : "bg-cyan-500/15 text-cyan-300 border-cyan-500/30"
                }`}
              >
                {isLost ? "Lost" : "Found"}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-slate-800/80 border border-slate-700/80 px-2.5 py-0.5 text-[11px] text-slate-300">
                <Tag className="w-3 h-3 text-violet-400" />
                {formatCategoryLabel(item.category)}
              </span>
              {item.isDemo && (
                <span className="inline-flex items-center rounded-full bg-amber-500/15 border border-amber-500/30 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-amber-300">
                  Demonstration Data
                </span>
              )}
            </div>
            <span className="text-[11px] font-mono text-slate-500">{item.id}</span>
          </div>

          <h3 className="mt-2 text-base font-semibold text-white truncate">{item.item_name}</h3>
          <p className="mt-1 text-xs text-slate-400 line-clamp-2">{item.description}</p>
        </div>

        <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-slate-400 pt-1">
          <span className="inline-flex items-center gap-1.5">
            <MapPin className="w-3.5 h-3.5 text-blue-400 shrink-0" />
            <span className="truncate max-w-[200px]">{item.location}</span>
          </span>
          <span className="inline-flex items-center gap-1.5">
            <Calendar className="w-3.5 h-3.5 text-violet-400 shrink-0" />
            {item.event_date}
          </span>
          <span className="inline-flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
            {item.event_time}
          </span>
          <span className="ml-auto text-[11px] text-blue-400 font-medium hidden sm:inline">
            {formatDateTimeDisplay(item.event_date, item.event_time) ? "Inspect details →" : ""}
          </span>
        </div>
      </div>
    </article>
  );
}

