"""Sérialiseurs pour l'API E.Carrechan."""

from __future__ import annotations

from rest_framework import serializers

from .models import Facture, Rapport, SyncRun


class FactureSerializer(serializers.ModelSerializer):
    class Meta:
        model = Facture
        fields = [
            "id",
            "numero",
            "date",
            "client",
            "lignes",
            "sous_total_ht",
            "tva",
            "total_ttc",
            "source_file",
            "checksum",
            "created_at",
            "synced_at",
        ]
        read_only_fields = ["id", "created_at", "synced_at"]


class RapportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rapport
        fields = [
            "id",
            "type",
            "titre",
            "periode",
            "payload",
            "source_file",
            "checksum",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class SyncRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = SyncRun
        fields = [
            "id",
            "started_at",
            "finished_at",
            "status",
            "source",
            "items_envoyes",
            "message",
            "details",
        ]
        read_only_fields = [
            "id",
            "started_at",
            "finished_at",
            "source",
            "status",
            "details",
        ]
