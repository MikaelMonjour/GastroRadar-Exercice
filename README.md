# GastroRadar — Projet Scraping, Nettoyage & Enrichissement

Bienvenue sur **GastroRadar**, un annuaire local de restaurants en France.
Votre mission : récupérer les données d'une ville de votre choix, les nettoyer, les enrichir et documenter votre démarche.

---

## 1. Installation et lancement de l'application

### Prérequis
- **Python 3.12+** installé sur votre machine.

### Étape A — Créer et activer l'environnement virtuel (`venv`)

Sur **Linux / macOS** :
```bash
python3 -m venv venv
source venv/bin/activate
```

Sur **Windows (PowerShell)** :
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### Étape B — Installer les dépendances

Une fois le `venv` activé :
```bash
pip install -r requirements.txt
```

### Étape C — Préparer la base de données (si `data/app_store.db` n'est pas encore présent)

```bash
python scripts/build_db.py
```

### Étape D — Lancer l'application locale

```bash
python run.py
```

Ouvrez ensuite votre navigateur sur : **http://127.0.0.1:5000**

---

## 2. L'exercice à réaliser

Votre objectif final est de livrer un **fichier CSV propre et enrichi** contenant tous les restaurants d'une ville de votre choix, accompagné d'une explication claire de votre méthode.

> **Ressources autorisées** : vous avez accès à l'ensemble de vos supports de cours pour vous appuyer sur la logique, les bonnes pratiques et les architectures vues en séance.
>
> **Lisez attentivement les documentations** : prenez le temps de consulter les documents du dossier `docs/` ainsi que la documentation officielle des bibliothèques (`requests`, `Scrapy`, `BeautifulSoup`, `PyQuery`) et des API externes que vous choisirez d'utiliser.

### 1. Récupérer les données via scraping
Collectez toutes les fiches disponibles pour votre ville cible en utilisant l'outil de votre choix (ou une combinaison) :
- **Scrapy**
- **BeautifulSoup**
- **PyQuery**

#### Exemple minimal de requête en `localhost` avec `requests` et `BeautifulSoup`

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

> Conseil : observez attentivement la réponse obtenue ainsi que le comportement du site dans votre navigateur (onglet Réseau / Inspecteur) avant d'écrire votre scraper complet.

### 2. Nettoyer les données
Les données brutes récupérées ne sont pas prêtes à être exploitées. Vous devez les nettoyer pour obtenir un jeu de données fiable :
- **Caractères** : supprimez les caractères parasites, invisibles, espaces superflus, problèmes de casse ou formats incohérents (noms, adresses, numéros de téléphone, notes…).
- **Données qui ne font pas sens** : repérez et écartez les doublons, les valeurs aberrantes et les fiches qui ne correspondent pas à des restaurants.

### 3. Enrichir les données
**C'est à vous de définir votre stratégie d'enrichissement.**
En contexte métier, une extraction brute n'a qu'une valeur limitée : votre responsable attend un jeu de données actionnable (qualification juridique, fiabilité sanitaire, contexte géographique, potentiel commercial). Identifiez des clés de jointure fiables (`SIRET`, `SIREN`, adresse normalisée, coordonnées GPS, code postal) et croisez vos données avec une ou plusieurs sources externes pertinentes.

**Exemples de sources d'enrichissement utilisées en production :**
- **Annuaire des Entreprises / API Recherche d'entreprises (`data.gouv.fr`)** — `https://recherche-entreprises.api.gouv.fr` : statut juridique, date de création, dirigeants, tranche d'effectifs, état administratif à jour à partir du SIREN/SIRET.
- **Manageo** — `https://www.manageo.fr` : informations légales, scoring de solvabilité, chiffre d'affaires publié et signaux commerciaux B2B.
- **OpenStreetMap (Overpass API / Nominatim)** — `https://www.openstreetmap.org` : points d'intérêt environnants (transports, parkings, zones piétonnes), accessibilité PMR, terrasse, horaires communautaires et coordonnées vérifiées.
- **Base Adresse Nationale (API Adresse `data.gouv.fr`)** — `https://api-adresse.data.gouv.fr` : normalisation d'adresses, géocodage fiable (latitude/longitude) et code INSEE commune.
- **Alim'confiance (`data.gouv.fr`)** — `https://www.data.gouv.fr` : résultats officiels des contrôles sanitaires des restaurants (niveau d'hygiène).
- **Pappers / Societe.com / BODACC** — `https://www.pappers.fr`, `https://www.bodacc.fr` : bilans financiers, procédures collectives, rachats ou changements de gérance.
- **FineWeb (Hugging Face / Common Crawl)** — `https://huggingface.co/datasets/HuggingFaceFW/fineweb` : recherche de mentions web, d'articles, de critiques ou de présences en ligne d'enseignes à grande échelle dans des archives web filtrées.
- **Wayback Machine (Internet Archive)** — `https://web.archive.org` : historique des sites web d'établissements (ancienneté de la présence en ligne, évolution des menus/tarifs, détection d'anciens sites ou changements d'enseigne).

> L'objectif n'est pas d'empiler des colonnes, mais de justifier **pourquoi** chaque donnée ajoutée aide à prendre une décision métier.

### 4. Expliquer votre processus et vos étapes au fur et à mesure
Documentez votre travail étape par étape (dans un notebook, un fichier Markdown ou un rapport) :
- Comment vous avez analysé le site et ses contraintes.
- Les blocages rencontrés et comment vous les avez résolus.
- Les règles de nettoyage appliquées (avec des exemples avant / après).
- Vos choix d'enrichissement et pourquoi ils sont utiles pour votre manager.

---

## 3. Barème d'évaluation — Note sur 40

Le projet est évalué sur **40 points**, découpés en **deux notes de 20 points** :

### Note 1 — Collecte et nettoyage (`/ 20`)
- **Collecte & contournement des contraintes (`/ 8`)** : exhaustivité des pages récupérées, gestion des mécanismes techniques du site, reproductibilité du script.
- **Nettoyage & qualité des données (`/ 8`)** : suppression des caractères parasites/invisibles, normalisation des formats (noms, adresses, téléphones, notes), détection et filtrage des doublons et des fiches incohérentes.
- **Démarche & documentation de la Note 1 (`/ 4`)** : explication claire des blocages rencontrés, des choix techniques et des transformations avant/après.

### Note 2 — Enrichissement (`/ 20`)
- **Pertinence métier des sources choisies (`/ 6`)** : qualité et cohérence des sources externes croisées au regard du besoin métier.
- **Exécution technique des jointures (`/ 8`)** : fiabilité des clés de rapprochement (`SIRET`, adresse, géolocalisation…), taux de couverture, gestion des cas manquants et propreté du CSV final.
- **Justification & documentation de la Note 2 (`/ 6`)** : explication du pipeline d'enrichissement, des limites identifiées et de la valeur ajoutée concrète pour le manager.

