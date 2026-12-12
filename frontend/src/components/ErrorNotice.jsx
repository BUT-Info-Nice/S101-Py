import { Badge } from "./ui";

/** Bandeau d'erreur / d'alerte (rouge ou ambre). */
export default function ErrorNotice({
  tone = "error",
  title = "Erreur",
  children,
}) {
  const isError = tone === "error";
  return (
    <div
      role="alert"
      className={
        isError
          ? "flex items-start gap-3 rounded-lg border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive"
          : "flex items-start gap-3 rounded-lg border border-warning/30 bg-warning-soft/40 p-4 text-sm text-warning-foreground"
      }
    >
      <svg
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        className="mt-0.5 h-5 w-5 shrink-0"
        aria-hidden="true"
      >
        <path
          d="M12 9v4m0 4h.01M10.3 3.9L2.5 16.7A2 2 0 0 0 4.2 20h15.6a2 2 0 0 0 1.7-3.3L13.7 3.9a2 2 0 0 0-3.4 0z"
          strokeLinejoin="round"
        />
      </svg>
      <div>
        <p className="font-semibold">{title}</p>
        {children && <div className="mt-0.5 opacity-90">{children}</div>}
      </div>
    </div>
  );
}
