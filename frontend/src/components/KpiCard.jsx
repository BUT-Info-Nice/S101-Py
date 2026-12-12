import { cn, money } from "../lib/utils";
import { Card } from "./ui";

const TONES = {
  indigo: "from-primary/10 to-primary/5 text-primary",
  emerald: "from-primary/10 to-primary/5 text-primary",
  sky: "from-sky-500/10 to-sky-500/5 text-sky-700",
  amber: "from-amber-500/10 to-amber-500/5 text-amber-700",
  slate: "from-muted to-muted text-muted-foreground",
};

/** Carte KPI — petite statistique avec marge, valeur tabulaire, hint optionnel. */
export default function KpiCard({
  label,
  value,
  hint,
  tone = "indigo",
  icon,
  loading,
}) {
  return (
    <Card className="fade-up p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-muted-foreground">
            {label}
          </p>
          {loading ? (
            <div
              className="mt-2.5 h-8 w-28 animate-pulse rounded-md bg-muted"
              aria-hidden="true"
            />
          ) : (
            <p className="mt-1.5 truncate font-display text-[26px] font-bold tracking-tight text-foreground tabular-nums">
              {value}
            </p>
          )}
          {hint && !loading && (
            <p className="mt-1 text-xs leading-snug text-muted-foreground">
              {hint}
            </p>
          )}
        </div>
        {icon && (
          <span
            aria-hidden="true"
            className={cn(
              "hidden h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br sm:inline-flex",
              TONES[tone] || TONES.indigo,
            )}
          >
            {icon}
          </span>
        )}
      </div>
    </Card>
  );
}
