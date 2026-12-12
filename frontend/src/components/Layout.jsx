import { useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import BrandMark from "./BrandMark";
import { Button } from "./ui";

const NAV = [
  { to: "/", label: "Accueil", icon: "home" },
  { to: "/factures", label: "Factures", icon: "receipt" },
  { to: "/rapports", label: "Rapports", icon: "chart" },
  { to: "/sync", label: "Synchronisation", icon: "sync" },
];

const ICONS = {
  home: (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      className="h-4 w-4 shrink-0"
      aria-hidden="true"
    >
      <path
        d="M3 11l9-8 9 8v10a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1V11z"
        strokeLinejoin="round"
      />
    </svg>
  ),
  receipt: (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      className="h-4 w-4 shrink-0"
      aria-hidden="true"
    >
      <path
        d="M4 3h16v18l-2-1.2-2 1.2-2-1.2-2 1.2-2-1.2-2 1.2-2-1.2L4 21V3z"
        strokeLinejoin="round"
      />
      <path d="M8 8h8M8 12h8M8 16h5" strokeLinecap="round" />
    </svg>
  ),
  chart: (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      className="h-4 w-4 shrink-0"
      aria-hidden="true"
    >
      <path
        d="M4 20V10M10 20V4M16 20v-7M22 20H2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  ),
  sync: (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      className="h-4 w-4 shrink-0"
      aria-hidden="true"
    >
      <path
        d="M4 11a8 8 0 0 1 14.3-3.4M20 13a8 8 0 0 1-14.3 3.4"
        strokeLinecap="round"
      />
      <path
        d="M18 3v4h-4M6 21v-4h4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  ),
};

function NavList({ onNavigate }) {
  return (
    <ul className="flex flex-col gap-1">
      {NAV.map(({ to, label, icon }) => (
        <li key={to}>
          <NavLink
            to={to}
            end={to === "/"}
            onClick={onNavigate}
            className={({ isActive }) =>
              [
                "group flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                isActive
                  ? "bg-primary/15 text-white ring-1 ring-primary/30"
                  : "text-slate-300 hover:bg-white/5 hover:text-white",
              ].join(" ")
            }
          >
            <span className="text-slate-400 group-hover:text-slate-200">
              {ICONS[icon]}
            </span>
            {label}
          </NavLink>
        </li>
      ))}
    </ul>
  );
}

export default function Layout({ children }) {
  const [open, setOpen] = useState(false);
  const location = useLocation();

  return (
    <div className="flex min-h-screen bg-background">
      {/* Sidebar (desktop) */}
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-white/5 bg-navy-950 text-slate-300 md:flex">
        <div className="flex h-16 items-center border-b border-white/5 px-5">
          <BrandMark withText />
        </div>
        <nav
          className="grow overflow-y-auto p-3"
          aria-label="Navigation principale"
        >
          <NavList />
        </nav>
        <div className="border-t border-white/5 p-4 text-[11px] leading-relaxed text-slate-500">
          <p>E.Carrechan — Reprise après la panne</p>
          <p className="mt-1">v1.0 · G1C</p>
        </div>
      </aside>

      {/* Contenu */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top bar (mobile) */}
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-border bg-background/80 px-4 backdrop-blur md:hidden">
          <BrandMark size={24} withText />
          <Button
            variant="ghost"
            size="icon"
            onClick={() => setOpen((v) => !v)}
            aria-expanded={open}
            aria-controls="mobile-nav"
            aria-label="Ouvrir la navigation"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              className="h-5 w-5"
              aria-hidden="true"
            >
              {open ? (
                <path d="M6 6l12 12M18 6L6 18" />
              ) : (
                <path d="M4 7h16M4 12h16M4 17h16" />
              )}
            </svg>
          </Button>
        </header>

        {open && (
          <div
            id="mobile-nav"
            className="border-b border-border bg-navy-950 px-4 py-3 md:hidden"
          >
            <NavList onNavigate={() => setOpen(false)} />
          </div>
        )}

        <main className="grow p-5 sm:p-8" key={location.pathname}>
          <div className="fade-up">{children}</div>
        </main>
      </div>
    </div>
  );
}
