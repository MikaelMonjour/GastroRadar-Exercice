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

### 1. Récupérer les données via scraping
Collectez toutes les fiches disponibles pour votre ville cible en utilisant l'outil de votre choix (ou une combinaison) :
- **Scrapy**
- **BeautifulSoup**
- **PyQuery**

> Conseil : observez attentivement le comportement du site dans votre navigateur (onglet Réseau / Inspecteur) avant d'écrire votre scraper.

### 2. Nettoyer les données
Les données brutes récupérées ne sont pas prêtes à être exploitées. Vous devez les nettoyer pour obtenir un jeu de données fiable :
- **Caractères** : supprimez les caractères parasites, invisibles, espaces superflus, problèmes de casse ou formats incohérents (noms, adresses, numéros de téléphone, notes…).
- **Données qui ne font pas sens** : repérez et écartez les doublons, les valeurs aberrantes et les fiches qui ne correspondent pas à des restaurants.

### 3. Enrichir les données
**C'est à vous de trouver.**
Votre manager vous a demandé d'enrichir ces données pour qu'elles apportent plus de valeur métier (exemples de pistes : géocodage, informations géographiques/démographiques, catégorisation, indicateurs calculés, croisement avec une source ouverte…). Soyez créatifs et pertinents.

### 4. Expliquer votre processus et vos étapes au fur et à mesure
Documentez votre travail étape par étape (dans un notebook, un fichier Markdown ou un rapport) :
- Comment vous avez analysé le site et ses contraintes.
- Les blocages rencontrés et comment vous les avez résolus.
- Les règles de nettoyage appliquées (avec des exemples avant / après).
- Vos choix d'enrichissement et pourquoi ils sont utiles pour votre manager.

