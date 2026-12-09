import { SearchCheck } from "lucide-react";
import { ItemForm } from "../components/ItemForm";

export function ReportLostPage() {
  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="space-y-2">
        <span className="inline-flex items-center gap-2 rounded-full bg-rose-500/10 border border-rose-500/30 px-3 py-1 text-xs font-semibold text-rose-300">
          <SearchCheck className="w-3.5 h-3.5" />
          Lost Item Intake
        </span>
        <h1 className="text-3xl font-bold font-display text-white">Report a Lost Item</h1>
        <p className="text-sm text-slate-400">
          Provide accurate details, upload an optional reference photo, and record where the item
          was last seen.
        </p>
      </div>

      <ItemForm mode="lost" />
    </div>
  );
}

