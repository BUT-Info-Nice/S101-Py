"""Routes de l'API E.Carrechan."""

from django.urls import path

from .views import (
    FactureDetailView,
    FacturesView,
    HealthView,
    RapportsView,
    SyncReceiveView,
    SyncStatusView,
    SyncTriggerView,
)

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("factures/", FacturesView.as_view(), name="factures"),
    path("factures/<int:pk>/", FactureDetailView.as_view(), name="facture_detail"),
    path("rapports/", RapportsView.as_view(), name="rapports"),
    path("sync/receive/", SyncReceiveView.as_view(), name="sync-receive"),
    path("sync/status/", SyncStatusView.as_view(), name="sync-status"),
    path("sync/trigger/", SyncTriggerView.as_view(), name="sync-trigger"),
]
