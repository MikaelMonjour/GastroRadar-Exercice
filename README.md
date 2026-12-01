<div align="center">

<img src="src/gastro_radar/static/favicon.svg" alt="GastroRadar" width="76" height="76" />

# GastroRadar

**Terrain d'entraînement local pour apprendre le Web Scraping, le Nettoyage et l'Enrichissement de données.**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.x-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![SQLite](https://img.shields.io/badge/SQLite-411k%20lignes-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Leaflet](https://img.shields.io/badge/Leaflet-OSM-199900?style=for-the-badge&logo=leaflet&logoColor=white)](https://leafletjs.com/)
[![Note /40](https://img.shields.io/badge/%C3%89valuation-40%20points-00AA6C?style=for-the-badge)](#bar%C3%A8me-d%C3%A9valuation--note-sur-40)

[Aperçu](#-aperçu-de-lapplication) · [Installation](#-installation-et-lancement) · [L'exercice](#-lexercice-à-réaliser) · [Sources d'enrichissement](#-sources-denrichissement-recommandées) · [Démarche](#-démarche-attendue) · [Barème /40](#-barème-dévaluation--note-sur-40)

</div>

---

## 📸 Aperçu de l'application

<p align="center">
  <img src="docs/screenshots/home.png" alt="Page d'accueil GastroRadar — principales villes de France" width="100%" />
  <br />
  <em>Page d'accueil : recherche par ville et accès aux principales villes de France (411 028 établissements).</em>
</p>

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/city.png" alt="Liste paginée des restaurants d'une ville" width="100%" />
      <br />
      <em>Liste paginée d'une ville (données HTML + chargement asynchrone).</em>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/detail.png" alt="Fiche établissement avec carte Leaflet OpenStreetMap" width="100%" />
      <br />
      <em>Fiche détaillée d'un établissement avec géolocalisation Leaflet / OpenStreetMap.</em>
    </td>
  </tr>
</table>

---

## ⚡ Installation et lancement

### Prérequis
- **Python 3.12+** installé sur votre machine.

### 1. Créer et activer l'environnement virtuel (`venv`)

<table>
<tr>
<th>Linux / macOS</th>
<th>Windows (PowerShell)</th>
</tr>
<tr>
<td>

```bash
python3 -m venv venv
source venv/bin/activate
```

</td>
<td>

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

</td>
</tr>
</table>

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 3. Préparer la base de données *(si `data/app_store.db` n'est pas déjà présent)*

```bash
python scripts/build_db.py
```

### 4. Lancer l'application en local

```bash
python run.py
```

Ouvrez ensuite votre navigateur sur 👉 **http://127.0.0.1:5000**

---

## 🎯 L'exercice à réaliser

Votre mission : livrer un **fichier CSV propre et enrichi** contenant tous les restaurants d'une ville de votre choix, accompagné d'une documentation claire de votre méthode.

> [!WARNING]
> **Séparation des projets obligatoire** : votre projet de collecte (scraper, scripts de nettoyage, scripts d'enrichissement, fichiers générés) doit **vivre séparément** de ce dépôt dans un dossier dédié.
> L'application **GastroRadar** joue uniquement le rôle de site cible : lancez `python run.py` dans un terminal dédié et laissez-la tourner **en arrière-plan** pendant que vous développez et exécutez votre projet de collecte depuis votre propre dossier.

> [!NOTE]
> **Ressources autorisées** : vous avez accès à l'ensemble de vos supports de cours pour vous appuyer sur la logique, les bonnes pratiques et les architectures vues en séance.

> [!IMPORTANT]
> **Lisez attentivement les documentations** : prenez le temps de consulter les documents du dossier `docs/` ainsi que la documentation officielle des bibliothèques (`requests`, `Scrapy`, `BeautifulSoup`, `PyQuery`) et des API externes que vous choisirez d'utiliser.

### 1. Récupérer les données via scraping

Collectez toutes les fiches disponibles pour votre ville cible avec l'outil de votre choix (ou une combinaison) :

| Outil | Cas d'usage |
|---|---|
| **Scrapy** | Crawling structuré multi-pages, gestion des pipelines, middlewares et délais |
| **BeautifulSoup (`bs4`)** | Parsing HTML souple et rapide couplé à `requests` |
| **PyQuery** | Sélection CSS de type jQuery sur des documents HTML |

<details open>
<summary><strong>Exemple minimal de requête en <code>localhost</code> avec <code>requests</code> et <code>BeautifulSoup</code></strong></summary>

```python
import requests
from bs4 import BeautifulSoup

url = "http://127.0.0.1:5000/"
response = requests.get(url, timeout=10)

print("Code HTTP :", response.status_code)

soup = BeautifulSoup(response.text, "html.parser")
titre = soup.find("h1")
print("Titre principal :", titre.get_text(strip=True) if titre else "Introuvable")
```

</details>

> [!TIP]
> Observez attentivement la réponse obtenue ainsi que le comportement du site dans votre navigateur (**Inspecteur** et onglet **Réseau**) avant d'écrire votre scraper complet.

### 2. Nettoyer les données

Les données brutes collectées ne sont pas exploitables en l'état. Votre pipeline de nettoyage doit traiter :
- **Les caractères** : suppression des caractères parasites ou invisibles, espaces superflus, problèmes de casse et formats incohérents (noms, adresses, numéros de téléphone, notes…).
- **Les données qui ne font pas sens** : détection et suppression des doublons, valeurs aberrantes et fiches qui ne correspondent pas à des restaurants.

### 3. Enrichir les données

**C'est à vous de définir votre stratégie d'enrichissement.**
En contexte métier, une extraction brute a une valeur limitée : votre manager attend un jeu de données actionnable (qualification juridique, fiabilité sanitaire, contexte géographique, potentiel commercial). Identifiez des clés de jointure fiables (`SIRET`, `SIREN`, adresse normalisée, coordonnées GPS, code postal) et croisez vos données avec une ou plusieurs sources externes pertinentes.

#### 🌐 Sources d'enrichissement recommandées

| Source | Lien | Valeur métier apportée |
|---|---|---|
| **API Recherche d'entreprises (`data.gouv.fr`)** | [recherche-entreprises.api.gouv.fr](https://recherche-entreprises.api.gouv.fr) | Statut juridique, date de création, dirigeants, tranche d'effectifs, état administratif via `SIREN`/`SIRET` |
| **Manageo** | [manageo.fr](https://www.manageo.fr) | Informations légales, scoring de solvabilité, chiffre d'affaires publié et signaux commerciaux B2B |
| **OpenStreetMap (Overpass / Nominatim)** | [openstreetmap.org](https://www.openstreetmap.org) | POI environnants (transports, parkings, zones piétonnes), accessibilité PMR, terrasse, horaires communautaires |
| **Base Adresse Nationale (API Adresse)** | [api-adresse.data.gouv.fr](https://api-adresse.data.gouv.fr) | Normalisation d'adresses, géocodage fiable (lat/lon) et code INSEE commune |
| **Alim'confiance (`data.gouv.fr`)** | [data.gouv.fr](https://www.data.gouv.fr) | Résultats officiels des contrôles sanitaires des restaurants (niveau d'hygiène) |
| **Pappers / Societe.com / BODACC** | [pappers.fr](https://www.pappers.fr) · [bodacc.fr](https://www.bodacc.fr) | Bilans financiers, procédures collectives, rachats ou changements de gérance |
| **INSEE (Sirene & Filosofi)** | [insee.fr](https://www.insee.fr) | Densité de population, revenu médian par commune/IRIS, potentiel de zone de chalandise |
| **API Géo** | [geo.api.gouv.fr](https://geo.api.gouv.fr) | Rattachement administratif complet (commune, département, région, population municipale) |
| **FineWeb (Hugging Face / Common Crawl)** | [huggingface.co/datasets/HuggingFaceFW/fineweb](https://huggingface.co/datasets/HuggingFaceFW/fineweb) | Recherche de mentions web, articles, critiques ou présences en ligne d'enseignes dans des archives web filtrées |
| **Wayback Machine (Internet Archive)** | [web.archive.org](https://web.archive.org) | Historique des sites web d'établissements (ancienneté, évolution des menus/tarifs, changements d'enseigne) |

> L'objectif n'est pas d'empiler des colonnes, mais de justifier **pourquoi** chaque donnée ajoutée aide à prendre une décision métier.

### 4. Expliquer votre processus au fur et à mesure

Documentez chaque étape de votre réflexion (dans un notebook, un fichier Markdown ou un rapport) :
- Analyse initiale du site et des contraintes techniques détectées.
- Blocages rencontrés et solutions mises en place.
- Règles de nettoyage appliquées avec exemples concrets **avant / après**.
- Choix d'enrichissement, clés de jointure, limites observées et valeur métier pour votre manager.

---

## 🧭 Démarche attendue

<p align="center">
  <img src="docs/demarche_attendue.png" alt="Schéma de la démarche attendue — Observer, Collecter, Nettoyer, Enrichir, Expliquer" width="92%" />
</p>

---

## 📦 Livrables attendus (Rendus)

Les rendus se font sous forme de **deux archives `.zip`** distinctes, correspondant aux deux notes :

<table>
<tr>
<th width="50%">📁 Rendu — Note 1 (<code>.zip</code>)</th>
<th width="50%">📁 Rendu — Note 2 (<code>.zip</code>)</th>
</tr>
<tr>
<td valign="top">

- Un fichier brut de récupération (**`.csv`** ou **`.xls` / `.xlsx`**)
- Le fichier propre et nettoyé (**`.csv`**)
- L'explication de votre démarche (**`.pdf`** ou **`.doc` / `.docx`**)

</td>
<td valign="top">

- Le fichier propre et nettoyé (**`.csv`**)
- L'explication de votre démarche d'enrichissement (**`.pdf`** ou **`.doc` / `.docx`**)
- Le fichier final enrichi (**`.csv`**)

</td>
</tr>
</table>

---

## 🏆 Barème d'évaluation — Note sur 40

Le projet est évalué sur **40 points**, répartis en **deux notes de 20 points** :

| Partie | Critère | Points | Attendus principaux |
|---|---|:---:|---|
| **Note 1** — Collecte & Nettoyage (`/ 20`) | Collecte & contournement des contraintes | **/ 8** | Exhaustivité des pages, gestion des mécanismes techniques du site, script reproductible |
| | Nettoyage & qualité des données | **/ 8** | Suppression des caractères parasites/invisibles, normalisation des formats, filtrage des doublons et intrus |
| | Démarche & documentation (Note 1) | **/ 4** | Explication claire des blocages, choix techniques et exemples avant / après |
| **Note 2** — Enrichissement (`/ 20`) | Pertinence métier des sources choisies | **/ 6** | Qualité et cohérence des sources externes croisées au regard du besoin métier |
| | Exécution technique des jointures | **/ 8** | Fiabilité des clés (`SIRET`, adresse, GPS…), taux de couverture, gestion des manquants, propreté du CSV final |
| | Justification & documentation (Note 2) | **/ 6** | Pipeline d'enrichissement expliqué, limites identifiées, valeur ajoutée concrète pour le manager |
| **Total** | | **/ 40** | **CSV propre et enrichi + code reproductible + rapport de démarche** |

