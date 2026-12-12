import Badge from "./ui/badge";

const MAP = {
  success: { variant: "success", dot: "bg-success", label: "Succès" },
  started: { variant: "warning", dot: "bg-warning", label: "En cours" },
  error: { variant: "destructive", dot: "bg-destructive", label: "Échec" },
  idle: { variant: "muted", dot: "bg-muted-foreground", label: "Au repos" },
};

/** Badge de statut — dot + label. */
export default function StatusBadge({ status, label }) {
  const s = MAP[status] || MAP.idle;
  return (
    <Badge variant={s.variant} className="gap-1.5 px-2.5 py-1">
      <span
        className={`inline-block h-1.5 w-1.5 rounded-full ${s.dot} ${status === "started" ? "pulse-dot" : ""}`}
        aria-hidden="true"
      />
      {label || s.label}
    </Badge>
  );
}
