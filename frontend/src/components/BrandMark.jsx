import { cn } from "../lib/utils";

/** Logo SVG — maison en toit pointu : carre-chan (« dalle » + extension). */
export default function BrandMark({ className, size = 28, withText = false }) {
  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <svg
        viewBox="0 0 32 32"
        width={size}
        height={size}
        aria-hidden="true"
        className="shrink-0"
      >
        <rect
          x="2"
          y="14"
          width="28"
          height="14"
          rx="2.5"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        />
        <path d="M2 14 L16 2 L30 14 Z" fill="currentColor" />
        <path
          d="M12 26 v-5 h8 v5"
          fill="none"
          stroke="white"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
      {withText && (
        <span className="text-sm font-bold tracking-tight text-white">
          E<span className="text-primary-hover">.</span>Carrechan
        </span>
      )}
    </span>
  );
}
