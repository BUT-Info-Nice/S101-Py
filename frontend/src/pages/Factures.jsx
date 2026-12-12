import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, asResults } from "../api/client";
import StatusBadge from "../components/StatusBadge";
import PageHeader from "../components/PageHeader";
import ErrorNotice from "../components/ErrorNotice";
import EmptyState from "../components/EmptyState";
import {
  Button,
  Card,
  Input,
  Table,
  TableHeader,
  TableBody,
  TableRow,
  TableHead,
  TableCell,
} from "../components/ui";
import { money } from "../lib/utils";

const PAGE_SIZE = 12;

/**
 * Page Factures — filtres et pagination dans l'URL (?search=&day=&page=).
 * Les modifications se font via useSearchParams (replace: true pour la recherche,
 * pour éviter de polluer l'historique) ; la page se réinitialise à 1.
 */
export default function Factures() {
  const [params, setParams] = useSearchParams();
  const search = params.get("search") ?? "";
  const day = params.get("day") ?? "";
  const page = Math.max(1, Number(params.get("page") ?? "1") || 1);

  const [state, setState] = useState({
    loading: true,
    factures: [],
    error: null,
  });
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setState((s) => ({ ...s, loading: true, error: null }));
      try {
        const data = await api.factures({ limit: 500 });
        if (cancelled) return;
        setState({ loading: false, factures: asResults(data), error: null });
      } catch (err) {
        if (cancelled) return;
        setState({
          loading: false,
          factures: [],
          error: "Backend indisponible : " + err.message,
        });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const jours = useMemo(() => {
    const set = new Set(state.factures.map((f) => f.date).filter(Boolean));
    return Array.from(set).sort().reverse();
  }, [state.factures]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return state.factures.filter((f) => {
      if (day && f.date !== day) return false;
      if (!q) return true;
      return (
        String(f.numero ?? "")
          .toLowerCase()
          .includes(q) ||
        String(f.client ?? "")
          .toLowerCase()
          .includes(q)
      );
    });
  }, [state.factures, search, day]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pageItems = filtered.slice(
    (safePage - 1) * PAGE_SIZE,
    safePage * PAGE_SIZE,
  );
  const totalTtc = filtered.reduce((s, f) => s + Number(f.total_ttc ?? 0), 0);

  const setSearch = (value) => {
    const next = new URLSearchParams(params);
    if (value) next.set("search", value);
    else next.delete("search");
    next.set("page", "1");
    setParams(next, { replace: true });
  };

  const setDay = (value) => {
    const next = new URLSearchParams(params);
    if (value) next.set("day", value);
    else next.delete("day");
    next.set("page", "1");
    setParams(next);
  };

  const setPage = (n) => {
    const next = new URLSearchParams(params);
    if (n <= 1) next.delete("page");
    else next.set("page", String(n));
    setParams(next);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Service client"
        title="Factures"
        description={`${filtered.length} facture(s) affichée(s) · total TTC ${money(totalTtc)} · page ${safePage}/${totalPages}`}
        actions={
          <StatusBadge
            status={filtered.length ? "success" : "idle"}
            label={filtered.length ? "Données synchronisées" : "Aucune donnée"}
          />
        }
      />

      {/* Recherche + filtres (URL-state) */}
      <Card className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground"
            aria-hidden="true"
          >
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" strokeLinecap="round" />
          </svg>
          <Input
            className="pl-9"
            placeholder="Rechercher par numéro ou client…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            aria-label="Rechercher une facture"
          />
        </div>
        <select
          className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring sm:w-48"
          value={day}
          onChange={(e) => setDay(e.target.value)}
          aria-label="Filtrer par jour"
        >
          <option value="">Tous les jours</option>
          {jours.map((j) => (
            <option key={j} value={j}>
              {j}
            </option>
          ))}
        </select>
      </Card>

      {state.error && (
        <ErrorNotice title="Backend indisponible">{state.error}</ErrorNotice>
      )}

      {state.loading ? (
        <Card className="p-8 text-center text-muted-foreground animate-pulse">
          Chargement des factures…
        </Card>
      ) : filtered.length === 0 ? (
        <EmptyState
          title="Aucune facture trouvée"
          description="Lancez d'abord une synchronisation (page Sync) pour populer la base."
        />
      ) : (
        <>
          <Card className="overflow-hidden">
            <Table>
              <TableHeader>
                <TableRow className="hover:bg-transparent">
                  <TableHead>N°</TableHead>
                  <TableHead>Date</TableHead>
                  <TableHead>Client</TableHead>
                  <TableHead className="text-right">Total TTC</TableHead>
                  <TableHead className="text-center">Lignes</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {pageItems.map((f) => (
                  <TableRow
                    key={f.id}
                    onClick={() => setSelected(f)}
                    className="cursor-pointer"
                  >
                    <TableCell className="font-mono text-xs font-semibold">
                      {f.numero}
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {f.date}
                    </TableCell>
                    <TableCell className="max-w-[240px] truncate">
                      {f.client}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums font-medium text-foreground">
                      {money(f.total_ttc)}
                    </TableCell>
                    <TableCell className="text-center text-muted-foreground">
                      {Array.isArray(f.lignes) ? f.lignes.length : 0}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Card>

          {/* Pagination */}
          {totalPages > 1 && (
            <nav
              className="flex items-center justify-between gap-3"
              aria-label="Pagination"
            >
              <p className="text-sm text-muted-foreground">
                Page{" "}
                <span className="font-medium text-foreground">{safePage}</span>{" "}
                sur {totalPages} — {filtered.length} facture(s)
              </p>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage(safePage - 1)}
                  disabled={safePage <= 1}
                >
                  ← Précédent
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setPage(safePage + 1)}
                  disabled={safePage >= totalPages}
                >
                  Suivant →
                </Button>
              </div>
            </nav>
          )}

          {/* Panneau détail */}
          {selected && (
            <div
              className="fixed inset-0 z-40 flex items-end justify-center bg-slate-950/40 p-0 backdrop-blur-sm sm:items-center sm:p-6"
              onClick={() => setSelected(null)}
            >
              <aside
                className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-t-xl border border-border bg-card p-6 shadow-card sm:rounded-lg"
                role="dialog"
                aria-modal="true"
                aria-label={`Détail de la facture ${selected.numero}`}
                onClick={(e) => e.stopPropagation()}
              >
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-widest text-primary">
                      Facture
                    </p>
                    <h2 className="mt-1 font-mono text-2xl font-bold tracking-tight text-foreground">
                      {selected.numero}
                    </h2>
                    <p className="mt-1 text-sm text-muted-foreground">
                      {selected.date} · {selected.client}
                    </p>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label="Fermer"
                    onClick={() => setSelected(null)}
                  >
                    <svg
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      className="h-4 w-4"
                    >
                      <path d="M6 6l12 12M18 6L6 18" />
                    </svg>
                  </Button>
                </div>

                <h3 className="mt-5 text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">
                  Lignes
                </h3>
                <ul className="mt-2 space-y-2">
                  {(selected.lignes || []).map((l, i) => (
                    <li
                      key={i}
                      className="flex items-center justify-between gap-3 rounded-md bg-secondary px-3 py-2.5 text-sm"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-foreground">
                          {l.designation}
                        </p>
                        <p className="font-mono text-xs text-muted-foreground">
                          {l.reference}
                        </p>
                      </div>
                      <div className="shrink-0 text-right">
                        <p className="font-mono text-foreground tabular-nums">
                          {l.quantite} × {money(l.prix_unitaire)}
                        </p>
                        <p className="font-mono text-xs text-muted-foreground tabular-nums">
                          {money(l.quantite * l.prix_unitaire)} HT
                        </p>
                      </div>
                    </li>
                  ))}
                </ul>

                <div className="mt-5 space-y-1.5 rounded-md bg-muted p-4">
                  <div className="flex justify-between text-sm text-muted-foreground">
                    <span>Sous-total HT</span>
                    <span className="font-mono tabular-nums text-foreground">
                      {money(selected.sous_total_ht)}
                    </span>
                  </div>
                  <div className="flex justify-between text-sm text-muted-foreground">
                    <span>TVA (20 %)</span>
                    <span className="font-mono tabular-nums text-foreground">
                      {money(selected.tva)}
                    </span>
                  </div>
                  <div className="mt-2 flex justify-between border-t border-border pt-3 text-lg font-bold text-foreground">
                    <span>Total TTC</span>
                    <span className="font-mono tabular-nums text-primary">
                      {money(selected.total_ttc)}
                    </span>
                  </div>
                </div>

                <p className="mt-4 text-[11px] leading-relaxed text-muted-foreground">
                  Source : {selected.source_file} · checksum{" "}
                  {String(selected.checksum || "").slice(0, 16)}…
                </p>
              </aside>
            </div>
          )}
        </>
      )}
    </div>
  );
}
