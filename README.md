# CyberScout-WA

Bot de veille emploi pour la cybersécurité et les réseaux en Afrique de l'Ouest (Sénégal, Guinée).

Chaque matin, il parcourt plusieurs sites d'offres d'emploi, garde celles qui concernent la sécurité des SI, les réseaux, le DevSecOps ou l'administration systèmes, les fait évaluer par un modèle de langage, puis m'envoie un récapitulatif par e-mail. Il tourne tous les jours en production sur GitHub Actions depuis novembre 2026.

> Projet personnel, en cours d'évolution (prochaine étape : posts LinkedIn publics).

## Fonctionnement

```
Scrapers (5 sources) → pré-filtre mots-clés → dédoublonnage → analyse LLM → e-mail HTML
```

1. **Collecte** : un scraper par site, tous héritant d'une classe commune (`scrapers/base.py`). Une source en panne ne bloque jamais les autres.
2. **Pré-filtre** : mots-clés en Python (sans accents, mots entiers) pour n'envoyer au modèle que les offres pertinentes et limiter le coût.
3. **Dédoublonnage** : les offres déjà vues sont mémorisées dans `data/seen_jobs.json` (hash de l'URL), recommité par le workflow après chaque exécution.
4. **Analyse** : chaque offre reçoit une note de pertinence de 1 à 5, un résumé, les compétences demandées et un indicateur télétravail, en sortie JSON validée par Pydantic. Coût moyen : moins d'un centime de dollar par jour.
5. **Notification** : e-mail HTML (Jinja2, SMTP) classé par Sénégal / Guinée / Régional / Remote, avec un bilan par source.

## Sources

| Source | Pays | Méthode |
|---|---|---|
| Senjob | Sénégal | HTML + JSON-LD |
| EmploiDakar | Sénégal | endpoint AJAX WP Job Manager |
| Yabara | Guinée, Sénégal | API REST WordPress |
| DigiJob Guinée | Guinée | pages rendues serveur + JSON-LD |
| ReliefWeb | Sénégal, Guinée | flux RSS |

Détail, statut et sources écartées : [`docs/SOURCES.md`](docs/SOURCES.md).

## Sécurité

- Aucun secret dans le dépôt : clés et mots de passe passent par les **GitHub Secrets** (en local, un fichier `.env` ignoré par git ; modèle dans `.env.example`).
- Mot de passe d'application Gmail, pas le mot de passe du compte.
- Workflow limité aux permissions nécessaires (`contents: write` pour la mémoire des offres) et sans exécutions concurrentes.
- Scraping respectueux : peu de requêtes, uniquement des pages publiques, aucun cookie de compte personnel.

## Lancer en local

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env        # puis remplir les variables
.venv/bin/python -m pytest -q
.venv/bin/python main.py --dry-run   # aperçu dans data/preview.html, sans e-mail ni mise à jour de la mémoire
```

Variables : `ANTHROPIC_API_KEY`, `EMAIL_SENDER`, `EMAIL_PASSWORD`, `EMAIL_RECEIVER`, `APIFY_TOKEN` (LinkedIn, à venir).

## Stack

Python 3.12 · httpx · BeautifulSoup/lxml · Pydantic · Jinja2 · API Anthropic · pytest (27 tests) · GitHub Actions (cron quotidien)

## Auteur

Mamadou Abdoulaye Diallo, étudiant en Master 2 Sécurité des Systèmes d'Information (ESP Dakar).
[LinkedIn](https://www.linkedin.com/in/mamadou-abdoulaye-diallo-a8a3a6378)
