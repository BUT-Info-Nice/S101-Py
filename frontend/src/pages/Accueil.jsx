import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, asResults } from "../api/client";
import KpiCard from "../components/KpiCard";
import StatusBadge from "../components/StatusBadge";
import PageHeader from "../components/PageHeader";
import ErrorNotice from "../components/ErrorNotice";
import BrandMark from "../components/BrandMark";
import {
  Button,
  Card,
  CardHeader,
  CardTitle,
  CardContent,
  Skeleton,
} from "../components/ui";
import { money, formatTime } from "../lib/utils";

/**
 * Page d'accueil — KPIs consolidés (TTC, factures, rapports, sync) + navigation rapide.
 */
export default function Accueil() {
  const navigate = useNavigate();
  const [state, setState] = useState({
    loading: true,
    factures: [],
    rapports: [],
    status: null,
    error: null,
  });

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const [facturesR, rapportsR, statusR] = await Promise.allSettled([
        api.factures({ limit: 500 }),
        api.rapports({ limit: 50 }),
        api.syncStatus(),
      ]);
      if (cancelled) return;
      const factures =
        facturesR.status === "fulfilled" ? asResults(facturesR.value) : [];
      const rapports =
        rapportsR.status === "fulfilled" ? asResults(rapportsR.value) : [];
      const status = statusR.status === "fulfilled" ? statusR.value : null;
      const failed = [facturesR, rapportsR, statusR].some(
        (r) => r.status === "rejected",
      );
      setState({
        loading: false,
        factures,
        rapports,
        status,
        error: failed
          ? "Certains endpoints sont indisponibles — vérifiez que le backend est démarré (make backend)."
          : null,
      });
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const today = new Date().toISOString().slice(0, 10);
  const facturesJour = state.factures.filter((f) => f.date === today);
  const totalTtc = (list) =>
    list.reduce((s, f) => s + Number(f.total_ttc ?? 0), 0);
  const totalTtcJour = totalTtc(facturesJour);
  const lastRun = state.status?.last_run;

  return (
    <div className="space-y-6">
      {/* Hero */}
      <section className="relative overflow-hidden rounded-xl border border-border bg-gradient-to-br from-navy-950 via-navy-900 to-navy-950 p-6 text-white sm:p-8">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-primary/20 blur-3xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -left-10 top-20 h-48 w-48 rounded-full bg-cyan-400/10 blur-3xl"
        />
        <div className="relative">
          <p className="text-[11px] font-semibold uppercase tracking-[0.28em] text-cyan-300">
            Reprise après la panne
          </p>
          <h1 className="mt-2 max-w-2xl font-display text-3xl font-bold leading-tight tracking-tight sm:text-4xl">
            La grande surface E.Carrechan fonctionne à nouveau.
          </h1>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-slate-300">
            Comptes, stocks et factures sont reconstruits à partir des fichiers
            journaliers de tickets. Cette interface donne une vue d'ensemble
            fiable de la reprise.
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Button onClick={() => navigate("/sync")} size="lg">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                className="h-4 w-4"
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
              Lancer la synchronisation
            </Button>
            <Button
              variant="secondary"
              size="lg"
              onClick={() => navigate("/factures")}
            >
              Voir les factures →
            </Button>
          </div>
        </div>
      </section>

      {state.error && (
        <ErrorNotice tone="warning" title="Certains endpoints indisponibles">
          {state.error}
        </ErrorNotice>
      )}

      {/* KPI grid */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Total TTC du jour"
          value={money(totalTtcJour)}
          hint={`${facturesJour.length} facture(s) aujourd'hui`}
          loading={state.loading}
        />
        <KpiCard
          label="Factures synchronisées"
          value={String(state.factures.length)}
          hint="depuis les fichiers de tickets"
          loading={state.loading}
        />
        <KpiCard
          label="Rapports générés"
          value={String(state.rapports.length)}
          hint="compta + stocks"
          loading={state.loading}
        />
        <KpiCard
          label="Dernière synchronisation"
          value={lastRun ? lastRun.status : "—"}
          hint={
            lastRun
              ? `${lastRun.items_envoyes} objet(s) · ${formatTime(lastRun.started_at)}`
              : "aucune sync enregistrée"
          }
          loading={state.loading}
        />
      </section>

      {/* Derniers rapports + dernières factures */}
      <section className="grid grid-cols-1 gap-5 lg:grid-cols-5">
        <Card className="lg:col-span-3">
          <CardHeader className="flex flex-row items-center justify-between gap-2">
            <CardTitle>Derniers rapports</CardTitle>
            <button
              className="text-sm font-medium text-primary hover:underline"
              onClick={() => navigate("/rapports")}
            >
              Tout voir →
            </button>
          </CardHeader>
          <CardContent className="pt-0">
            {state.loading ? (
              <div className="space-y-3">
                {[0, 1, 2].map((i) => (
                  <Skeleton key={i} className="h-9" />
                ))}
              </div>
            ) : state.rapports.length === 0 ? (
              <p className="py-4 text-sm text-muted-foreground">
                Aucun rapport pour l'instant. Lancez une synchronisation.
              </p>
            ) : (
              <ul className="divide-y divide-border">
                {state.rapports.slice(0, 5).map((r) => (
                  <li
                    key={r.id}
                    className="flex items-center justify-between gap-3 py-2.5 text-sm"
                  >
                    <span className="truncate text-foreground">
                      {r.titre || `${r.type} — ${r.periode}`}
                    </span>
                    <span className="shrink-0 text-xs uppercase tracking-wider text-muted-foreground">
                      {r.type?.replace("_", " ")}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader className="p-0 pb-2">
            <CardTitle>Dernières factures</CardTitle>
          </CardHeader>
          <CardContent className="pt-0">
            {state.loading ? (
              <div className="space-y-3">
                {[0, 1, 2, 3].map((i) => (
                  <Skeleton key={i} className="h-10" />
                ))}
              </div>
            ) : state.factures.length === 0 ? (
              <p className="py-4 text-sm text-muted-foreground">
                Aucune facture. Lancez la sync.
              </p>
            ) : (
              <ul className="divide-y divide-border">
                {state.factures.slice(0, 4).map((f) => (
                  <li
                    key={f.id}
                    className="flex items-center justify-between gap-3 py-2.5 text-sm"
                  >
                    <div className="min-w-0">
                      <p className="truncate font-mono text-xs font-semibold text-foreground">
                        {f.numero}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {f.client}
                      </p>
                    </div>
                    <span className="shrink-0 font-mono text-sm tabular-nums text-foreground">
                      {money(f.total_ttc)}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </section>

      <div className="flex flex-wrap gap-3">
        <Button variant="outline" onClick={() => navigate("/rapports")}>
          Voir les rapports →
        </Button>
        <Button variant="outline" onClick={() => navigate("/sync")}>
          Voir la synchronisation →
        </Button>
      </div>
    </div>
  );
}
