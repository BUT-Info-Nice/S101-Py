"""Modèles d'application E.Carrechan.

3 tables existantes :
- Facture  : un agrégat (date, client) avec un checksum unique (anti-doublon)
- Rapport  : un bilan comptable / stock (payload JSON)
- SyncRun  : un journal d'exécution de la synchronisation

+ Modèles de réutilisation (CDC §10 « SQL/ORM pour les autres champs ») :
- Client          : fiche client (raison sociale, contact, code)
- Produit         : catalogue produits (référence, désignation, catégorie, prix HT)
- FactureLigne    : ligne de facture, lié à une facture (référence FK)
- Caissier        : fiche caissière (nom, poste, actif)
- Stock           : stock par produit (quantité, emplacement)
- MouvementStock  : journal des mouvements de stock (entrée/sortie)
- JournalComptable: écriture comptable (type, date, montant, catégorie)
"""

from __future__ import annotations

from django.db import models


class Facture(models.Model):
    numero = models.CharField(max_length=64, unique=True)
    date = models.DateField()
    client = models.CharField(max_length=120)
    lignes = models.JSONField(default=list)
    sous_total_ht = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tva = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_ttc = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    source_file = models.CharField(max_length=255, blank=True, default="")
    checksum = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    synced_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name = "Facture"
        verbose_name_plural = "Factures"

    def __str__(self) -> str:
        return f"{self.numero} ({self.client})"


class Rapport(models.Model):
    TYPES = [
        ("compta_jour", "Compta jour"),
        ("compta_sem", "Compta sem"),
        ("stock_jour", "Stock jour"),
        ("stock_sem", "Stock sem"),
    ]
    type = models.CharField(max_length=24, choices=TYPES)
    titre = models.CharField(max_length=200)
    periode = models.CharField(max_length=64, blank=True, default="")
    payload = models.JSONField(default=dict)
    source_file = models.CharField(max_length=255, blank=True, default="")
    checksum = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Rapport"
        verbose_name_plural = "Rapports"

    def __str__(self) -> str:
        return f"{self.type} — {self.periode}"


class SyncRun(models.Model):
    STATUS = [
        ("started", "Démarré"),
        ("success", "Succès"),
        ("error", "Échec"),
    ]
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=STATUS, default="started")
    source = models.CharField(max_length=120, default="cli")
    items_envoyes = models.IntegerField(default=0)
    message = models.TextField(blank=True, default="")
    details = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-started_at"]
        verbose_name = "Run de synchronisation"
        verbose_name_plural = "Runs de synchronisation"

    def __str__(self) -> str:
        return f"{self.status} — {self.started_at}"


# ---------------------------------------------------------------------------
# Modèles de réutilisation — CDC §10 « SQL/ORM »
# ---------------------------------------------------------------------------
class Client(models.Model):
    """Client fiche — réutilisable pour la facturation, la compta, le stock."""

    code = models.CharField(max_length=32, unique=True)
    raison_sociale = models.CharField(max_length=120)
    email = models.EmailField(blank=True, default="")
    telephone = models.CharField(max_length=32, blank=True, default="")
    adresse = models.CharField(max_length=255, blank=True, default="")
    code_postal = models.CharField(max_length=16, blank=True, default="")
    ville = models.CharField(max_length=120, blank=True, default="")
    pays = models.CharField(max_length=64, blank=True, default="France")
    actif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["raison_sociale"]
        verbose_name = "Client"
        verbose_name_plural = "Clients"

    def __str__(self) -> str:
        return f"{self.code} — {self.raison_sociale}"


class Produit(models.Model):
    """Catalogue produits réutilisable."""

    reference = models.CharField(max_length=32, unique=True)
    designation = models.CharField(max_length=255)
    categorie = models.CharField(max_length=64, blank=True, default="")
    prix_ht = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    unit_id = models.CharField(max_length=16, blank=True, default="u")
    actif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["reference"]
        verbose_name = "Produit"
        verbose_name_plural = "Produits"

    def __str__(self) -> str:
        return f"{self.reference} — {self.designation}"


class FactureLigne(models.Model):
    """Ligne de facture — réutilisable pour le compta et le stock."""

    facture = models.ForeignKey(Facture, on_delete=models.CASCADE, related_name="lignes_orm")
    produit = models.ForeignKey(
        Produit, null=True, blank=True, on_delete=models.SET_NULL, related_name="lignes"
    )
    reference = models.CharField(max_length=32)
    designation = models.CharField(max_length=255)
    categorie = models.CharField(max_length=64, blank=True, default="")
    quantite = models.PositiveIntegerField(default=1)
    prix_unitaire_ht = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ["id"]
        verbose_name = "Ligne de facture"
        verbose_name_plural = "Lignes de facture"

    def __str__(self) -> str:
        return f"{self.facture.numero} · {self.reference}"


class Caissier(models.Model):
    """Fiche caissière — réutilisable pour le personnel / l'audit."""

    nom = models.CharField(max_length=120, unique=True)
    poste = models.CharField(max_length=64, blank=True, default="caissier")
    actif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "Caissier"
        verbose_name_plural = "Caissiers"

    def __str__(self) -> str:
        return self.nom


class Stock(models.Model):
    """Stock par produit et emplacement."""

    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name="stocks")
    emplacement = models.CharField(max_length=64, blank=True, default="")
    quantite = models.IntegerField(default=0)
    seuil_alerte = models.IntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["produit", "emplacement"], name="uniq_stock_produit_emplacement"
            )
        ]
        verbose_name = "Stock"
        verbose_name_plural = "Stocks"

    def __str__(self) -> str:
        return f"{self.produit.reference} @ {self.emplacement or 'principal'} : {self.quantite}"


class MouvementStock(models.Model):
    """Journal de mouvements de stock (entrée/sortie)."""

    TYPES = [
        ("entree", "Entrée"),
        ("sortie", "Sortie"),
        ("ajustement", "Ajustement"),
    ]

    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name="mouvements")
    type = models.CharField(max_length=16, choices=TYPES)
    quantite = models.IntegerField()
    date = models.DateField()
    motif = models.CharField(max_length=255, blank=True, default="")
    reference = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name = "Mouvement de stock"
        verbose_name_plural = "Mouvements de stock"

    def __str__(self) -> str:
        return f"{self.date} {self.produit.reference} {self.type} {self.quantite}"


class JournalComptable(models.Model):
    """Écriture comptable — réutilisable pour le compta."""

    TYPES = [
        ("vente", "Vente"),
        ("achat", "Achat"),
        ("ajustement", "Ajustement"),
        ("avoir", "Avoir"),
    ]

    date = models.DateField()
    type = models.CharField(max_length=16, choices=TYPES)
    libelle = models.CharField(max_length=255)
    categorie = models.CharField(max_length=64, blank=True, default="")
    debit = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reference = models.CharField(max_length=64, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name = "Journal comptable"
        verbose_name_plural = "Journaux comptables"

    def __str__(self) -> str:
        return f"{self.date} {self.type} {self.libelle} ({self.debit}/{self.credit})"
