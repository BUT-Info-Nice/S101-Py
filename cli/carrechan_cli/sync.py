"""Synchronisation HTTP CLI ↔ Django (SF-07).

Le CLI compose factures + rapports à partir d'un fichier CSV, calcule les
checksums et pousse le tout vers `POST /api/sync/receive/` du backend.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

from .factures import build_factures
from .parser import parse_tickets
from .reports import compta_jour, compta_sem, stock_jour, stock_sem


def build_payload(file_path: str | Path) -> dict:
    """Recalcule factures + rapports et retourne le payload pour la sync."""
    file_path = Path(file_path)
    tickets, issues = parse_tickets(file_path)
    factures = build_factures(tickets, str(file_path))
    rapports = []
    rapports.append(compta_jour(tickets, str(file_path)))
    rapports.append(stock_jour(tickets, str(file_path)))
    for r in compta_sem(tickets, str(file_path)):
        rapports.append(r)
    for r in stock_sem(tickets, str(file_path)):
        rapports.append(r)
    return {
        "factures": [f.to_dict() for f in factures],
        "rapports": rapports,
        "meta": {
            "source_file": str(file_path),
            "tickets": len(tickets),
            "issues": len(issues),
            "issues_detail": [f"{i.row} — {i.message}" for i in issues[:20]],
        },
    }


def push(base_url: str, payload: dict, timeout: float = 10.0) -> dict:
    """Envoie le payload vers /api/sync/receive/ et retourne le résultat."""
    base_url = base_url.rstrip("/")
    url = f"{base_url}/api/sync/receive/"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "carrechan-cli/1.0")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            body = json.loads(resp.read().decode("utf-8"))
            return {"ok": True, "base_url": base_url, "response": body}
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", errors="replace")[:400]
        except Exception:  # noqa: S110 — détail optionnel non essentiel
            pass
        return {"ok": False, "base_url": base_url, "error": f"HTTP {e.code}", "detail": detail}
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        return {"ok": False, "base_url": base_url, "error": f"connexion : {e}"}


def sync_file(file_path: str | Path, backend: str, timeout: float = 10.0) -> dict:
    """Pipeline complet : parse → calcule → push → résultat lisible."""
    payload = build_payload(file_path)
    result = push(backend, payload, timeout=timeout)
    result["meta"] = payload["meta"]
    return result
