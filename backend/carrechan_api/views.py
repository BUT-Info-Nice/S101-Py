"""Vues de l'API E.Carrechan (SF-07 — feature « sync »).

Endpoints :
  GET  /api/health/
  GET  /api/factures/          (?day=YYYY-MM-DD, ?client=, ?search=, ?limit=, ?offset=)
  GET  /api/factures/{id}/
  GET  /api/rapports/          (?type=compta_jour, ?limit=)
  GET  /api/sync/status/
  POST /api/sync/receive/      (payload {"factures": [...], "rapports": [...], "meta": {...}})
  POST /api/sync/trigger/      (payload {"file": "data/exemple.csv"?}) — lance le CLI asynchronement
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from django.conf import settings
from django.db import models
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Facture, Rapport, SyncRun
from .serializers import FactureSerializer, RapportSerializer, SyncRunSerializer


def _canonical(data: dict) -> str:
    """Sérialisation canonique (triée, sans espaces) pour le checksum."""
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _checksum_of(payload: dict) -> str:
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
class HealthView(APIView):
    permission_classes = []

    def get(self, request):
        return Response(
            {
                "status": "ok",
                "version": "1.0.0",
                "service": "carrechan-backend",
                "time": datetime.datetime.now(tz=datetime.UTC).isoformat(),
            }
        )


# ---------------------------------------------------------------------------
# Factures
# ---------------------------------------------------------------------------
class FacturesView(APIView):
    permission_classes = []

    def get(self, request):
        qs = Facture.objects.all()
        day = request.query_params.get("day")
        client = request.query_params.get("client")
        search = request.query_params.get("search")
        limit = request.query_params.get("limit")
        offset = request.query_params.get("offset")

        if day:
            qs = qs.filter(date=day)
        if client:
            qs = qs.filter(client__icontains=client)
        if search:
            qs = qs.filter(models.Q(client__icontains=search) | models.Q(numero__icontains=search))

        try:
            total = qs.count()
        except Exception:  # noqa: BLE001 — DB may be unavailable; default to 0
            total = 0
        if limit:
            try:
                qs = qs[: int(limit)]
            except ValueError:
                pass
        if offset:
            try:
                qs = qs[int(offset) :]
            except ValueError:
                pass

        serializer = FactureSerializer(qs, many=True)
        return Response({"results": serializer.data, "count": total})


class FactureDetailView(APIView):
    permission_classes = []

    def get(self, request, pk: int):
        try:
            facture = Facture.objects.get(pk=pk)
        except Facture.DoesNotExist:
            return Response({"detail": "Facture introuvable"}, status=404)
        return Response(FactureSerializer(facture).data)


# ---------------------------------------------------------------------------
# Rapports
# ---------------------------------------------------------------------------
class RapportsView(APIView):
    permission_classes = []

    def get(self, request):
        qs = Rapport.objects.all()
        type_filter = request.query_params.get("type")
        if type_filter:
            qs = qs.filter(type=type_filter)
        try:
            limit = int(request.query_params.get("limit", "50"))
        except ValueError:
            limit = 50
        rapports = list(qs[:limit])
        serializer = RapportSerializer(rapports, many=True)
        return Response({"results": serializer.data, "count": qs.count()})


# ---------------------------------------------------------------------------
# Sync — receive (upsert par checksum) + status + trigger
# ---------------------------------------------------------------------------
class SyncReceiveView(APIView):
    """Payload : {"factures": [...], "rapports": [...], "meta": {...}}."""

    permission_classes = []

    def post(self, request):
        try:
            payload = request.data or {}
            if not isinstance(payload, dict):
                return Response({"detail": "Payload JSON attendu"}, status=400)

            factures_in = payload.get("factures", [])
            rapports_in = payload.get("rapports", [])

            created_f = 0
            skipped_f = 0
            invalid_f = 0
            for raw in factures_in:
                try:
                    numero = (raw or {}).get("numero", "")
                    date_str = (raw or {}).get("date", "")
                    client = (raw or {}).get("client", "")
                    checksum = (raw or {}).get("checksum") or _checksum_of(raw)
                    if not numero or not date_str or not client:
                        raise serializers.ValidationError("numero/date/client requis")
                    if Facture.objects.filter(checksum=checksum).exists():
                        skipped_f += 1
                        continue
                    lignes = raw.get("lignes", [])
                    sous_total_ht = float(raw.get("sous_total_ht", 0))
                    tva = float(raw.get("tva", 0))
                    total_ttc = float(raw.get("total_ttc", 0))
                    Facture.objects.create(
                        numero=numero,
                        date=date_str,
                        client=client,
                        lignes=lignes,
                        sous_total_ht=sous_total_ht,
                        tva=tva,
                        total_ttc=total_ttc,
                        source_file=raw.get("source_file", ""),
                        checksum=checksum,
                        synced_at=datetime.datetime.now(tz=datetime.UTC),
                    )
                    created_f += 1
                except (ValueError, KeyError, serializers.ValidationError):
                    invalid_f += 1
            rapports_created = 0
            rapports_skipped = 0
            for raw in rapports_in:
                try:
                    rtype = raw.get("type", "")
                    periode = raw.get("periode", "")
                    titre = f"{rtype} — {periode}".strip(" ").rstrip("—").strip(" ")
                    payload_json = raw if isinstance(raw, dict) else {}
                    checksum = _checksum_of(payload_json)
                    if Rapport.objects.filter(checksum=checksum).exists():
                        rapports_skipped += 1
                        continue
                    Rapport.objects.create(
                        type=rtype if rtype in dict(Rapport.TYPES) else "compta_jour",
                        titre=titre[:200] or "rapport",
                        periode=str(periode)[:64],
                        payload=payload_json,
                        source_file=str(raw.get("source", raw.get("source_file", "")))[:255],
                        checksum=checksum,
                    )
                    rapports_created += 1
                except (ValueError, KeyError, serializers.ValidationError):
                    pass

            total_items = created_f + rapports_created
            run = SyncRun.objects.create(
                status="success",
                items_envoyes=total_items,
                message=f"{created_f} facture(s), {rapports_created} rapport(s)",
                details={
                    "created_factures": created_f,
                    "skipped_factures": skipped_f,
                    "invalid_factures": invalid_f,
                    "created_rapports": rapports_created,
                    "skipped_rapports": rapports_skipped,
                    "meta": payload.get("meta", {}),
                },
                source="cli",
            )
            run.refresh_from_db()
            return Response(
                {
                    "created": created_f,
                    "updated": 0,  # pas de mise à jour — idempotence par checksum
                    "skipped": skipped_f,
                    "invalid": invalid_f,
                    "rapports_created": rapports_created,
                    "rapports_skipped": rapports_skipped,
                    "run_id": run.id,
                    "status": "success",
                },
                status=201 if total_items else 200,
            )

        except Exception as e:  # noqa: BLE001
            return Response({"detail": f"Erreur serveur: {e}"}, status=500)


class SyncStatusView(APIView):
    permission_classes = []

    def get(self, request):
        runs = SyncRun.objects.all()[:10]
        return Response(
            {
                "last_run": SyncRunSerializer(SyncRun.objects.first()).data
                if SyncRun.objects.exists()
                else None,
                "total_runs": SyncRun.objects.count(),
                "total_factures": Facture.objects.count(),
                "total_rapports": Rapport.objects.count(),
                "runs": SyncRunSerializer(runs, many=True).data,
            }
        )


class SyncTriggerView(APIView):
    """Lance `carrechan sync <file>` en tâche de fond (subprocess)."""

    permission_classes = []

    def post(self, request):
        payload = request.data or {}
        file_arg = payload.get("file", settings.CARRECHAN_DATA_FILE)
        file_path = Path(file_arg)
        if not file_path.is_absolute():
            file_path = settings.CARRECHAN_ROOT / file_arg

        cli_dir = settings.CARRECHAN_CLI_DIR
        env = dict(os.environ)
        env["PYTHONPATH"] = str(cli_dir) + (
            ":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
        )

        backend_url = payload.get("backend_url", settings.CARRECHAN_BACKEND_URL)

        try:
            subprocess.Popen(  # noqa: S603 — commande contrôlée, locale et interne
                [
                    sys.executable,
                    "-m",
                    "carrechan_cli",
                    "sync",
                    str(file_path),
                    "--backend",
                    backend_url,
                ],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError as e:
            return Response({"detail": f"Impossible de lancer le CLI: {e}"}, status=500)

        return Response(
            {
                "status": "triggered",
                "file": str(file_path),
                "backend_url": backend_url,
                "note": "Le CLI a été démarré en arrière-plan. Prudence : consultez /api/sync/status/ après quelques secondes.",
            },
            status=202,
        )


# ---------------------------------------------------------------------------
# Pour le débogage : admin surface
# ---------------------------------------------------------------------------
@api_view(["GET"])
@permission_classes([])
def health_check_alias(request):  # alias pour curl simple
    return Response({"status": "ok"})
