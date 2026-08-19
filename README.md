# 📈 Deribit Options Exposure Analyzer

Outil Python permettant de récupérer les données des options Bitcoin depuis l'API Deribit et de calculer l'**exposition Delta (DEX)** et l'**exposition Gamma (GEX)** par strike et par fenêtre d'expiration.

---

## Présentation

Cet outil récupère les options BTC disponibles sur Deribit, télécharge les données de marché associées à chaque instrument et calcule les expositions agrégées **DEX** et **GEX**.

L'analyse peut être réalisée sur différentes fenêtres d'expiration, par exemple :

- **1 jour**
- **7 jours**
- tout autre nombre de jours si nécessaire

Les résultats sont présentés sous forme de graphiques représentant la distribution des expositions autour du prix spot actuel du BTC.

L'outil dispose également d'un **mode hors ligne**, permettant d'analyser les données précédemment téléchargées sans effectuer de nouvelles requêtes vers l'API.

---

## Structure du projet

```text
.
├── main.py                     # Récupération des données, filtrage, calculs et graphiques
├── mod_logging.py              # Module local de gestion des logs
├── requirements.txt            # Modules Python nécessaires à l'exécution
├── ticker_data.json            # Cache des données des instruments (généré automatiquement)
├── ticker_details_data.json    # Cache des données de marché (généré automatiquement)
├── results/                    # Graphiques générés (créé automatiquement)
└── README.md
```

---

## Prérequis

Les dépendances Python sont les suivantes :

```text
requests
pandas
matplotlib
```

Installation avec :

```bash
pip install -r requirements.txt
```

---

## Source des données

Le projet utilise l'**API publique de Deribit**.

Aucune clé API ni authentification n'est nécessaire.

Les endpoints suivants sont utilisés :

```text
/public/get_instruments
/public/ticker
```

`get_instruments` permet de récupérer les contrats d'options BTC disponibles.

`public/ticker` permet ensuite de récupérer les données de marché de chaque option.

---

## Utilisation

### Récupération des données en temps réel

Exécuter :

```bash
python deribit_api.py
```

Le script récupère les options BTC disponibles sur Deribit ainsi que les données de marché correspondantes.

Les données sont ensuite sauvegardées localement dans :

```text
ticker_data.json
ticker_details_data.json
```

Le script calcule ensuite les expositions DEX et GEX pour les fenêtres d'expiration configurées.

---

### Mode hors ligne

Les données précédemment téléchargées peuvent être réutilisées sans contacter l'API Deribit :

```python
deribit = get_data("BTC", offline=True)
```

Ce mode est notamment utile pour analyser plusieurs fois un même jeu de données ou tester des modifications de la logique de calcul.

---

## Fenêtres d'expiration

L'analyse est effectuée à l'aide de la fonction :

```python
process_by_day()
```

Par exemple :

```python
process_by_day(deribit, 1)
process_by_day(deribit, 7)
```

Exemple :

| Période | Description |
|---:|---|
| 1 | Options expirant dans les prochaines 24 heures |
| 7 | Options expirant dans les 7 prochains jours |

Seules les options dont l'horodatage d'expiration est compris entre **maintenant** et **maintenant + N jours** sont prises en compte.

---

## DEX — Delta Exposure

Le **DEX (Delta Exposure)** représente l'exposition Delta agrégée des options sélectionnées.

Le calcul utilisé est :

```text
DEX = Open Interest × Delta × Spot² × 0.01
```

L'exposition obtenue est ensuite agrégée par strike.

Une valeur DEX positive indique une exposition Delta positive, tandis qu'une valeur négative indique une exposition Delta négative.

---

## GEX — Gamma Exposure

Le **GEX (Gamma Exposure)** représente l'exposition Gamma agrégée des options sélectionnées.

Le calcul utilisé est :

```text
GEX = Sign × Open Interest × Gamma × Spot² × 0.01
```

Le type d'option détermine le signe :

```text
Call → +1
Put  → -1
```

Le Gamma est toujours positif ; le signe est donc introduit en fonction du type d'option.

L'exposition obtenue est ensuite agrégée par strike.

---

## Graphiques

Deux graphiques sont générés pour chaque fenêtre d'expiration :

- **DEX**
- **GEX**

Les graphiques présentent l'exposition par strike, exprimée en millions de dollars.

Afin d'améliorer la lisibilité, seuls les strikes compris dans la plage suivante sont affichés :

```text
80 % du Spot ≤ Strike ≤ 120 % du Spot
```

Les expositions positives et négatives sont différenciées visuellement.

---

## Résultats

Les graphiques générés sont enregistrés dans le dossier `results` :

```text
results/
├── dex_1d_chart.png
├── gex_1d_chart.png
├── dex_7d_chart.png
└── gex_7d_chart.png
```

Le dossier `results` est créé automatiquement s'il n'existe pas.

---

## Mise en cache des données

Deux fichiers JSON sont enregistrés dans le dossier `results` pour mettre en cache les données récupérées depuis Deribit si on utilise le mode hors-ligne :

```text
ticker_data.json
ticker_details_data.json
```

### `ticker_data.json`

Contient la liste des instruments d'options BTC disponibles, notamment :

- Nom de l'instrument
- Strike
- Type d'option
- Horodatage de création
- Horodatage d'expiration

### `ticker_details_data.json`

Contient les données de marché de chaque instrument, notamment :

- Open Interest
- Index Price
- Delta
- Gamma

---

## Récupération parallèle des données

Les informations de marché des différentes options sont récupérées en parallèle à l’aide de `ThreadPoolExecutor`. Toutefois, les requêtes simultanées ne semblent pas fonctionner correctement, probablement en raison d’une limitation du nombre de requêtes concurrentes imposée par l’API Deribit.

Le nombre maximal de requêtes simultanées est défini par :

```python
max_workers = 1
```

Chaque requête dispose d'un délai d'attente maximal de :

```python
session_timeout = 3
```

En cas d'échec, une requête peut être réessayée jusqu'à :

```python
max_retries = 3
```

Un délai d'attente progressif est appliqué entre les tentatives.

---

## Fonctionnement

```text
                       API Deribit
                           │
                           ▼
                 Récupération des
                  instruments BTC
                           │
                           ▼
                Récupération des
                  données des options
                           │
                           ▼
             ┌─────────────────────────┐
             │ Open Interest            │
             │ Index Price              │
             │ Delta                    │
             │ Gamma                    │
             └─────────────────────────┘
                           │
                           ▼
                 Filtrage des dates
                    d'expiration
                           │
                           ▼
                  Calcul DEX / GEX
                           │
                           ▼
                Agrégation par strike
                           │
                     ┌─────┴─────┐
                     ▼           ▼
                    DEX         GEX
                     │           │
                     └─────┬─────┘
                           ▼
                  Génération des
                    graphiques
                           │
                           ▼
                       results/
```

---

## Remarques

- Les données sont récupérées depuis l'API publique de Deribit.
- Aucune authentification n'est nécessaire.
- Le filtrage des expirations utilise des horodatages UTC.
- Le prix spot actuel du BTC est calculé à partir de la médiane des `index_price` des options sélectionnées.
- Les expositions DEX et GEX sont agrégées par strike.
- La convention de signe du GEX repose sur le type d'option et ne permet pas de déterminer directement le positionnement réel des market makers.
- Les valeurs d'exposition peuvent évoluer rapidement avec les variations du prix du BTC, de la volatilité implicite, du Delta, du Gamma et de l'Open Interest.
- Les calculs sont destinés à l'analyse des marchés et ne constituent pas un conseil financier.