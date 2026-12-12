import { clamp01, money } from "../lib/utils";

/** BarChart CSS pur — barre horizontale par catégorie. */
export default function BarChart({ rows, format = money }) {
  if (!rows || rows.length === 0) {
    return (
      <p className="py-8 text-center text-sm text-muted-foreground">
        Aucune donnée à afficher.
      </p>
    );
  }
  const max = Math.max(...rows.map((r) => r.value), 1);

  return (
    <div className="space-y-3" role="list" aria-label="Barres de distribution">
      {rows.map((r) => {
        const pct = Math.round(clamp01(r.value / max) * 100);
        return (
          <div
            key={r.label}
            role="listitem"
            title={`${r.label} : ${r.display ?? r.value}`}
          >
            <div className="mb-1.5 flex items-baseline justify-between gap-3 text-xs sm:text-sm">
              <span className="truncate font-medium text-foreground">
                {r.label}
              </span>
              <span className="shrink-0 font-mono text-muted-foreground tabular-nums">
                {r.display ?? r.value}
              </span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-muted">
              <div
                className="bar-grow h-full rounded-full bg-primary"
                style={{ width: `${pct}%` }}
                aria-hidden="true"
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
