import { fmtDateTime } from "@/lib/format";
import { TRACK_LABELS } from "@/lib/brand";

export default function TrackingCells({ summary, testId, compact }) {
  if (!summary) return null;
  return (
    <div className={`grid ${compact ? "grid-cols-2 gap-x-3 gap-y-1" : "grid-cols-2 sm:grid-cols-3 gap-3"} text-[11px]`} data-testid={testId}>
      {Object.entries(TRACK_LABELS).map(([k, label]) => {
        const t = summary[k];
        const value = !t?.disponibile ? "Non disponibile" : t.prima ? fmtDateTime(t.prima) + (t.conteggio > 1 ? ` (×${t.conteggio})` : "") : "—";
        return (
          <div key={k} data-testid={testId ? `${testId}-${k}` : undefined}>
            <span className="uppercase tracking-[0.12em] text-[#8C8379]">{label}: </span>
            <span className={!t?.disponibile ? "italic text-[#B5ACA1]" : t?.prima ? "text-[#1A1816]" : "text-[#8C8379]"}>{value}</span>
          </div>
        );
      })}
    </div>
  );
}
