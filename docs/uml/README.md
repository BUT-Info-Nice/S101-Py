# UML diagrams — E.Carrechan

Sources PlantUML (`.puml`) destinées à être rendues avec PlantUML (java -jar plantuml.jar …)
ou les extensions IDEs. Le rendu HTML du CDC (`CAHIER_DES_CHARGES.html`) affiche ces sources
en blocs de code et embarque un diagramme architecture SVG statique.

Tous les diagrammes se lisent en anglais (labels) pour compatibilité internationale ; la mise en page est neutre.

## Inventaire

| Fichier                               | Type                      | Description                                                                                                             |
| ------------------------------------- | ------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `01-architecture.puml`                | C4 niveau contexte        | Services externes, CLI, API, React, SQLite                                                                              |
| `02-sequence-sync.puml`               | Séquence                  | Flux `Lancer la synchronisation`                                                                                        |
| `03-er.puml`                          | ERD (entités & relations) | 10 tables : Facture, Rapport, SyncRun, Client, Produit, FactureLigne, Caissier, Stock, MouvementStock, JournalComptable |
| `04-components.puml`                  | Composants                | Frontend / Backend / CLI / Persistance / Données                                                                        |
| `05-deployment.puml`                  | Déploiement               | Local → serveur IUT (nginx + Django + SQLite)                                                                           |
| `06-activity-sync.puml`               | Activité                  | Flux de sync (fork/join)                                                                                                |
| `07-class.puml`                       | Classes                   | Domain model CLI (Ticket, ValidationIssue, ComptaRapport, Factory)                                                      |
| `08-sequence-facture-validation.puml` | Séquence                  | Validation ligne CSV                                                                                                    |

## Architecture SVG statique

`architecture.svg` — rendu C4 niveau contexte (généré à la main, aligné sur `01-architecture.puml`).

## Comment re-rendre les .puml

```bash
java -jar plantuml.jar -tpuml *.puml      # texte
java -jar plantuml.jar -tpng *.puml       # PNG
```
