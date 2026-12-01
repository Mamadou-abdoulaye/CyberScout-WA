"""Configuration : mots-clés, seuils, variables d'environnement."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# --- Secrets (.env en local, GitHub Secrets en CI) ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
EMAIL_SENDER = os.getenv("EMAIL_SENDER", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "").replace(" ", "")
EMAIL_RECEIVER = os.getenv("EMAIL_RECEIVER", "")
APIFY_TOKEN = os.getenv("APIFY_TOKEN", "")

# --- HTTP ---
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
)
HTTP_TIMEOUT = 20.0
REQUEST_DELAY = 1.0  # secondes entre deux requêtes sur un même site (politesse)

# --- Sources ---
SENJOB_MAX_PAGES = 3  # ~40 offres par page

# --- Pré-filtre (comparaison sans accents, insensible à la casse, mots entiers) ---
KEYWORDS = [
    # Cybersécurité
    "cybersecurite", "cyber", "securite informatique", "securite des si",
    "securite des systemes", "ssi", "rssi", "soc", "pentest", "pentester",
    "siem", "iso 27001", "grc", "analyste securite", "securite reseau",
    # Réseaux & Télécoms
    "reseau", "reseaux", "telecom", "telecoms", "telecommunications",
    "network", "cisco", "fibre optique", "noc", "transmission",
    # DevSecOps / Cloud
    "devsecops", "devops", "cloud", "kubernetes", "docker",
    # Systèmes & IT
    "informatique", "it", "systeme d'information", "systemes d'information",
    "administrateur systeme", "administrateur systemes", "administrateur reseau",
    "sysadmin", "linux", "infrastructure", "infrastructures", "support informatique",
    "helpdesk", "technicien informatique", "ingenieur systeme", "ingenieur systemes",
    "dsi", "gouvernance it", "gouvernance si", "itil", "cobit", "audit si",
    # Anglais (ReliefWeb, ONU) — pas "security" seul : souvent sécurité physique dans les ONG
    "ict", "information technology", "information security", "cybersecurity",
]
# NB : pas de "si" seul (collerait à la conjonction « si ») -> "securite des si", "audit si"...

# Mots-clés « forts » : sans ambiguïté, utilisés pour chercher dans le TEXTE d'une offre
# (ex. Yabara « X RECRUTE 11 POSTES »). Exclus : reseau(x) (réseaux sociaux), transmission,
# infrastructure(s), informatique, it, cloud, cyber, soc... trop de faux positifs dans un texte.
STRONG_KEYWORDS = [
    "cybersecurite", "securite informatique", "securite des si", "securite des systemes",
    "securite reseau", "securite des reseaux", "rssi", "pentest", "pentester", "siem",
    "iso 27001", "analyste securite", "analyste soc",
    "telecom", "telecoms", "telecommunications", "cisco", "fibre optique",
    "ingenieur reseau", "ingenieur reseaux", "technicien reseau", "technicien reseaux",
    "administrateur reseau", "administrateur reseaux",
    "devsecops", "devops", "kubernetes", "docker",
    "systeme d'information", "systemes d'information", "administrateur systeme",
    "administrateur systemes", "sysadmin", "linux", "support informatique", "helpdesk",
    "technicien informatique", "ingenieur systeme", "ingenieur systemes", "informaticien",
    "gouvernance it", "gouvernance si", "itil", "cobit", "audit si",
]

DIGIJOB_MAX_PAGES = 3  # 10 offres par page (~1 mois, faible volume)
EMPLOIDAKAR_MAX_PAGES = 2  # 50 offres par page (~12 nouvelles par jour)
YABARA_MAX_POSTS = 100  # dernières publications lues via l'API WordPress (~6 jours)

# --- E-mail ---
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465
MIN_RELEVANCE_SCORE = 3  # offres notées en dessous : non envoyées

# --- Analyse Claude ---
CLAUDE_MODEL = "claude-haiku-5-5"
CLAUDE_EFFORT = "low"     # tâche simple de classement : effort bas = moins de tokens
CLAUDE_MAX_TOKENS = 4096

DATA_DIR = BASE_DIR / "data"
TEMPLATES_DIR = BASE_DIR / "templates"
