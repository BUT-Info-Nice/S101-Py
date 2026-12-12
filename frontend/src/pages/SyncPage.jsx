import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import StatusBadge from "../components/StatusBadge";
import PageHeader from "../components/PageHeader";
import ErrorNotice from "../components/ErrorNotice";
import { Button, Card, Skeleton } from "../components/ui";
import { formatTime } from "../lib/utils";

/**
 * Page Sync — feature phare "sync".
 * Pilotage et suivi de la synchronisation entre le CLI et le backend.
 */
export default function SyncPage() {
  const navigate = useNavigate();
  const [status, setStatus] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);

  const load = useCallback(async () => {
    try {
      const data = await api.syncStatus();
      setStatus(data);
      setError(null);
    } catch (err) {
      setError("Backend indisponible : " + err.message);
    }
  }, []);

  useEffect(() => {
    load();
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, [load]);

  const trigger = async () => {
    setBusy(true);
    setMessage(null);
    try {
      await api.syncTrigger("data/exemple.csv");
      setMessage(
        "Synchronisation déclenchée en arrière-plan — vérifiez le compteur, quelques secondes…",
      );
      setTimeout(load, 6000);
    } catch (err) {
      setMessage("Échec du trigger : " + err.message);
    } finally {
      setBusy(false);
    }
  };

  const lastRun = status?.last_run;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Pipeline de sync"
        title="Synchronisation"
        description="Le CLI calcule factures et rapports, puis les pousse vers le backend. Le web les affiche ici et permet de relancer la sync à la demande."
        actions={
          <Button onClick={trigger} disabled={busy} aria-busy={busy} size="lg">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              className={`h-4 w-4 ${busy ? "animate-spin" : ""}`}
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
            {busy ? "Déclenchement…" : "Lancer la synchronisation"}
          </Button>
        }
      />

      {error && (
        <ErrorNotice title="Backend indisponible">
          {error} — démarrez le backend (make backend) ou vérifiez le port 8000.
        </ErrorNotice>
      )}
      {message && (
        <div className="flex items-start gap-3 rounded-lg border border-primary/30 bg-primary/5 p-4 text-sm text-primary-foreground">
          <span className="text-primary">ℹ</span>
          <span>{message}</span>
        </div>
      )}

      {/* KPI grid */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Kpi
          label="Runs enregistrés"
          value={status ? String(status.total_runs ?? 0) : "—"}
          hint="total historique"
          loading={!status}
        />
        <Kpi
          label="Factures en base"
          value={status ? String(status.total_factures ?? 0) : "—"}
          hint="après sync"
          loading={!status}
        />
        <Kpi
          label="Rapports en base"
          value={status ? String(status.total_rapports ?? 0) : "—"}
          hint="compta + stock"
          loading={!status}
        />
        <Kpi
          label="Dernière run"
          value={
            lastRun
              ? lastRun.status === "success"
                ? "✓ Succès"
                : lastRun.status === "error"
                  ? "✗ Échec"
                  : String(lastRun.status)
              : "—"
          }
          hint={lastRun ? formatTime(lastRun.started_at) : "aucune run"}
          loading={!status}
          badge={<StatusBadge status={lastRun?.status ?? "idle"} />}
        />
      </section>

      {/* Dernier run */}
      {lastRun && (
        <Card className="p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-lg font-bold tracking-tight text-foreground">
              Dernier run
            </h2>
            <StatusBadge status={lastRun.status} />
          </div>
          <dl className="mt-4 grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
            <Detail label="Démarrée" value={formatTime(lastRun.started_at)} />
            <Detail
              label="Objets envoyés"
              value={String(lastRun.items_envoyes ?? 0)}
            />
            <Detail label="Source" value={lastRun.source ?? "cli"} />
            <Detail label="Message" value={lastRun.message ?? "—"} />
          </dl>
          {lastRun.details && (
            <div className="mt-4 rounded-lg bg-muted p-4 text-xs leading-relaxed text-muted-foreground">
              <p className="font-semibold text-foreground">Détails</p>
              <pre className="mt-1 max-h-56 overflow-auto whitespace-pre-wrap font-mono text-[11px] leading-relaxed">
                {JSON.stringify(lastRun.details, null, 2)}
              </pre>
            </div>
          )}
        </Card>
      )}

      {/* Historique */}
      <Card className="p-5">
        <h2 className="text-lg font-bold tracking-tight text-foreground">
          Historique des runs
        </h2>
        {!status || (status.runs || []).length === 0 ? (
          <p className="mt-3 text-sm text-muted-foreground">
            Aucune synchronisation enregistrée pour le moment.
          </p>
        ) : (
          <ul className="mt-3 divide-y divide-border">
            {(status.runs || []).map((run) => (
              <li
                key={run.id}
                className="flex items-center justify-between gap-3 py-2.5 text-sm"
              >
                <div className="min-w-0">
                  <p className="truncate text-foreground">
                    <span className="font-mono text-xs text-muted-foreground">
                      run #{run.id}
                    </span>{" "}
                    · <span>{formatTime(run.started_at)}</span>
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {run.message || "—"} · {run.items_envoyes ?? 0} objet(s)
                  </p>
                </div>
                <StatusBadge status={run.status} />
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card className="p-5">
        <h3 className="text-base font-bold tracking-tight text-foreground">
          Comment ça marche ?
        </h3>
        <ol className="mt-2 list-decimal space-y-1.5 pl-5 text-sm text-muted-foreground">
          <li>
            <strong>Lecture</strong> — le CLI lit{" "}
            <code className="rounded bg-muted px-1 py-0.5 font-mono text-xs text-foreground">
              data/*.csv
            </code>{" "}
            et valide chaque ligne.
          </li>
          <li>
            <strong>Calcul</strong> — compta-jour/sem, stock-jour/sem et
            factures (txt + html).
          </li>
          <li>
            <strong>Push</strong> —{" "}
            <code className="rounded bg-muted px-1 py-0.5 font-mono text-xs text-foreground">
              POST /api/sync/receive/
            </code>{" "}
            ; chaque objet est dédupliqué par checksum sha256.
          </li>
          <li>
            <strong>Web</strong> — cette page affiche l'état ; cliquer sur «
            Lancer la synchronisation » relance le CLI en arrière-plan.
          </li>
        </ol>
      </Card>

      <div className="flex flex-wrap gap-3">
        <Button variant="outline" onClick={() => navigate("/factures")}>
          Voir les factures →
        </Button>
        <Button variant="outline" onClick={() => navigate("/rapports")}>
          Voir les rapports →
        </Button>
      </div>
    </div>
  );
}

function Kpi({ label, value, hint, badge, loading }) {
  return (
    <Card className="p-5">
      <p className="text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">
        {label}
      </p>
      {loading ? (
        <Skeleton className="mt-2 h-7 w-24" />
      ) : (
        <p className="mt-1.5 truncate font-display text-2xl font-bold tracking-tight text-foreground tabular-nums">
          {value}
        </p>
      )}
      {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
      {badge && <div className="mt-3">{badge}</div>}
    </Card>
  );
}

function Detail({ label, value }) {
  return (
    <div>
      <dt className="text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
        {label}
      </dt>
      <dd className="mt-0.5 break-words text-sm text-foreground">{value}</dd>
    </div>
  );
}
