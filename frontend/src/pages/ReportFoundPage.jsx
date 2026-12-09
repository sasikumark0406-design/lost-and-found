import { PackagePlus } from "lucide-react";
import { ItemForm } from "../components/ItemForm";

export function ReportFoundPage() {
  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="space-y-2">
        <span className="inline-flex items-center gap-2 rounded-full bg-cyan-500/10 border border-cyan-500/30 px-3 py-1 text-xs font-semibold text-cyan-300">
          <PackagePlus className="w-3.5 h-3.5" />
          Found Item Intake
        </span>
        <h1 className="text-3xl font-bold font-display text-white">Report a Found Item</h1>
        <p className="text-sm text-slate-400">
          Log an item you discovered so it can be indexed for owner matching and recovery.
        </p>
      </div>

      <ItemForm mode="found" />
    </div>
  );
}

