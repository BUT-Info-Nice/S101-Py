import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, asResults } from "../api/client";
import BarChart from "../components/BarChart";
import StatusBadge from "../components/StatusBadge";
import PageHeader from "../components/PageHeader";
import ErrorNotice from "../components/ErrorNotice";
import EmptyState from "../components/EmptyState";
import { Button, Card, Skeleton } from "../components/ui";
import { money } from "../lib/utils";

const TYPES = [
  { value: "", label: "Tous" },
  { value: "compta_jour", label: "Compta jour" },
  { value: "compta_sem", label: "Compta sem" },
  { value: "stock_jour", label: "Stock jour" },
  { value: "stock_sem", label: "Stock sem" },
];

/**
 * Page Rapports — bilan comptable & stocks (jour/sem). Le filtre `type` est
 * encodé dans l'URL (?type=compta_jour) pour être partageable/fiable.
 */
export default function Rapports() {
  const [params, setParams] = useSearchParams();
  const type = params.get("type") ?? "";

  const [state, setState] = useState({
    loading: true,
    rapports: [],
    error: null,
  });

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setState((s) => ({ ...s, loading: true, error: null }));
      try {
        const data = await api.rapports({ type: type || undefined, limit: 50 });
        if (cancelled) return;
        setState({ loading: false, rapports: asResults(data), error: null });
      } catch (err) {
        if (cancelled) return;
        setState({
          loading: false,
          rapports: [],
          error: "Backend indisponible : " + err.message,
        });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [type]);

  const setType = (value) => {
    const next = new URLSearchParams(params);
    if (value) next.set("type", value);
    else next.delete("type");
    setParams(next, { replace: true });
  };

  const chartRows = useMemo(() => {
    const rows = [];
    for (const r of state.rapports) {
      const payload = r.payload ?? {};
      const ttc = payload.total_ttc ?? r.total_ttc ?? null;
      if (ttc === null) continue;
      rows.push({
        label: `${r.type?.replace("_", " ")} — ${r.periode || "?"}`,
        value: Number(ttc),
        display: money(ttc),
      });
    }
    return rows;
  }, [state.rapports]);

  const totals = useMemo(() => {
    return state.rapports.reduce(
      (acc, r) => {
        const ttc = r.payload?.total_ttc ?? null;
        if (typeof ttc === "number") acc.ttc += ttc;
        return acc;
      },
      { ttc: 0 },
    );
  }, [state.rapports]);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Compta & stocks"
        title="Rapports"
        description={`${state.rapports.length} rapport(s) récent(s) · total TTC cumulé ${money(totals.ttc)}`}
        actions={
          <StatusBadge
            status={state.rapports.length ? "success" : "idle"}
            label={state.rapports.length ? "À jour" : "Aucun"}
          />
        }
      />

      {/* Filtres par type (en URL) */}
      <div
        className="flex flex-wrap gap-2"
        role="tablist"
        aria-label="Filtrer par type de rapport"
      >
        {TYPES.map((t) => (
          <Button
            key={t.value}
            variant={type === t.value ? "default" : "outline"}
            size="sm"
            role="tab"
            aria-selected={type === t.value}
            onClick={() => setType(t.value)}
          >
            {t.label}
          </Button>
        ))}
      </div>

      {state.error && (
        <ErrorNotice title="Backend indisponible">{state.error}</ErrorNotice>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-5">
        {/* Liste */}
        <Card className="overflow-hidden lg:col-span-3">
          {state.loading ? (
            <div className="divide-y divide-border">
              {[0, 1, 2, 3].map((i) => (
                <div
                  key={i}
                  className="flex items-center justify-between gap-3 p-5"
                >
                  <div className="flex-1 space-y-2">
                    <Skeleton className="h-4 w-2/3" />
                    <Skeleton className="h-3 w-1/3" />
                  </div>
                  <Skeleton className="h-6 w-20" />
                </div>
              ))}
            </div>
          ) : state.rapports.length === 0 ? (
            <div className="p-8">
              <EmptyState
                title="Aucun rapport pour ce type"
                description="Lancez une synchronisation pour générer des rapports."
              />
            </div>
          ) : (
            <ul className="divide-y divide-border">
              {state.rapports.map((r) => (
                <li
                  key={r.id}
                  className="flex items-center justify-between gap-3 px-5 py-3.5"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-foreground">
                      {r.titre || r.type}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {r.periode || "—"} ·{" "}
                      {new Date(r.created_at).toLocaleString("fr-FR", {
                        dateStyle: "short",
                        timeStyle: "short",
                      })}
                    </p>
                  </div>
                  <span className="shrink-0 rounded-md bg-secondary px-2.5 py-1 text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
                    {r.type?.replace("_", " ")}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>

        {/* Graphique */}
        <Card className="p-5 lg:col-span-2">
          <h2 className="text-base font-semibold tracking-tight text-foreground">
            Total TTC — répartition
          </h2>
          <p className="mt-1 text-xs text-muted-foreground">
            Par période (compta)
          </p>
          <div className="mt-4">
            {state.loading ? (
              <div
                className="h-40 animate-pulse rounded-lg bg-muted"
                aria-busy="true"
              />
            ) : (
              <BarChart rows={chartRows} />
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
